"""One articulated MicroDuck and a passive support. All internal quantities are SI."""

from __future__ import annotations

import contextlib
import copy
import io
import math
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np
import onnxruntime as ort

from bench import B, CFG, P, S
from crossing_assets import verify

COMMANDS = np.array(CFG["commands_vx_vy_yaw"])
ROBOT = CFG["robot"]
HOLD = CFG["study_02"]["hold_twist"]
SEED = 20261222


def scene(folder, source, rigid):
    """Keep the upstream model intact. Compile a local scene with a seam at x=0."""
    tree = ET.parse(source)
    world = tree.find("worldbody")
    world.remove(world.find("geom[@name='floor']"))
    tree.getroot().remove(tree.find("keyframe"))  # no keyframe reset, guide adds a DOF
    ET.SubElement(tree.getroot(), "option", integrator=S["integrator_plate_bench"])
    props = S["contact_fixed"]
    contact = dict(
        type="box", priority=str(props["priority"]),
        solref=" ".join(map(str, props["solref"])), friction=" ".join(map(str, props["friction"])),
    )
    ET.SubElement(world, "geom", name="start", size="1.5 2 .04", pos="-1.5 0 -.04", **contact)
    x, y, z = np.array(P["size_m"]) / 2
    body = ET.SubElement(world, "body", name="pad", pos=f"{x} 0 {-z}", gravcomp="1")
    if not rigid:
        ET.SubElement(
            body, "joint", name="compression", type="slide", limited="true",
            axis=" ".join(map(str, P["axis"])), range=" ".join(map(str, P["stroke_m"])),
            solreflimit=" ".join(map(str, P["limit_solref"])),
            stiffness=str(P["k_relaxed_N_m"]), damping=str(P["damping_Ns_m"]),
        )
    ET.SubElement(body, "geom", name="surface", size=f"{x} {y} {z}",
                  mass=str(P["mass"]), rgba="0.1 0.62 0.58 1", **contact)
    for name in ("robot_groundcontact.xml", "assets"):
        (folder / name).symlink_to(source.parent / name)
    path = folder / "crossing.xml"
    tree.write(path)
    return str(path)


class Duck:
    """Evaluator-side simulator. Do not pass this object or its snapshots to learners."""

    def __init__(self, assets, dt=0.0025, rigid=False):
        if not __debug__:
            raise RuntimeError("Run with assertions enabled")
        if dt not in S["sensitivity_dt_s"]:
            raise ValueError("Unsupported time step")
        assert mj.__version__ == S["mujoco"] and ort.__version__ == "1.23.2"
        self.dt, self.rigid = dt, rigid
        self.substeps = round(0.005 / dt)
        root = Path(assets).resolve()
        verify(root)
        rl = root / "microduck_rl"
        policy = str(root / "upstream/velstand.onnx")
        sys.path[:0] = [str(root / "bam"), str(rl / "scripts"), str(rl / "src")]
        import infer_policy as ip

        self.ip = ip
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            path = scene(Path(tmp), rl / ip.MICRODUCK_XML, rigid)
            self.m, self.d, self.motor, names = ip.load_mujoco_with_bam(
                path, ip.load_bam_model(200, 7.4, None), dt, 0.1, 6
            )
            self.p = ip.PolicyInference(
                self.m, self.d, walking_onnx_path=policy, bam_ctrl=self.motor,
                use_projected_gravity=True, new_cmd_obs=True,
            )
        so = ort.SessionOptions()
        so.intra_op_num_threads = so.inter_op_num_threads = 1
        self.p.walking_session = self.p.ort_session = ort.InferenceSession(
            policy, so, providers=["CPUExecutionProvider"]
        )
        m, p = self.m, self.p
        self.root = m.body("trunk_base").id
        self.free = int(m.joint("trunk_base_freejoint").qposadr[0])
        self.pad = m.geom("surface").id
        self.feet = [m.geom(side + "_foot_collision").id for side in ("left", "right")]
        self.initial_mass = m.body_mass[self.root]
        self.initial_inertia = m.body_inertia[self.root].copy()
        self.damping, self.friction = m.dof_damping.copy(), m.dof_frictionloss.copy()
        assert m.nu == len(names) == 15 and p.n_joints == 14 and not p.use_delay
        assert p.get_observations().shape == (61,)
        assert np.isclose(m.body_subtreemass[self.root], ROBOT["mass_without_payload"])
        assert np.isclose(m.opt.timestep, dt)
        ids = [m.actuator(a).trnid[0] for a in p.policy_joint_names]
        np.testing.assert_array_equal(m.jnt_qposadr[ids], p.joint_qpos_indices)
        assert all(m.sensor(s).dim[0] == 3 for s in ("imu_ang_vel", "imu_accel"))
        if not rigid:
            self.zidx = int(m.joint("compression").qposadr[0])
            self.vidx = int(m.joint("compression").dofadr[0])
            assert self.zidx not in self.motor.qpos_indexes and self.zidx not in p.joint_qpos_indices

    def _leading_edge(self):
        # The actual soles are mesh geoms. Take their support along world +x.
        m, d = self.m, self.d
        xs = []
        for foot in self.feet:
            assert m.geom_type[foot] == mj.mjtGeom.mjGEOM_MESH
            mesh = m.geom_dataid[foot]
            i, n = m.mesh_vertadr[mesh], m.mesh_vertnum[mesh]
            xs.append(d.geom_xpos[foot, 0] + np.max(m.mesh_vert[i:i+n] @ d.geom_xmat[foot, :3]))
        return max(xs)

    def reset(self, seed=SEED, payload=0.0675, tau=0.8, gap=0.0079, rest=None):
        """Use tau=None for no Maxwell branch and gap=None for no extra spring."""
        if (tau is not None and tau <= 0) or (rest is not None and rest < 0) or payload < 0:
            raise ValueError("Invalid material or load")
        m, d, p = self.m, self.d, self.p
        self.tau, self.gap = tau, gap
        self.rate = -math.expm1(-self.dt / tau) if tau else 0.0
        self.r = 0.0
        self.tick = self.motor_count = self.physics_count = 0
        m.dof_damping[:] = self.damping
        m.dof_frictionloss[:] = self.friction
        m.body_mass[self.root] = self.initial_mass + payload
        m.body_inertia[self.root] = self.initial_inertia + 0.4 * payload * 0.02**2
        mj.mj_setConst(m, d)
        mj.mj_resetData(m, d)
        assert np.isclose(m.body_subtreemass[self.root], ROBOT["mass_without_payload"] + payload)
        rng = np.random.default_rng(seed)
        d.qpos[self.free] = -0.3
        d.qpos[self.free + 2] = 0.125
        d.qpos[p.joint_qpos_indices] = p.default_pose + rng.normal(0, 0.007, p.n_joints)
        p.last_action[:] = 0
        self.motor.reset(d.qpos)
        self.motor.last_ts = d.time
        p.bam_delay = self.ip.BamCommandDelay(3, 6, int(seed))
        p.bam_delay.reset(p.full_targets(p.default_pose))
        p.vel_cmd[:] = 0
        p._update_command()
        mj.mj_forward(m, d)
        for _ in range(int(rng.integers(32, 54))):
            assert not self._tick()[:, 0].any()
        d.qpos[self.free] += -0.03 - self._leading_edge()
        mj.mj_forward(m, d)
        assert abs(self._leading_edge() + 0.03) < 1e-10
        assert self.pad not in d.contact.geom and not d.warning.number.any()
        if not self.rigid:
            assert abs(self.z) < 1e-12 and abs(d.qvel[self.vidx]) < 1e-12
            if rest is not None and tau:
                prep = B["twin_preparation"]
                self.r = -prep["indentation_m"] * math.expm1(-prep["duration_s"] / tau) * math.exp(-rest / tau)
                q, v = d.qpos.copy(), d.qvel.copy()
                self._apply()
                mj.mj_forward(m, d)
                assert np.array_equal(q, d.qpos) and np.array_equal(v, d.qvel)
        self.tick = self.motor_count = self.physics_count = 0
        self.t0 = d.time
        self.start = d.xpos[self.root, :2].copy()
        yaw = math.atan2(d.xmat[self.root, 3], d.xmat[self.root, 0])
        c, s = math.cos(yaw), math.sin(yaw)
        self.basis = np.array([[c, -s], [s, c]])

    def snapshot(self):
        """A policy-boundary snapshot retains the random stream inside the delay queue."""
        m, p, a = self.m, self.p, self.motor
        return dict(
            owner=id(self), data=copy.copy(self.d), damping=m.dof_damping.copy(),
            friction=m.dof_frictionloss.copy(), mass=m.body_mass[self.root],
            inertia=m.body_inertia[self.root].copy(), command=p.command.copy(),
            twist=p.vel_cmd.copy(), action=p.last_action.copy(), delay=copy.deepcopy(p.bam_delay),
            target=a.q_target.copy(), torque=a._prev_motor_torque.copy(), time=a.last_ts,
            state=(self.tau, self.gap, self.rate, self.r, self.tick, self.motor_count,
                   self.physics_count, self.t0, self.start.copy(), self.basis.copy()),
        )

    def restore(self, snap):
        m, p, a = self.m, self.p, self.motor
        assert snap["owner"] == id(self)
        m.dof_damping[:] = snap["damping"]
        m.dof_frictionloss[:] = snap["friction"]
        m.body_mass[self.root] = snap["mass"]
        m.body_inertia[self.root] = snap["inertia"]
        mj.mj_setConst(m, self.d)
        self.d = p.data = a.mujoco_data = copy.copy(snap["data"])
        p.command, p.vel_cmd = snap["command"].copy(), snap["twist"].copy()
        p.last_action, p.bam_delay = snap["action"].copy(), copy.deepcopy(snap["delay"])
        a.q_target, a._prev_motor_torque = snap["target"].copy(), snap["torque"].copy()
        a.last_ts = snap["time"]
        (self.tau, self.gap, self.rate, self.r, self.tick, self.motor_count,
         self.physics_count, self.t0, self.start, self.basis) = copy.deepcopy(snap["state"])

    @property
    def z(self):
        return 0.0 if self.rigid else self.d.qpos[self.zidx]

    def _apply(self):
        if self.rigid:
            return
        maxwell = P["k_maxwell_N_m"] * (self.z - self.r) if self.tau else 0.0
        extra = P["k_extra_N_m"] * max(self.z - self.gap, 0.0) if self.gap is not None else 0.0
        self.d.qfrc_applied[self.vidx] = -maxwell - extra

    def _contacts(self):
        """Any target contact, side contacts, normal forces and horizontal slip per foot."""
        m, d = self.m, self.d
        row = np.zeros(6)
        if self.pad not in d.contact.geom:
            return row
        row[0] = 1
        force, vel = np.empty(6), np.empty(6)
        for k, c in enumerate(d.contact):
            if self.pad not in c.geom:
                continue
            foot = c.geom[0] if c.geom[1] == self.pad else c.geom[1]
            if abs(c.frame[2]) < 0.9:
                row[1] = 1
                continue
            if foot not in self.feet:
                continue
            side = self.feet.index(foot)
            mj.mj_contactForce(m, d, k, force)
            mj.mj_objectVelocity(m, d, mj.mjtObj.mjOBJ_GEOM, foot, vel, 0)
            x, y, z = c.pos - d.geom_xpos[foot]
            vx, vy = vel[3] + vel[1]*z - vel[2]*y, vel[4] + vel[2]*x - vel[0]*z
            row[2+side] += force[0]
            row[4+side] += force[0] * math.hypot(vx, vy)
        row[4:] /= np.where(row[2:4] > 0, row[2:4], 1)
        return row

    def _tick(self):
        m, d, p = self.m, self.d, self.p
        p.apply_action(p.infer())
        raw = np.empty((4 * self.substeps, 9))
        for j in range(4):
            p.bam_delay.apply(self.motor)
            self.motor.update()
            self.motor_count += 1
            for k in range(self.substeps):
                old = self.z
                self._apply()
                mj.mj_step(m, d)
                self.physics_count += 1
                self.r += self.rate * (0.5 * (old + self.z) - self.r)
                row = raw[j * self.substeps + k]
                row[:6] = self._contacts()
                row[6:] = self.z, self.r, d.xmat[self.root, 8]
        # Refresh pose and IMU at the exact boundary, before the next command.
        self._apply()
        mj.mj_forward(m, d)
        raw[-1, 0] = max(raw[-1, 0], self.pad in d.contact.geom)
        self.tick += 1
        return raw

    def observe(self):
        return np.concatenate((
            self.d.sensor("imu_ang_vel").data, self.d.sensor("imu_accel").data,
            self.p.get_joint_pos_relative(),
        ))

    def advance(self, action, ticks):
        """Steady twist for N policy intervals. None and 'hold' mean a zero twist."""
        if action in (None, "hold"):
            twist = HOLD
        elif isinstance(action, (int, np.integer)) and 0 <= action < len(COMMANDS):
            twist = COMMANDS[action]
        else:
            raise ValueError("Expected a command index from 0 to 7, or hold")
        if not isinstance(ticks, (int, np.integer)) or ticks <= 0:
            raise ValueError("Expected a positive number of policy ticks")
        p, d = self.p, self.d
        p.vel_cmd[:] = twist
        p._update_command()
        np.testing.assert_allclose(p.command[:3], twist, atol=1e-7)
        data = dict(
            sensors=np.empty((ticks, 20)), cmd=np.tile(p.command[:3], (ticks, 1)),
            xy=np.empty((ticks, 2)), upright=np.empty(ticks),
            tick=np.arange(self.tick + 1, self.tick + ticks + 1),
            raw=np.empty((ticks, 4 * self.substeps, 9)),
        )
        for i in range(ticks):
            data["raw"][i] = self._tick()
            data["sensors"][i] = self.observe()
            data["xy"][i] = (d.xpos[self.root, :2] - self.start) @ self.basis
            data["upright"][i] = min(d.xmat[self.root, 8], data["raw"][i, :, 8].min())
        assert not d.warning.number.any() and all(np.isfinite(v).all() for v in data.values())
        assert self.motor_count == self.tick * 4
        assert self.physics_count == self.motor_count * self.substeps
        assert abs(d.time - self.t0 - 0.02 * self.tick) < 1e-9
        return data
