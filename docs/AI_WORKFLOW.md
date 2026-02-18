# AI_WORKFLOW — Tool-Agnostic Rules for Using AI in This Repo

These rules are designed so you can use any AI tool (Claude, Gemini, ChatGPT, Cursor, etc.) without the project drifting into uncontrolled refactors.

Goal: AI helps your thinking and engineering discipline. The deterministic engine and tests remain the source of truth.

---

## 1) What “AI-assisted” means here

AI is used for:
- clarifying criteria semantics and definitions
- surfacing hidden assumptions and semantic drift
- proposing tests, invariants, and minimal patches
- reviewing diffs and documentation
- helping draft structured artifacts (payloads, notes, reports)

AI is not used for:
- making the final decision
- silently rewriting or refactoring the system
- changing semantics without explicit discussion

---

## 2) Core principles

- **Deterministic and auditable**: same input → same output, with explicit weights and scores
- **Evaluation-first**: tests define behavior and prevent regressions
- **Minimal diffs**: small, intentional changes only
- **Explicit boundaries**:
  - engine logic can raise exceptions
  - payload validation returns structured error dicts

---

## 3) Roles and boundaries

Allowed AI roles:
- senior reviewer (risks, inconsistencies, doc fixes)
- test designer (minimal but high-value tests)
- patch proposer (small diffs, clear intent)
- documentation editor (runbooks, READMEs)

Not allowed unless explicitly requested:
- repo-wide refactors
- directory reorganization
- adding dependencies or frameworks
- changing scoring or sensitivity semantics “to improve it”

---

## 4) Non-negotiable constraints for AI changes

When asking an AI tool to modify code/docs, require:

1. Propose a patch list (≤ 5 patches) before applying changes
2. Label each patch: SAFE-DOC, SAFE-CODE, or RISKY
3. Apply only SAFE-* patches unless you explicitly approve RISKY
4. No new dependencies unless you explicitly request them
5. Any behavior change requires tests
6. After changes: run `python -m pytest -q` and report output
7. Provide a diff summary (`git diff --stat`)

---

## 5) Standard change sequence

1. State current behavior (2–4 bullets)
2. State desired behavior (one sentence)
3. Patch list (≤ 5 patches)
4. Apply approved patches
5. Verify with tests + diff summary
6. Commit only after verification

---

## 6) Risk classification guide

SAFE-DOC:
- README formatting
- clarifying module responsibilities
- updating runbook steps
- documenting semantics and limitations

SAFE-CODE:
- small bug fix with a targeted test
- validation improvement with tests
- docstrings, typing, minor guardrails (no behavior drift)

RISKY:
- changing scoring semantics
- changing sensitivity methodology
- adding dependencies
- reorganizing modules/directories
- merging validator and engine boundaries

---

## 7) Quality bars

- Determinism: avoid randomness in the engine
- Explicit errors: no silent fallbacks for correctness
- Invariants tested (when applicable):
  - criteria order invariance
  - scale invariance
  - zero-weight behavior
  - total weight > 0
- Keep the public API small and stable

---

## 8) “Definition of done” for any change

Before committing:
- diff is minimal and intentional
- tests pass (`python -m pytest -q`)
- docs updated if usage/behavior changed
- commit message states intent clearly
