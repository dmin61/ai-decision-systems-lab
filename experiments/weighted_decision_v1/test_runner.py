from pathlib import Path
import json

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
