"""
Light Chunk Extractor.

Deterministic transformation: Singularity Chunk → Light Chunk.
No LLM call needed. Used for fast preview / mobile / low-bandwidth.

Algorithm:
  1. Title from chapter_metadata.title
  2. primary_explanation: first 150 words of thematic_interpretation
  3. key_points: extracted from explanation_blocks where present, else
     first sentences of each section
  4. one_worked_example: highest-marks question with answer_path
  5. three_practice_problems: pick 3 questions covering 3 Bloom levels
  6. estimated_minutes: ⌈base / 4⌉ (target: 15 min max)
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path


def extract_first_sentences(text: str, n: int = 1) -> str:
    if not text:
        return ""
    sents = re.split(r"(?<=[.!?])\s+", text)
    return " ".join(sents[:n]).strip()


def trim_to_words(text: str, n: int) -> str:
    words = text.split()
    if len(words) <= n:
        return text
    return " ".join(words[:n]) + "..."


def extract_light_chunk(base_chunk: dict) -> dict:
    meta = base_chunk.get("chapter_metadata", {})
    light_id = f"light_{uuid.uuid4().hex[:12]}"

    # primary_explanation
    thematic = base_chunk.get("thematic_interpretation", "")
    if isinstance(thematic, dict):
        thematic = thematic.get("main_analysis", "")
    primary = trim_to_words(str(thematic), 150)

    # key_points
    key_points = []
    for section_name in ["thematic_interpretation", "craft_analysis",
                         "character_interpretation", "setting_and_atmosphere",
                         "comparative_analysis"]:
        section = base_chunk.get(section_name)
        if isinstance(section, dict):
            section = section.get("main_analysis", "")
        if section:
            sent = extract_first_sentences(str(section), n=1)
            if sent:
                key_points.append(sent)
    key_points = key_points[:5]
    while len(key_points) < 3 and base_chunk.get("contextual_framing"):
        sents = re.split(r"(?<=[.!?])\s+", base_chunk["contextual_framing"])
        for s in sents:
            if s.strip() and s.strip() not in key_points:
                key_points.append(s.strip())
                if len(key_points) >= 3:
                    break
        break

    # one_worked_example
    questions = (
        base_chunk.get("exam_preparation", {})
        .get("reasonify_original_questions", [])
    )
    if not questions:
        # Fallback: use NCERT questions addressed
        questions = (
            base_chunk.get("exam_preparation", {})
            .get("ncert_questions_addressed", [])
        )

    # Highest-marks question with at least one answer path or approach
    candidates = sorted(
        questions,
        key=lambda q: -(q.get("marks") or 0),
    )
    worked = None
    for q in candidates:
        approach = ""
        if q.get("answer_paths"):
            approach = "; ".join(q["answer_paths"][0].get("steps", [])[:3])
        elif q.get("approach"):
            approach = q.get("approach", "")
        if approach:
            worked = {
                "stem": q.get("stem", ""),
                "approach": trim_to_words(approach, 80),
            }
            break
    if not worked and questions:
        worked = {"stem": questions[0].get("stem", ""), "approach": questions[0].get("approach", "")}

    # three_practice_problems — diverse Bloom
    seen_blooms = set()
    practice = []
    for q in questions:
        if len(practice) >= 3:
            break
        bl = q.get("blooms_level", "")
        if bl in seen_blooms:
            continue
        practice.append({
            "stem": q.get("stem", ""),
            "marks": q.get("marks") or 2,
        })
        seen_blooms.add(bl)
    while len(practice) < 3 and len(practice) < len(questions):
        for q in questions:
            if any(p["stem"] == q.get("stem") for p in practice):
                continue
            practice.append({"stem": q.get("stem", ""), "marks": q.get("marks") or 2})
            if len(practice) >= 3:
                break

    # estimated_minutes
    base_minutes = meta.get("estimated_minutes", 30) or 30
    light_minutes = max(5, min(15, base_minutes // 3))

    return {
        "schema": "light-chunk-1.0",
        "id": light_id,
        "base_chunk_id": base_chunk.get("id") or "missing_base_id",
        "title": meta.get("title", ""),
        "primary_explanation": primary,
        "key_points": key_points,
        "one_worked_example": worked or {"stem": "", "approach": ""},
        "three_practice_problems": practice[:3],
        "estimated_minutes": light_minutes,
    }


# ---- CLI -----------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--base-chunk", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()

    base = json.loads(Path(args.base_chunk).read_text(encoding="utf-8"))
    light = extract_light_chunk(base)
    Path(args.output).write_text(json.dumps(light, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}; light chunk id={light['id']}")
