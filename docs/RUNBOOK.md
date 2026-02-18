# RUNBOOK — AI Decision Systems Lab

This runbook is designed so you can reopen this repo after weeks or months and get productive fast, even if you switch AI tools (Claude, Gemini, ChatGPT, Cursor, etc.). It is intentionally procedural.

---

## 0) Repo location and assumptions

- Repo root (Windows):  
  `C:\Users\Douglas Min\ai-decision-systems-lab`

- This repo uses:
  - a local virtual environment: `.venv`
  - `pytest` for tests
  - deterministic core modules under `experiments/weighted_decision_v1/`
  - “decision case” folders under `experiments/<case_name>/`

- Git policy (recommended):
  - Track: code, tests, docs, `payload_v1.json`, `notes.md`
  - Ignore: generated `result_v*.json`

---

## 1) Resume checklist (10–15 minutes)

### 1.1 Go to repo root
```powershell
cd "C:\Users\Douglas Min\ai-decision-systems-lab"
