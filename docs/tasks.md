# Task Queue (Claude Code)

## Now (low risk, foundation work)
1) Add `systems/schema_v1.json` describing the decision input contract (criteria/weights/alternatives/scores).
   - Keep it simple and human-readable.
   - Add `systems/schema_notes_v1.md` explaining constraints and examples.

2) Add a new module `experiments/weighted_decision_v1/validator.py` with:
   - `validate_payload(payload: dict) -> list[dict]`
   - returns structured errors (no exceptions) with fields: path, code, message
   - No new dependencies.

3) Add tests for validator in `experiments/weighted_decision_v1/test_cases.py`:
   - missing criteria
   - invalid weight
   - missing score
   - extra score criterion
   - score out of range

## Next (AI-augmented boundary)
4) Add a CLI script `experiments/weighted_decision_v1/run_from_json.py`:
   - reads JSON file
   - validates payload
   - if valid: ranks + runs sensitivity and prints a compact report
   - if invalid: prints structured errors

## Later (evaluation rigor)
5) Extend sensitivity to support Monte Carlo weight sampling (no AI):
   - define weight uncertainty model
   - produce distribution of top choice + flip probability
