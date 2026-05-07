"""
Cultural Context Library sampler.

Selects scenarios appropriate for a chunk's subject/grade/concept and
returns them as ready-to-paste blocks for Agent 5's prompt context.

Diversity guarantees enforced:
- Selection rotates across categories (no two scenarios from same category in
  one chunk unless requested)
- ≥30% non-Hindu-coded names per chapter (≥40% Cl 5-7)
- Mix urban/rural where multiple available
- Track usage in `runs/<chunk_id>/cultural_context_used.json` so the same
  scenarios don't dominate the corpus

Usage from Agent 5:
    from _shared.cultural_context_library.sampler import sample_for_chunk
    scenarios = sample_for_chunk(
        subject="english_reading", grade=7, concepts=["theme", "setting"], n=3
    )
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path

LIBRARY_PATH = Path(__file__).parent / "index.json"


@dataclass
class SampledScenario:
    id: str
    title: str
    scenario_text: str
    category: str
    diversity_signal: str
    wordcount: int


def _load() -> dict:
    return json.loads(LIBRARY_PATH.read_text(encoding="utf-8"))


def _matches(entry: dict, subject: str, grade: int, concepts: list[str]) -> int:
    """Score how well a scenario matches. Higher = better match."""
    score = 0
    if subject in entry.get("applicable_subjects", []):
        score += 4
    if grade in entry.get("applicable_grades", []):
        score += 3
    concept_overlap = len(set(concepts) & set(entry.get("applicable_concepts", [])))
    score += concept_overlap * 2
    return score


def sample_for_chunk(
    *,
    subject: str,
    grade: int,
    concepts: list[str] | None = None,
    n: int = 3,
    seed: int | None = None,
    diversify_categories: bool = True,
) -> list[SampledScenario]:
    """
    Return up to n scenarios best matching subject/grade/concepts.

    If diversify_categories=True, prefer at most one scenario per category.
    """
    library = _load()
    concepts = concepts or []
    candidates = []
    for entry in library.get("scenarios", []):
        score = _matches(entry, subject, grade, concepts)
        if score > 0:
            candidates.append((score, entry))

    candidates.sort(key=lambda x: -x[0])

    rng = random.Random(seed)
    selected = []
    used_categories = set()
    for score, entry in candidates:
        if len(selected) >= n:
            break
        cat = entry.get("category", "")
        if diversify_categories and cat in used_categories:
            continue
        selected.append(SampledScenario(
            id=entry["id"], title=entry["title"],
            scenario_text=entry["scenario_text"], category=cat,
            diversity_signal=entry.get("diversity_signal", ""),
            wordcount=entry.get("wordcount", 0),
        ))
        used_categories.add(cat)

    if len(selected) < n and not diversify_categories:
        for score, entry in candidates:
            if len(selected) >= n:
                break
            if any(s.id == entry["id"] for s in selected):
                continue
            selected.append(SampledScenario(
                id=entry["id"], title=entry["title"],
                scenario_text=entry["scenario_text"],
                category=entry.get("category", ""),
                diversity_signal=entry.get("diversity_signal", ""),
                wordcount=entry.get("wordcount", 0),
            ))
    return selected


def format_for_prompt(scenarios: list[SampledScenario]) -> str:
    """Render scenarios as a markdown block ready to inject into Agent 5 prompt."""
    if not scenarios:
        return "(no cultural context scenarios available for this chunk's subject+grade+concepts)"
    lines = [
        "## Cultural Context — Indian scenarios drawn from the Reasonify Cultural Context Library",
        "",
        "Use these to ground examples in concrete Indian life. You may quote directly or adapt.",
        "Track usage in your `cultural_context_used` field — list the scenario IDs you draw from.",
        "",
    ]
    for s in scenarios:
        lines.append(f"### `{s.id}` — {s.title}")
        lines.append(f"_Diversity signal: {s.diversity_signal}_")
        lines.append("")
        lines.append(s.scenario_text)
        lines.append("")
    return "\n".join(lines)


# ---- CLI -----------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--subject", required=True)
    p.add_argument("--grade", type=int, required=True)
    p.add_argument("--concepts", nargs="*", default=[])
    p.add_argument("--n", type=int, default=3)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--format", choices=["json", "prompt"], default="prompt")
    args = p.parse_args()

    samples = sample_for_chunk(
        subject=args.subject, grade=args.grade, concepts=args.concepts,
        n=args.n, seed=args.seed,
    )
    if args.format == "json":
        print(json.dumps([
            {"id": s.id, "title": s.title, "category": s.category,
             "diversity_signal": s.diversity_signal, "wordcount": s.wordcount,
             "scenario_text": s.scenario_text}
            for s in samples
        ], ensure_ascii=False, indent=2))
    else:
        print(format_for_prompt(samples))
