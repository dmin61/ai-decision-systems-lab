# AI Decision Systems Lab

Start here: docs/RUNBOOK.md

## Purpose

A controlled research environment for designing and evaluating reliable AI-assisted decision systems.

In this repo, **“AI-assisted”** means AI helps with:
- clarifying criteria and definitions
- surfacing hidden assumptions and semantic drift
- proposing tests, invariants, and minimal patches
- reviewing diffs and documentation

Final ranking and robustness evaluation are **deterministic, test-driven, and auditable**.

This lab focuses on:
- Deterministic decision modeling
- Explicit policy definition
- Formal invariants
- Sensitivity and fragility analysis
- Evaluation-first engineering

---

## Quickstart

### 1) Open repo and activate venv
PowerShell (Windows):

```powershell
cd "C:\Users\Douglas Min\ai-decision-systems-lab"
.\.venv\Scripts\Activate.ps1
```

If `.venv` is missing:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install pytest
```

### 2) Run tests
```powershell
python -m pytest -q
```

### 3) Generate a result from a payload JSON
This writes a local versioned file: `result_v1.json`, `result_v2.json`, etc.

```powershell
python experiments/weighted_decision_v1/run_from_json.py `
  experiments/<case_folder>/payload_v1.json `
  --out experiments/<case_folder> `
  --delta 0.10 `
  --decision-id <case_id>
```

Verify the result contains embedded payload + hash:

```powershell
Select-String -Path experiments\<case_folder>\result_v*.json -Pattern '"payload_sha256"', '"payload":', '"fragile"'
```

---

## The “resume in a month” checklist

When returning after time away, do this in order:

1) Confirm you are at repo root
```powershell
cd "C:\Users\Douglas Min\ai-decision-systems-lab"
```

2) Activate venv
```powershell
.\.venv\Scripts\Activate.ps1
```

3) Sanity check Git state
```powershell
git status
git log --oneline -10
```

4) Run tests
```powershell
python -m pytest -q
```

5) Open the most recent case folder you were working on and re-run the runner to generate a fresh `result_vX.json`.

---

## Architecture (v1)

### Core Engine
`experiments/weighted_decision_v1/decision_engine.py`

Implements:
- Weighted aggregation (0–10 scale scores)
- Weight constraints (allows 0, total weight must be > 0)
- Deterministic ranking
- Explicit failures on undefined configurations (no silent fallbacks)

### Payload Validator
`experiments/weighted_decision_v1/validator.py`

Implements:
- Structural validation of decision payloads (dict input, does not raise)
- Returns machine-readable error dicts with `path`, `code`, `message`
- Checks: missing or duplicate criteria, invalid weights, missing or extra or out-of-range scores, total weight > 0

### Sensitivity Layer
`experiments/weighted_decision_v1/sensitivity.py`

Implements:
- One-at-a-time weight perturbation
- Renormalization
- Fragility metrics including `flip_count`, `flip_rate`, `drivers`, `stable_top`, and `baseline_top`

### Interactive Payload Builder
`experiments/weighted_decision_v1/builder.py`

Implements:
- Interactive CLI: collects alternatives, calls Claude API to suggest criteria, elicits importance rankings, collects scores
- Writes `payload_v1.json` to a case folder derived from alternative names
- LLM used only for criteria suggestion; all other logic is deterministic
- Requires: `pip install anthropic` and `ANTHROPIC_API_KEY` env var

### Runner (payload JSON → result JSON)
`experiments/weighted_decision_v1/run_from_json.py`

Implements:
- Reads payload JSON
- Validates payload via `validator.py`
- Runs deterministic ranking + sensitivity analysis
- Writes `result_vX.json` in the case folder
- Embeds the full payload and a stable `payload_sha256`
- Adds top-level `fragile` boolean (true if `flip_rate > 0`)

Output contract:

- Invalid payload:
  - `status = "invalid"`
  - `fragile = null`
  - `errors = [...]`
- Valid payload:
  - `status = "ok"`
  - `fragile = true|false`
  - `score_gap = float|null` (rank 1 score minus rank 2 score; null if only one alternative)
  - `result.ranking = [...]`
  - `result.sensitivity = {...}`
  - `result.flip_threshold = {alt_1, alt_2, thresholds: {criterion: float|null}}`

### Evaluation Artifacts
`evaluation/metrics_definition_v1.md`

Documents:
- Metric definitions
- Interpretations
- Limitations

### Input Schema (informal template)
`systems/schema_v1.json` is an informal template illustrating the expected payload shape. It is not a formal JSON Schema.

---

## Reliability Guarantees (v1)

- Hard failure on undefined configurations
- Deterministic behavior under identical inputs
- Invariance under criteria reordering
- Robustness to zero-weight criteria (does not change ranking if scores exist)
- Explicit fragility quantification via sensitivity flips

---

## Decision case protocol (personal use)

Create a case folder:

```
experiments/<case_name>/
  payload_v1.json     # tracked in Git
  notes.md            # tracked in Git
  result_v*.json      # generated locally, ignored by Git
```

Recommended rules:
- Prefer integer scores 0–10 unless there is a reason not to
- Keep criteria semantics precise (example: “financial sufficiency” vs “financial upside”)
- Treat score changes as meaningful. Document why in `notes.md`
- Use fragility to detect unstable choices. `fragile = (flip_rate > 0)`

---

## Git policy for generated results

This repo is set up to track:
- code, tests, docs
- `payload_v1.json` and `notes.md` for cases

This repo is set up to ignore:
- generated `result_v*.json` files

Recommended `.gitignore` line:
```
experiments/**/result_v*.json
```

---

## AI-tool-agnostic workflow (use with any AI)

You can paste the following into Claude, Gemini, ChatGPT, Cursor, or another tool.

### Prompt 1: Senior reviewer mode (prevents eager refactors)
```text
You are a senior reviewer for a small deterministic Python decision system.

Rules:
- Do NOT refactor broadly.
- Do NOT change architecture.
- Do NOT add dependencies.
- Make minimal diffs only.
- If you propose a change: list patches (<=5) and label each SAFE-DOC, SAFE-CODE, or RISKY.
- Apply only SAFE patches unless I explicitly approve others.
- After changes: show a short diff summary and require `python -m pytest -q`.

First:
1) Summarize what the repo currently does (modules and responsibilities).
2) Identify top risks/inconsistencies.
3) Propose minimal patches.
```

### Prompt 2: Focused change request (minimal patch + tests)
```text
Task: Implement the following change with minimal diffs and tests.

Constraints:
- Only touch files necessary for this change.
- Keep function signatures stable unless required.
- Add or update tests to lock behavior.
- Run `python -m pytest -q` and report results.

Change request:
<PASTE CHANGE HERE>

Output format:
1) Patch list (files + intent)
2) Implementation notes (short)
3) Commands to verify
```

---

## Not Yet Included

- Joint perturbations (multi-criteria weight moves)
- Probabilistic uncertainty (Monte Carlo over weights and/or scores)
- Scenario bundles (best/base/worst worlds)
- Explanation layer (natural language “why” tied to deterministic evidence)
- LLM-assisted criteria generation (kept out of the deterministic core)

---

## Status

- Current: v1 deterministic engine + validator + sensitivity + runner
- Tests: run `python -m pytest -q`
- Next: expand robustness modeling (joint perturbations, uncertainty), and add usability improvements (case templates, prettier CLI output)

