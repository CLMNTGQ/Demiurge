# 0002. Keep intermediate motor force refresh experimental

27 December 2026 · Engineering decision · [Results and reproduction](../REFRESH.md)

The corrected DOF lookup and the timing of the force sample are independent choices. The original force-refresh experiment preceded the lookup repair. The new comparison holds the repaired lookup fixed and changes only the timing.

Keep the original sampling schedule in the reference scenario. Use the refreshed variant in isolated engineering runs. It improves support timing across the three development starts while four of nine endpoints still fail the original tolerance. The [local contact intervention](../INTERVAL.md) suppresses collisions on private copies for diagnosis only. It is never a robot action or a viable production fix.

A future change must retain the replay and independent settling requirements, pass the complete reference screen and survive separate branch-level checks for the intended use. Keep the 50 + 70 diagnostic data with the evaluator. Do not mix the original 60 + 20 archives with a corrected bank or change study criteria based on these checks.
