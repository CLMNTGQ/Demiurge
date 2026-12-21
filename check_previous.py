"""Ex-post diagnostic of the *old* 36-setting sweep. No model fitting."""

import argparse
from pathlib import Path

import numpy as np


def audit(sweep):
    with_banks = []
    for i in [16, 24, 32, 40]:
        with np.load(sweep / "bank" / f"bank-{i:02}.npz") as raw:
            np.testing.assert_array_equal(raw["id"], np.arange(304 + i, 312 + i))
            with_banks.append(raw["xy"][..., 0].astype(float) * 1000)
    x = np.concatenate(with_banks)
    assert x.shape == (32, 3, 2, 12, 8)
    d = x[:, :, :, :1] - x

    def products(a):
        return (a[:, :, 0] * a[:, :, 1]).mean(axis=(1, 2, 3))

    common = d.mean(1, keepdims=True)
    total = products(d)
    interaction = products(d - common)
    np.testing.assert_allclose(total, products(common) + interaction, atol=1e-10)
    ids = np.random.default_rng(72130001).integers(32, size=(5000, 32))
    den = total[ids].sum(1)
    if np.any(den <= 0):
        raise ValueError("Repeatable power not positive in every resample")
    share = 100 * interaction.mean() / total.mean()
    interval = 100 * np.percentile(interaction[ids].sum(1) / den, [2.5, 97.5])
    print("Charge-specific share of paired cross-moment in %", share, interval)
    for fn in ["paired_jepa", "direct_xy", "baseline"]:
        with np.load(sweep / "results" / f"{fn}.npz") as raw:
            for model, pred in raw.items():
                effect = (pred[:, :, :, :1, :, 0] - pred[..., 0])[:, :, :, None]

                def rmse(p):
                    return np.sqrt(((p - d[None]) ** 2).mean((1, 2, 3, 4, 5))).mean()

                print(
                    model,
                    "as recorded and averaged over loads (mm)",
                    rmse(effect),
                    rmse(effect.mean(2, keepdims=True)),
                )
    return share


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "sweep", type=Path, help="Physical-JEPA/sweep at the revision in environment.yaml"
    )
    audit(p.parse_args().sweep)
