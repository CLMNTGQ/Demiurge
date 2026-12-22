# Does subtracting two possible actions cancel integration drift?

23 December 2026 · Development diagnostic. Written before running the eight-action comparison. The command-6 continuation and the [failure of the original screen](CROSSING.md) were already visible. Keep the 5 mm rule and the hold on downstream use.

## Hypothesis and rejection rule

A world model might target changes in motion across candidate actions. If the time step moves all endpoints together, subtraction will cancel that shift. The competing explanation is that each command changes how integration error propagates through contact and feedback.

For one fixed snapshot and horizon, let $x_{a,h}$ be trunk XY in launch coordinates (mm) for correction $a$ and suffix step $h$. Set $e_a=x_{a,2.5}-x_{a,1.25}$, with step lengths in ms. Measure ordinary and pairwise drift by

$$
A^2=\frac{1}{8}\sum_a\|e_a\|^2,\qquad
P^2=\frac{1}{28}\sum_{a<b}\|e_a-e_b\|^2.
$$

Compare $P<A$ at the 2.4 s endpoint for **every** snapshot. Any failure rejects a general cancellation claim on these six states. Report pooled RMS values, each state separately and the same check at 1.4 s (+400 ms after branching). The 28 contrasts reuse eight endpoints. Compute the common share $\|\bar e\|^2/A^2$ where defined. By centering, $P^2=(16/7)(A^2-\|\bar e\|^2)$. The share must exceed 9/16 for cancellation to win in these units.

## Design

1. Reproduce the [archived](results/crossing/trials.csv) command-6 launch, seed 20261222, 67.5 g payload, 7.9 mm gap. Use rigid ground first and then fast and slow plates, each at 2.5 and 1.25 ms. Require matching full trace digests. Preserve one complete [snapshot](FORK-DESIGN.md) after 50 policy ticks per surface and origin step.
2. Restore each snapshot for each correction 0 through 7 at each suffix step. Run 70 ticks with ordinary feedback, the existing motor delay and four motor updates per policy tick. Require command 6 at the native step to match uninterrupted continuation. Repeat all branches in reverse order. Stop on any mismatch, invalid clock, nonfinite sample or warning. Include all branches, including any loss of posture.
3. At +400 and +1,400 ms, record both XY endpoints, minimum suffix alignment, the RMS and maximum drift and counts over 5 mm. Use the 5 mm count descriptively for differences. Keep the original independently settled criterion unchanged. For each action pair compute $D_h=x_{a,h}-x_{b,h}$. Compare RMS $\|D_h\|$ over both resolutions to $P$. Count pairs where $\|D_{2.5}-D_{1.25}\|$ reaches the smaller of the two signal norms. Neither step is a physical reference.
4. As a secondary check, replace $x$ with fast minus slow XY per action at fixed origin step. Compare the resulting double differences across suffix steps. Also count forward double differences with the same strict sign and magnitude exceeding absolute step drift at both resolutions. The two plates have different prefix histories. This analysis concerns conditional numerical sensitivity only.

One exposed development launch, no training or ranking, no reserved families, no transfer of labels. A large action signal can survive while the much smaller change in that signal between floors remains unresolved.
