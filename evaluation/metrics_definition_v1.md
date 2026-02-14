Purpose: quantify how fragile the top recommendation is to weight uncertainty.

baseline_top: the name of the top-ranked alternative under the original (unperturbed) weights.

delta: relative perturbation applied to one criterion weight at a time (up/down), then weights are renormalized to preserve original total weight.

flip_count: number of perturbation cases where the top choice differs from baseline.

total_cases: number of perturbation cases evaluated (2 × number of criteria, minus any degenerate skipped cases).

flip_rate: flip_count / total_cases. Interpretable as “fragility index” on 
0
,
1
0,1.

drivers: dict mapping criterion -> flip occurrences (only counts cases that flipped the top).

stable_top: flip_rate == 0 (no flips observed under the tested perturbations).

Limitations: one-at-a-time only (no joint uncertainty), not probabilistic, tie-breaking can affect flips, results depend on the chosen delta.