from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from decision_engine import DecisionEngine
from sensitivity import flip_threshold, weight_sensitivity
from validator import validate_payload


_VERSION_RE = re.compile(r"^result_v(\d+)\.json$")

def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _next_result_path(out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    max_v = 0
    for p in out_dir.iterdir():
        m = _VERSION_RE.match(p.name)
        if m:
            max_v = max(max_v, int(m.group(1)))
    return out_dir / f"result_v{max_v + 1}.json"


def _build_engine_from_payload(payload: Dict[str, Any]) -> DecisionEngine:
    engine = DecisionEngine()
    for c in payload["criteria"]:
        engine.add_criterion(c["name"], c["weight"])
    for alt in payload["alternatives"]:
        a = engine.add_alternative(alt["name"])
        for cname, score in alt["scores"].items():
            a.set_score(cname, score)
    return engine


def run_from_payload(payload: Dict[str, Any], *, delta: float = 0.1) -> Dict[str, Any]:
    errors = validate_payload(payload)
    if errors:
        return {
            "status": "invalid",
            "fragile": None,
            "errors": errors,
            "generated_at": _utc_now_iso(),
        }

    engine = _build_engine_from_payload(payload)
    ranking = engine.rank()
    sensitivity = weight_sensitivity(engine, delta=delta)

    fragile = (sensitivity.get("flip_rate", 0.0) > 0.0)
    score_gap = round(ranking[0]["score"] - ranking[1]["score"], 4) if len(ranking) >= 2 else None

    return {
        "status": "ok",
        "fragile": fragile,
        "score_gap": score_gap,
        "result": {
            "ranking": ranking,
            "sensitivity": sensitivity,
            "flip_threshold": flip_threshold(engine),
        },
        "generated_at": _utc_now_iso(),
    }


def _stable_payload_json(payload: Dict[str, Any]) -> str:
    # Stable ordering so hashes are reproducible
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run_from_json_file(
    payload_path: Path,
    *,
    out_dir: Path,
    delta: float = 0.1,
    decision_id: Optional[str] = None,
) -> Path:
    payload_path = payload_path.resolve()
    out_dir = out_dir.resolve()

    payload = json.loads(payload_path.read_text(encoding="utf-8"))
    report = run_from_payload(payload, delta=delta)

    payload_text = _stable_payload_json(payload)

    # Attach traceability metadata (safe, deterministic)
    report["payload_file"] = str(payload_path)
    report["decision_id"] = decision_id or out_dir.name
    report["delta"] = delta

    # Embed full payload for self-contained archives
    report["payload"] = payload
    report["payload_sha256"] = _sha256(payload_text)

    out_path = _next_result_path(out_dir)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_path


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Run decision engine from a payload JSON file.")
    parser.add_argument("payload", type=str, help="Path to payload JSON.")
    parser.add_argument("--out", type=str, required=True, help="Output directory (will store result_vX.json).")
    parser.add_argument("--delta", type=float, default=0.1, help="Sensitivity delta (default: 0.1).")
    parser.add_argument("--decision-id", type=str, default=None, help="Optional decision id to embed in result.")
    args = parser.parse_args()

    out_path = run_from_json_file(
        Path(args.payload),
        out_dir=Path(args.out),
        delta=args.delta,
        decision_id=args.decision_id,
    )
    print(str(out_path))


if __name__ == "__main__":
    main()
