"""Tests for pure helper functions in builder.py."""

import pytest

from builder import _ranks_to_weights, _to_slug


class TestToSlug:
    def test_two_alternatives_uses_vs(self):
        slug = _to_slug(["Lifelong Learner", "Insurance"])
        assert "vs" in slug

    def test_strips_option_prefix(self):
        slug = _to_slug(["Option A - Lifelong Learner", "Option B - Insurance"])
        assert "lifelong" in slug
        assert "insurance" in slug
        assert "vs" in slug

    def test_three_alternatives_no_vs(self):
        slug = _to_slug(["Alpha", "Beta", "Gamma"])
        assert "vs" not in slug
        assert "_" in slug

    def test_output_is_lowercase(self):
        slug = _to_slug(["ALPHA", "BETA"])
        assert slug == slug.lower()

    def test_no_extractable_words_fallback(self):
        slug = _to_slug(["---", "---"])
        assert slug == "decision"


class TestRanksToWeights:
    def test_sums_to_one_three_criteria(self):
        assert sum(_ranks_to_weights([1, 2, 3])) == pytest.approx(1.0)

    def test_rank_1_gets_highest_weight(self):
        w = _ranks_to_weights([1, 2, 3])
        assert w[0] > w[1] > w[2]

    def test_sums_to_one_six_criteria(self):
        assert sum(_ranks_to_weights([1, 2, 3, 4, 5, 6])) == pytest.approx(1.0)

    def test_two_item_proportions(self):
        # rank 1 of 2: (2+1-1)=2 points; rank 2 of 2: (2+1-2)=1 point → 2/3 and 1/3
        w = _ranks_to_weights([1, 2])
        assert w[0] == pytest.approx(2 / 3, abs=1e-4)
        assert w[1] == pytest.approx(1 / 3, abs=1e-4)

    def test_reversed_ranks_reverses_weights(self):
        w_asc = _ranks_to_weights([1, 2, 3])
        w_desc = _ranks_to_weights([3, 2, 1])
        assert w_asc == list(reversed(w_desc))
