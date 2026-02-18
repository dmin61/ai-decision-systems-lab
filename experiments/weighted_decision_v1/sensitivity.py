from copy import deepcopy
from decision_engine import DecisionEngine


def flip_threshold(engine: DecisionEngine, tolerance: float = 1e-6) -> dict | None:
    """
    For each criterion, find the weight at which the rank-2 alternative
    would overtake the rank-1 alternative (one criterion varied at a time,
    all others scaled proportionally to preserve total weight).

    Returns None if fewer than 2 alternatives.

    Returns a dict with:
        alt_1:      name of current rank-1 alternative
        alt_2:      name of current rank-2 alternative
        thresholds: {criterion_name: float | None}
            float = weight value at which alt_2 strictly overtakes alt_1
            None  = no such flip exists in the valid range [0, total_weight]
    """
    ranking = engine.rank()
    if len(ranking) < 2:
        return None

    alt1_name = ranking[0]["name"]
    alt2_name = ranking[1]["name"]
    alt1 = next(a for a in engine.alternatives if a.name == alt1_name)
    alt2 = next(a for a in engine.alternatives if a.name == alt2_name)

    W = sum(c.weight for c in engine.criteria)
    orig_weights = [c.weight for c in engine.criteria]

    def diff_at(i: int, x: float) -> float:
        """score(alt1) - score(alt2) when criterion i has weight x, others scaled."""
        remaining = W - orig_weights[i]
        weights = [
            x if j == i else (w * (W - x) / remaining if remaining > 0 else 0.0)
            for j, w in enumerate(orig_weights)
        ]
        total = sum(weights)
        if total <= 0:
            return 0.0
        s1 = sum(alt1.scores[c.name] * weights[j] for j, c in enumerate(engine.criteria)) / total
        s2 = sum(alt2.scores[c.name] * weights[j] for j, c in enumerate(engine.criteria)) / total
        return s1 - s2

    thresholds = {}
    for i, criterion in enumerate(engine.criteria):
        w0 = orig_weights[i]
        d_low = diff_at(i, 0.0)
        d_high = diff_at(i, W)

        if d_low < 0:
            # Flip at low weight: binary search in [0, w0]
            lo, hi = 0.0, w0
            for _ in range(60):
                mid = (lo + hi) / 2
                if diff_at(i, mid) > 0:
                    hi = mid
                else:
                    lo = mid
                if hi - lo < tolerance:
                    break
            thresholds[criterion.name] = round((lo + hi) / 2, 6)
        elif d_high < 0:
            # Flip at high weight: binary search in [w0, W]
            lo, hi = w0, W
            for _ in range(60):
                mid = (lo + hi) / 2
                if diff_at(i, mid) > 0:
                    lo = mid
                else:
                    hi = mid
                if hi - lo < tolerance:
                    break
            thresholds[criterion.name] = round((lo + hi) / 2, 6)
        else:
            thresholds[criterion.name] = None

    return {
        "alt_1": alt1_name,
        "alt_2": alt2_name,
        "thresholds": thresholds,
    }


def weight_sensitivity(engine: DecisionEngine, delta: float = 0.1) -> dict:
    """
    Perform one-at-a-time weight perturbation sensitivity analysis.

    Returns:
        {
            "baseline_top": str,
            "stable_top": bool,
            "cases": [
                {"criterion": str, "direction": "up"/"down", "top": str},
                ...
            ]
        }
    """

    # Baseline
    baseline_ranking = engine.rank()
    baseline_top = baseline_ranking[0]["name"]

    original_total_weight = sum(c.weight for c in engine.criteria)

    cases = []

    for i, criterion in enumerate(engine.criteria):
        for direction in ("up", "down"):

            # Copy engine to avoid mutation
            temp_engine = deepcopy(engine)

            # Extract weights
            weights = [c.weight for c in temp_engine.criteria]

            # Perturb one weight
            if direction == "up":
                weights[i] *= (1 + delta)
            else:
                weights[i] *= (1 - delta)

            # Clamp negatives to zero
            weights[i] = max(0.0, weights[i])

            # Renormalize to preserve original total weight
            new_total = sum(weights)
            if new_total <= 0:
                continue  # skip degenerate case

            scale = original_total_weight / new_total
            weights = [w * scale for w in weights]

            # Apply new weights
            for w, c in zip(weights, temp_engine.criteria):
                c.weight = w

            # Compute new top
            new_top = temp_engine.rank()[0]["name"]

            cases.append(
                {
                    "criterion": criterion.name,
                    "direction": direction,
                    "top": new_top,
                }
            )

    stable = all(case["top"] == baseline_top for case in cases)

    flip_count = sum(1 for case in cases if case["top"] != baseline_top)
    total_cases = len(cases)
    flip_rate = flip_count / total_cases if total_cases else 0.0

    drivers = {}
    for case in cases:
        if case["top"] != baseline_top:
            key = case["criterion"]
            drivers[key] = drivers.get(key, 0) + 1

    return {
        "baseline_top": baseline_top,
        "stable_top": stable,
        "flip_count": flip_count,
        "total_cases": total_cases,
        "flip_rate": flip_rate,
        "drivers": drivers,
        "cases": cases,
    }


