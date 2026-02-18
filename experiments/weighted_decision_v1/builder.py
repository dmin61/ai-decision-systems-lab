"""Interactive decision payload builder.

Collects alternatives, calls Claude API to suggest criteria, elicits importance
rankings, collects scores per alternative, and writes payload_v1.json ready for
run_from_json.py.

Usage:
    python experiments/weighted_decision_v1/builder.py

Requires:
    pip install anthropic
    ANTHROPIC_API_KEY environment variable set
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path


# ── Pure helper functions (testable, no I/O) ─────────────────────────────────


def _to_slug(alternatives: list[str]) -> str:
    """Derive a case folder slug from alternative names.

    Strips 'Option X -' prefixes, extracts first content word per alternative,
    lowercases, removes non-alphanumeric characters.
    Two alternatives → 'word1_vs_word2'.
    Three or four alternatives → 'word1_word2_word3'.
    Fallback if no words extracted: 'decision'.
    """
    words = []
    for alt in alternatives:
        stripped = re.sub(r"^option\s+\w+\s*[-:]\s*", "", alt.strip(), flags=re.IGNORECASE)
        stripped = stripped or alt.strip()
        first = re.split(r"\s+", stripped)[0]
        word = re.sub(r"[^a-z0-9]", "", first.lower())
        if word:
            words.append(word)
    if not words:
        return "decision"
    if len(words) == 2:
        return f"{words[0]}_vs_{words[1]}"
    return "_".join(words)


def _ranks_to_weights(ranks: list[int]) -> list[float]:
    """Convert importance ranks (1 = most important) to proportional weights.

    Uses linear point distribution: rank r of n gets (n+1-r) points.
    Weights are normalized to sum to 1.0.

    Example (n=3, ranks [1,2,3]): weights ≈ [0.5, 0.333, 0.167]
    """
    n = len(ranks)
    points = [n + 1 - r for r in ranks]
    total = sum(points)
    return [round(p / total, 6) for p in points]


# ── LLM call ─────────────────────────────────────────────────────────────────


def _suggest_criteria(context: str, alternatives: list[str]) -> list[dict]:
    """Call Claude API to suggest 4-6 evaluation criteria for this decision.

    Returns: [{"name": "snake_case_name", "definition": "one-line definition"}, ...]

    Raises SystemExit if anthropic is not installed or ANTHROPIC_API_KEY is unset.
    Raises ValueError if the API response cannot be parsed as JSON.
    """
    try:
        import anthropic
    except ImportError:
        print("Error: anthropic package not installed.")
        print("Run: pip install anthropic")
        sys.exit(1)

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY environment variable is not set.")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    alts_text = "\n".join(f"- {a}" for a in alternatives)
    prompt = (
        f"Decision context: {context}\n\n"
        f"Alternatives:\n{alts_text}\n\n"
        "Suggest 4-6 evaluation criteria for comparing these alternatives.\n"
        "Return ONLY valid JSON in this exact format:\n"
        '{"criteria": [{"name": "snake_case_name", "definition": "one-line definition"}, ...]}\n\n'
        "Rules:\n"
        "- Use snake_case names (e.g., financial_sufficiency, not financial-sufficiency)\n"
        "- Definitions must be specific to THIS decision, not generic\n"
        "- Distinguish semantically precise concepts (e.g., sufficiency vs upside)\n"
        "- 4 criteria minimum, 6 maximum"
    )

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError(f"Could not parse JSON from API response:\n{raw}")
    data = json.loads(match.group())
    return data["criteria"]


# ── Interactive I/O ───────────────────────────────────────────────────────────


def _collect_alternatives() -> list[str]:
    """Prompt for 2-4 alternatives. Blank line ends input."""
    print("\nEnter alternatives (2-4). Enter a blank line when done.")
    alternatives: list[str] = []
    while len(alternatives) < 4:
        n = len(alternatives) + 1
        val = input(f"  Alternative {n}: ").strip()
        if not val:
            if len(alternatives) < 2:
                print("  At least 2 alternatives are required.")
                continue
            break
        alternatives.append(val)
    return alternatives


def _review_criteria(suggested: list[dict]) -> list[dict]:
    """Display suggested criteria and prompt the user to accept or enter manually."""
    print("\nSuggested criteria:")
    for i, c in enumerate(suggested, 1):
        print(f"  {i}. {c['name']:<30} — {c['definition']}")
    while True:
        choice = input("\nAccept all? [y/n]: ").strip().lower()
        if choice == "y":
            return suggested
        if choice == "n":
            return _enter_criteria_manually()
        print("  Please enter y or n.")


def _enter_criteria_manually() -> list[dict]:
    """Fallback: collect criteria name and definition directly from the user."""
    print("\nEnter criteria manually (2-6). Enter a blank line when done.")
    criteria: list[dict] = []
    while len(criteria) < 6:
        n = len(criteria) + 1
        name = input(f"  Criterion {n} name (snake_case): ").strip()
        if not name:
            if len(criteria) < 2:
                print("  At least 2 criteria are required.")
                continue
            break
        defn = input(f"  Definition: ").strip()
        criteria.append({"name": name, "definition": defn})
    return criteria


def _collect_ranks(criteria: list[dict]) -> list[int]:
    """Prompt the user to assign a unique importance rank to each criterion."""
    n = len(criteria)
    print(f"\nRank each criterion by importance (1 = most important, {n} = least).")
    print("  Each rank must be unique.")
    while True:
        ranks: list[int] = []
        for c in criteria:
            while True:
                raw = input(f"  {c['name']} [1-{n}]: ").strip()
                try:
                    r = int(raw)
                    if 1 <= r <= n:
                        ranks.append(r)
                        break
                    print(f"    Must be between 1 and {n}.")
                except ValueError:
                    print("    Enter a whole number.")
        if len(set(ranks)) == n:
            return ranks
        print(f"  Duplicate ranks detected — each rank must appear exactly once. Re-entering.")


def _collect_scores(alternatives: list[str], criteria: list[dict]) -> list[dict]:
    """Prompt the user to score each alternative on each criterion (0-10)."""
    alts_data: list[dict] = []
    for alt in alternatives:
        print(f"\n=== {alt} ===")
        scores: dict[str, float] = {}
        for c in criteria:
            while True:
                raw = input(f"  {c['name']} — {c['definition']}\n  Score (0-10): ").strip()
                try:
                    score = float(raw)
                    if 0.0 <= score <= 10.0:
                        scores[c["name"]] = score
                        break
                    print("    Must be between 0 and 10.")
                except ValueError:
                    print("    Enter a number.")
        alts_data.append({"name": alt, "scores": scores})
    return alts_data


# ── Payload assembly and save ─────────────────────────────────────────────────


def _build_payload(
    alternatives_data: list[dict],
    criteria: list[dict],
    weights: list[float],
) -> dict:
    """Assemble the standard decision payload dict."""
    return {
        "criteria": [
            {"name": c["name"], "weight": w}
            for c, w in zip(criteria, weights)
        ],
        "alternatives": alternatives_data,
    }


def _save_payload(payload: dict, case_slug: str, repo_root: Path) -> Path:
    """Write payload_v1.json to experiments/<case_slug>/. Warns if overwriting."""
    case_dir = repo_root / "experiments" / case_slug
    case_dir.mkdir(parents=True, exist_ok=True)
    out_path = case_dir / "payload_v1.json"
    if out_path.exists():
        print(f"\nWarning: {out_path} already exists and will be overwritten.")
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path


# ── Orchestrator ──────────────────────────────────────────────────────────────


def build_payload_interactive(repo_root: Path | None = None) -> Path:
    """Run the full interactive payload builder. Returns path to written payload_v1.json.

    Steps:
    1. Collect decision context and alternatives
    2. Suggest criteria via Claude API (fallback: manual entry on error)
    3. User reviews criteria (accept or enter manually)
    4. User ranks criteria; weights derived proportionally
    5. User scores each alternative on each criterion
    6. Payload written to experiments/<slug>/payload_v1.json
    """
    if repo_root is None:
        repo_root = Path(__file__).resolve().parents[2]

    print("=== Decision Builder ===")
    context = input("\nWhat decision are you making? (1-2 sentences)\n> ").strip()

    alternatives = _collect_alternatives()

    print("\nSuggesting criteria via Claude API...")
    try:
        suggested = _suggest_criteria(context, alternatives)
        criteria = _review_criteria(suggested)
    except (ValueError, Exception) as e:
        print(f"  API call failed: {e}")
        print("  Switching to manual criteria entry.")
        criteria = _enter_criteria_manually()

    ranks = _collect_ranks(criteria)
    weights = _ranks_to_weights(ranks)

    print("\nWeights derived from rankings:")
    for c, r, w in zip(criteria, ranks, weights):
        print(f"  {c['name']:<30}  rank {r}  →  weight {w:.3f}")

    alternatives_data = _collect_scores(alternatives, criteria)

    payload = _build_payload(alternatives_data, criteria, weights)
    case_slug = _to_slug(alternatives)
    out_path = _save_payload(payload, case_slug, repo_root)

    print(f"\nPayload saved to: {out_path}")
    return out_path


def main() -> None:
    build_payload_interactive()


if __name__ == "__main__":
    main()
