"""Payload validator — structural checks returning machine-readable errors."""

from typing import Any, Dict, List


def validate_payload(payload: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    Validate a decision payload structure.

    Returns:
        A list of structured error dicts.
        If empty, payload is valid.
    """

    errors: List[Dict[str, str]] = []

    # --- Top-level structure ---
    if not isinstance(payload, dict):
        return [{
            "path": "",
            "code": "INVALID_TYPE",
            "message": "Payload must be a dictionary."
        }]

    criteria = payload.get("criteria")
    alternatives = payload.get("alternatives")

    if not isinstance(criteria, list) or not criteria:
        errors.append({
            "path": "criteria",
            "code": "INVALID_CRITERIA",
            "message": "criteria must be a non-empty list."
        })
    if not isinstance(alternatives, list) or not alternatives:
        errors.append({
            "path": "alternatives",
            "code": "INVALID_ALTERNATIVES",
            "message": "alternatives must be a non-empty list."
        })

    if errors:
        return errors

    # --- Validate criteria ---
    criterion_names = set()
    total_weight = 0.0

    for i, c in enumerate(criteria):
        path = f"criteria[{i}]"

        if not isinstance(c, dict):
            errors.append({
                "path": path,
                "code": "INVALID_TYPE",
                "message": "Each criterion must be a dictionary."
            })
            continue

        name = c.get("name")
        weight = c.get("weight")

        if not isinstance(name, str) or not name:
            errors.append({
                "path": f"{path}.name",
                "code": "INVALID_NAME",
                "message": "Criterion name must be a non-empty string."
            })
        else:
            if name in criterion_names:
                errors.append({
                    "path": f"{path}.name",
                    "code": "DUPLICATE_CRITERION",
                    "message": f"Duplicate criterion name '{name}'."
                })
            criterion_names.add(name)

        if not isinstance(weight, (int, float)) or weight < 0:
            errors.append({
                "path": f"{path}.weight",
                "code": "INVALID_WEIGHT",
                "message": "Weight must be a number >= 0."
            })
        else:
            total_weight += float(weight)

    if total_weight <= 0:
        errors.append({
            "path": "criteria",
            "code": "TOTAL_WEIGHT_ZERO",
            "message": "Total weight must be > 0."
        })

    # --- Validate alternatives ---
    for i, alt in enumerate(alternatives):
        path = f"alternatives[{i}]"

        if not isinstance(alt, dict):
            errors.append({
                "path": path,
                "code": "INVALID_TYPE",
                "message": "Each alternative must be a dictionary."
            })
            continue

        name = alt.get("name")
        scores = alt.get("scores")

        if not isinstance(name, str) or not name:
            errors.append({
                "path": f"{path}.name",
                "code": "INVALID_NAME",
                "message": "Alternative name must be a non-empty string."
            })

        if not isinstance(scores, dict):
            errors.append({
                "path": f"{path}.scores",
                "code": "INVALID_SCORES",
                "message": "Scores must be a dictionary."
            })
            continue

        # Check missing criteria
        for cname in criterion_names:
            if cname not in scores:
                errors.append({
                    "path": f"{path}.scores",
                    "code": "MISSING_SCORE",
                    "message": f"Missing score for criterion '{cname}'."
                })

        # Check extra criteria
        for sname in scores.keys():
            if sname not in criterion_names:
                errors.append({
                    "path": f"{path}.scores.{sname}",
                    "code": "UNKNOWN_CRITERION",
                    "message": f"Score provided for unknown criterion '{sname}'."
                })

        # Validate score ranges
        for sname, value in scores.items():
            if not isinstance(value, (int, float)) or not (0 <= value <= 10):
                errors.append({
                    "path": f"{path}.scores.{sname}",
                    "code": "INVALID_SCORE",
                    "message": "Scores must be numbers between 0 and 10."
                })

    return errors
