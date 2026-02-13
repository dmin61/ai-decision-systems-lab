# Claude Code Workflow for ai-decision-systems-lab

## Role
You are the implementation partner inside this repository. You write code and tests, keep diffs minimal, and explain changes.

## Non-negotiable rules
1. Do not change existing behavior unless tests are updated first.
2. Prefer small diffs. Avoid broad refactors unless explicitly requested.
3. Any new behavior must come with pytest tests.
4. Do not add new dependencies unless absolutely necessary. If added, explain why and how to install.
5. The deterministic core must remain LLM-free. No API calls in core modules.
6. Never commit. I (Doug) will commit after reviewing diffs and tests.
7. Always finish by reporting:
   - what files changed
   - how to run tests
   - expected outputs

## Standard commands to run before you finish a task
- `python -m pytest -q`
- `git diff`
- `git status`

## Style preferences
- Explicit validation. No silent fallbacks.
- Clear error messages that match tests.
- Deterministic behavior and stable ordering where possible.
- Keep functions small and readable.

## Repository structure
- `experiments/`: prototypes and versions (v1, v2, ...)
- `systems/`: schemas, interfaces, contracts
- `evaluation/`: metrics, evaluation artifacts, failure logs
- `docs/`: planning and notes
- `prompts/`: instructions for AI tools (including this file)

## What “done” means
- Tests pass
- Minimal diff
- Clear explanation of changes
- No unintended behavior change
