"""Weighted Decision Engine v1 — score alternatives against weighted criteria."""

from dataclasses import dataclass, field


@dataclass
class Criterion:
    """A single evaluation criterion with a name and importance weight."""

    name: str
    weight: float  # 0.0–1.0

    def __post_init__(self):
        if not 0.0 <= self.weight <= 1.0:
            raise ValueError(f"Weight must be between 0.0 and 1.0, got {self.weight}")


@dataclass
class Alternative:
    """An option being evaluated, with scores per criterion."""

    name: str
    scores: dict[str, float] = field(default_factory=dict)  # criterion name → score (0–10)

    def set_score(self, criterion_name: str, score: float):
        if not 0.0 <= score <= 10.0:
            raise ValueError(f"Score must be between 0.0 and 10.0, got {score}")
        self.scores[criterion_name] = score


class DecisionEngine:
    """Evaluates alternatives against weighted criteria and produces a ranked result."""

    def __init__(self):
        self.criteria: list[Criterion] = []
        self.alternatives: list[Alternative] = []

    def add_criterion(self, name: str, weight: float) -> Criterion:
        criterion = Criterion(name=name, weight=weight)
        self.criteria.append(criterion)
        return criterion

    def add_alternative(self, name: str) -> Alternative:
        alternative = Alternative(name=name)
        self.alternatives.append(alternative)
        return alternative

    def _validate(self):
        if not self.criteria:
            raise ValueError("At least one criterion is required")
        if not self.alternatives:
            raise ValueError("At least one alternative is required")
        criterion_names = {c.name for c in self.criteria}
        for alt in self.alternatives:
            missing = criterion_names - set(alt.scores.keys())
            if missing:
                raise ValueError(
                    f"Alternative '{alt.name}' is missing scores for: {', '.join(sorted(missing))}"
                )

    def _total_weight(self) -> float:
        return sum(c.weight for c in self.criteria)

    def score(self, alternative: Alternative) -> float:
        """Return the weighted score for a single alternative (0–10 scale)."""
        total_weight = self._total_weight()
        if total_weight <= 0:
            raise ValueError("total weight must be > 0")

        weighted_sum = sum(
            alternative.scores[c.name] * c.weight for c in self.criteria
        )
        return weighted_sum / total_weight

    def rank(self) -> list[dict]:
        """Validate inputs, score every alternative, and return them ranked best-first.

        Returns a list of dicts with keys: rank, name, score, scores_detail.
        """
        self._validate()
        scored = [
            {"name": alt.name, "score": round(self.score(alt), 4), "scores_detail": dict(alt.scores)}
            for alt in self.alternatives
        ]
        scored.sort(key=lambda x: x["score"], reverse=True)
        for i, entry in enumerate(scored, start=1):
            entry["rank"] = i
        return scored
