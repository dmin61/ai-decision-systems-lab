"""Tests for the Weighted Decision Engine v1."""

import pytest

from decision_engine import Alternative, Criterion, DecisionEngine
from sensitivity import flip_threshold, weight_sensitivity
from validator import validate_payload



# ── Criterion tests ──────────────────────────────────────────────────────────


class TestCriterion:
    def test_valid_weight(self):
        c = Criterion(name="cost", weight=0.5)
        assert c.name == "cost"
        assert c.weight == 0.5

    def test_weight_boundaries(self):
        assert Criterion(name="a", weight=0.0).weight == 0.0
        assert Criterion(name="b", weight=1.0).weight == 1.0

    def test_weight_below_zero_raises(self):
        with pytest.raises(ValueError):
            Criterion(name="bad", weight=-0.1)

    def test_weight_above_one_raises(self):
        with pytest.raises(ValueError):
            Criterion(name="bad", weight=1.1)


# ── Alternative tests ────────────────────────────────────────────────────────


class TestAlternative:
    def test_set_score(self):
        alt = Alternative(name="Option A")
        alt.set_score("cost", 7.0)
        assert alt.scores["cost"] == 7.0

    def test_score_below_zero_raises(self):
        alt = Alternative(name="Option A")
        with pytest.raises(ValueError):
            alt.set_score("cost", -1.0)

    def test_score_above_ten_raises(self):
        alt = Alternative(name="Option A")
        with pytest.raises(ValueError):
            alt.set_score("cost", 10.5)


# ── Engine tests ─────────────────────────────────────────────────────────────


def _build_engine() -> DecisionEngine:
    """Helper: build a simple engine with 2 criteria and 2 alternatives."""
    engine = DecisionEngine()
    engine.add_criterion("cost", weight=0.6)
    engine.add_criterion("quality", weight=0.4)

    a = engine.add_alternative("Option A")
    a.set_score("cost", 8.0)
    a.set_score("quality", 5.0)

    b = engine.add_alternative("Option B")
    b.set_score("cost", 4.0)
    b.set_score("quality", 9.0)

    return engine


class TestDecisionEngine:
    def test_score_calculation(self):
        engine = _build_engine()
        alt_a = engine.alternatives[0]
        # (8*0.6 + 5*0.4) / (0.6+0.4) = 6.8
        assert engine.score(alt_a) == pytest.approx(6.8)

    def test_rank_order(self):
        engine = _build_engine()
        result = engine.rank()
        assert result[0]["name"] == "Option A"
        assert result[1]["name"] == "Option B"
        assert result[0]["rank"] == 1
        assert result[1]["rank"] == 2

    def test_rank_scores(self):
        engine = _build_engine()
        result = engine.rank()
        assert result[0]["score"] == pytest.approx(6.8)
        # (4*0.6 + 9*0.4) / 1.0 = 6.0
        assert result[1]["score"] == pytest.approx(6.0)

    def test_equal_weights(self):
        engine = DecisionEngine()
        engine.add_criterion("x", weight=0.5)
        engine.add_criterion("y", weight=0.5)

        a = engine.add_alternative("A")
        a.set_score("x", 10.0)
        a.set_score("y", 0.0)

        assert engine.score(a) == pytest.approx(5.0)

    def test_single_criterion(self):
        engine = DecisionEngine()
        engine.add_criterion("only", weight=1.0)
        a = engine.add_alternative("Solo")
        a.set_score("only", 7.5)
        assert engine.score(a) == pytest.approx(7.5)

    def test_missing_scores_raises(self):
        engine = DecisionEngine()
        engine.add_criterion("cost", weight=0.5)
        engine.add_alternative("Incomplete")
        with pytest.raises(ValueError, match="missing scores"):
            engine.rank()

    def test_no_criteria_raises(self):
        engine = DecisionEngine()
        engine.add_alternative("A")
        with pytest.raises(ValueError, match="criterion"):
            engine.rank()

    def test_no_alternatives_raises(self):
        engine = DecisionEngine()
        engine.add_criterion("cost", weight=0.5)
        with pytest.raises(ValueError, match="alternative"):
            engine.rank()

    def test_three_way_ranking(self):
        engine = DecisionEngine()
        engine.add_criterion("speed", weight=0.3)
        engine.add_criterion("accuracy", weight=0.7)

        a = engine.add_alternative("Fast")
        a.set_score("speed", 10.0)
        a.set_score("accuracy", 2.0)

        b = engine.add_alternative("Accurate")
        b.set_score("speed", 3.0)
        b.set_score("accuracy", 10.0)

        c = engine.add_alternative("Balanced")
        c.set_score("speed", 7.0)
        c.set_score("accuracy", 7.0)

        result = engine.rank()
        names = [r["name"] for r in result]
        assert names == ["Accurate", "Balanced", "Fast"]
    
    def test_total_weight_zero_raises(self):
        engine = DecisionEngine()
        engine.add_criterion("x", weight=0.0)
        engine.add_criterion("y", weight=0.0)

        a = engine.add_alternative("A")
        a.set_score("x", 5.0)
        a.set_score("y", 5.0)

        with pytest.raises(ValueError, match="total weight"):
            engine.rank()

    def test_zero_weight_criterion_does_not_change_ranking(self):
        engine = DecisionEngine()
        engine.add_criterion("cost", weight=0.6)
        engine.add_criterion("quality", weight=0.4)

        a = engine.add_alternative("A")
        a.set_score("cost", 8.0); a.set_score("quality", 5.0)

        b = engine.add_alternative("B")
        b.set_score("cost", 4.0); b.set_score("quality", 9.0)

        base = [r["name"] for r in engine.rank()]

        # Add a criterion with zero weight
        engine.add_criterion("noise", weight=0.0)
        a.set_score("noise", 0.0)
        b.set_score("noise", 10.0)

        after = [r["name"] for r in engine.rank()]
        assert base == after

    def test_criteria_order_invariance(self):
        e1 = DecisionEngine()
        e1.add_criterion("cost", weight=0.6)
        e1.add_criterion("quality", weight=0.4)

        e2 = DecisionEngine()
        e2.add_criterion("quality", weight=0.4)
        e2.add_criterion("cost", weight=0.6)

        for e in (e1, e2):
            a = e.add_alternative("A")
            a.set_score("cost", 8.0); a.set_score("quality", 5.0)
            b = e.add_alternative("B")
            b.set_score("cost", 4.0); b.set_score("quality", 9.0)

        assert [r["name"] for r in e1.rank()] == [r["name"] for r in e2.rank()]
        assert [r["score"] for r in e1.rank()] == pytest.approx([r["score"] for r in e2.rank()])

    def test_weight_sensitivity_stable_top(self):
        engine = DecisionEngine()
        engine.add_criterion("cost", weight=0.6)
        engine.add_criterion("quality", weight=0.4)

        a = engine.add_alternative("A")
        a.set_score("cost", 9.0); a.set_score("quality", 6.0)

        b = engine.add_alternative("B")
        b.set_score("cost", 4.0); b.set_score("quality", 9.0)

        report = weight_sensitivity(engine, delta=0.1)
        assert report["baseline_top"] == "A"
        assert report["stable_top"] is True

    def test_weight_sensitivity_detects_flip(self):
        engine = DecisionEngine()
        engine.add_criterion("cost", weight=0.5)
        engine.add_criterion("quality", weight=0.5)

        a = engine.add_alternative("A")
        a.set_score("cost", 9.0); a.set_score("quality", 5.0)

        b = engine.add_alternative("B")
        b.set_score("cost", 5.0); b.set_score("quality", 9.0)

        report = weight_sensitivity(engine, delta=0.2)
        assert report["baseline_top"] in ("A", "B")  # tie-breaking may vary
        assert report["stable_top"] is False

    def test_weight_sensitivity_flip_rate_zero_when_stable(self):
        engine = DecisionEngine()
        engine.add_criterion("cost", weight=0.6)
        engine.add_criterion("quality", weight=0.4)

        a = engine.add_alternative("A")
        a.set_score("cost", 9.0); a.set_score("quality", 6.0)
        b = engine.add_alternative("B")
        b.set_score("cost", 4.0); b.set_score("quality", 9.0)

        report = weight_sensitivity(engine, delta=0.1)
        assert report["flip_rate"] == 0.0
        assert report["drivers"] == {}

    def test_weight_sensitivity_flip_rate_positive_when_unstable(self):
        engine = DecisionEngine()
        engine.add_criterion("cost", weight=0.5)
        engine.add_criterion("quality", weight=0.5)

        a = engine.add_alternative("A")
        a.set_score("cost", 9.0); a.set_score("quality", 5.0)
        b = engine.add_alternative("B")
        b.set_score("cost", 5.0); b.set_score("quality", 9.0)

        report = weight_sensitivity(engine, delta=0.2)
        assert report["flip_rate"] > 0.0
        assert len(report["drivers"]) > 0


#--- Validator tests ────────────────────────────────────────────────────────────

class TestValidator:
    def test_validator_accepts_valid_payload(self):
        payload = {
            "criteria": [
                {"name": "cost", "weight": 0.6},
                {"name": "quality", "weight": 0.4},
            ],
            "alternatives": [
                {"name": "A", "scores": {"cost": 8.0, "quality": 5.0}},
                {"name": "B", "scores": {"cost": 4.0, "quality": 9.0}},
            ],
        }
        errors = validate_payload(payload)
        assert errors == []

    def test_validator_rejects_total_weight_zero(self):
        payload = {
            "criteria": [
                {"name": "cost", "weight": 0.0},
                {"name": "quality", "weight": 0.0},
            ],
            "alternatives": [
                {"name": "A", "scores": {"cost": 5.0, "quality": 5.0}},
            ],
        }
        errors = validate_payload(payload)
        assert any(e["code"] == "TOTAL_WEIGHT_ZERO" for e in errors)

    def test_validator_detects_missing_score(self):
        payload = {
            "criteria": [
                {"name": "cost", "weight": 0.5},
                {"name": "quality", "weight": 0.5},
            ],
            "alternatives": [
                {"name": "A", "scores": {"cost": 7.0}},  # missing quality
            ],
        }
        errors = validate_payload(payload)
        assert any(e["code"] == "MISSING_SCORE" and "quality" in e["message"] for e in errors)

    def test_validator_rejects_unknown_criterion_score(self):
        payload = {
            "criteria": [
                {"name": "cost", "weight": 1.0},
            ],
            "alternatives": [
                {"name": "A", "scores": {"cost": 7.0, "speed": 9.0}},  # speed not defined
            ],
        }
        errors = validate_payload(payload)
        assert any(e["code"] == "UNKNOWN_CRITERION" and "speed" in e["message"] for e in errors)

    def test_validator_rejects_score_out_of_range(self):
        payload = {
            "criteria": [
                {"name": "cost", "weight": 1.0},
            ],
            "alternatives": [
                {"name": "A", "scores": {"cost": 11.0}},  # out of range
            ],
        }
        errors = validate_payload(payload)
        assert any(e["code"] == "INVALID_SCORE" for e in errors)


# ── Flip threshold tests ──────────────────────────────────────────────────────


def _build_flippable() -> DecisionEngine:
    """X leads via high weight on 'secondary'; Y dominates on 'primary'.
    Analytically: scores flip when either criterion's weight reaches 0.5.
    """
    engine = DecisionEngine()
    engine.add_criterion("primary", weight=0.3)
    engine.add_criterion("secondary", weight=0.7)
    x = engine.add_alternative("X")
    x.set_score("primary", 2.0)
    x.set_score("secondary", 9.0)
    y = engine.add_alternative("Y")
    y.set_score("primary", 9.0)
    y.set_score("secondary", 2.0)
    return engine


class TestFlipThreshold:
    def test_returns_none_for_single_alternative(self):
        engine = DecisionEngine()
        engine.add_criterion("c", weight=1.0)
        a = engine.add_alternative("Solo")
        a.set_score("c", 5.0)
        assert flip_threshold(engine) is None

    def test_identifies_top_pair(self):
        result = flip_threshold(_build_flippable())
        assert result["alt_1"] == "X"
        assert result["alt_2"] == "Y"

    def test_threshold_for_increasing_weight(self):
        # Increasing "primary" weight to 0.5 causes Y to overtake X
        # Analytical: (9-2)*x + (2-9)*(1-x) = 0 → 7x - 7 + 7x = 0 → x = 0.5
        result = flip_threshold(_build_flippable())
        assert result["thresholds"]["primary"] == pytest.approx(0.5, abs=1e-4)

    def test_threshold_for_decreasing_weight(self):
        # Decreasing "secondary" weight to 0.5 also causes Y to overtake X
        result = flip_threshold(_build_flippable())
        assert result["thresholds"]["secondary"] == pytest.approx(0.5, abs=1e-4)

    def test_no_flip_when_alt1_dominates_all_criteria(self):
        engine = DecisionEngine()
        engine.add_criterion("c1", weight=0.5)
        engine.add_criterion("c2", weight=0.5)
        a = engine.add_alternative("Leader")
        a.set_score("c1", 9.0)
        a.set_score("c2", 9.0)
        b = engine.add_alternative("Follower")
        b.set_score("c1", 2.0)
        b.set_score("c2", 2.0)
        result = flip_threshold(engine)
        assert result["thresholds"]["c1"] is None
        assert result["thresholds"]["c2"] is None

    def test_equal_criterion_score_gives_no_threshold(self):
        # Equal scores on c1 → varying c1 weight can never cause a strict flip
        engine = DecisionEngine()
        engine.add_criterion("c1", weight=0.5)
        engine.add_criterion("c2", weight=0.5)
        a = engine.add_alternative("A")
        a.set_score("c1", 5.0)
        a.set_score("c2", 9.0)
        b = engine.add_alternative("B")
        b.set_score("c1", 5.0)
        b.set_score("c2", 3.0)
        result = flip_threshold(engine)
        assert result["thresholds"]["c1"] is None
