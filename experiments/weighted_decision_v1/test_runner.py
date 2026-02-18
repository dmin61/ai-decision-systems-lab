from pathlib import Path
import json

import pytest

from run_from_json import _next_result_path, run_from_payload


def test_next_result_path_increments(tmp_path: Path):
    (tmp_path / "result_v1.json").write_text("{}", encoding="utf-8")
    (tmp_path / "result_v3.json").write_text("{}", encoding="utf-8")
    p = _next_result_path(tmp_path)
    assert p.name == "result_v4.json"


def test_run_from_payload_invalid_returns_structured_errors():
    payload = {"criteria": [], "alternatives": []}
    report = run_from_payload(payload)
    assert report["status"] == "invalid"
    assert report["fragile"] is None
    assert "errors" in report


def test_run_from_payload_score_gap_two_alternatives():
    payload = {
        "criteria": [
            {"name": "cost", "weight": 0.6},
            {"name": "quality", "weight": 0.4},
        ],
        "alternatives": [
            {"name": "A", "scores": {"cost": 8.0, "quality": 5.0}},  # score: 6.8
            {"name": "B", "scores": {"cost": 4.0, "quality": 9.0}},  # score: 6.0
        ],
    }
    report = run_from_payload(payload)
    assert report["status"] == "ok"
    assert "score_gap" in report
    assert report["score_gap"] == pytest.approx(0.8, abs=1e-4)


def test_run_from_payload_score_gap_single_alternative():
    payload = {
        "criteria": [{"name": "cost", "weight": 1.0}],
        "alternatives": [{"name": "Solo", "scores": {"cost": 7.0}}],
    }
    report = run_from_payload(payload)
    assert report["status"] == "ok"
    assert report["score_gap"] is None


def test_run_from_payload_includes_flip_threshold():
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
    report = run_from_payload(payload)
    assert report["status"] == "ok"
    ft = report["result"]["flip_threshold"]
    assert ft["alt_1"] == "A"
    assert ft["alt_2"] == "B"
    assert "cost" in ft["thresholds"]
    assert "quality" in ft["thresholds"]
