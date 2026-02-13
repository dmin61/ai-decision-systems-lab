from copy import deepcopy
from decision_engine import DecisionEngine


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


