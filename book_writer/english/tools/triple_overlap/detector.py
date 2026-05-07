"""
Triple-overlap detector (Stage 5 of detection cascade).

Detects multi-axis content matching even when individual elements are
renamed. The Blackwood test applied with technical precision.

Three axes:
  1. CHARACTER OVERLAP — same character function and traits, possibly renamed
  2. SETTING OVERLAP — same setting type (village school, mountain pass,
     courtroom) with same role in the narrative
  3. PLOT-BEAT OVERLAP — same event sequence (problem → escalation →
     resolution) with matching beats

Verdicts:
  - 0 of 3 = PASS
  - 1 of 3 = PASS (single-axis match is generic literary commonality)
  - 2 of 3 = SOFT_WARN (editor review)
  - 3 of 3 = HARD_BLOCK (derivative authoring even with renamed entities)

This is an LLM-judge stage. The prompt asks the judge to fill in a 3-cell
binary table, and the orchestrator counts the cells.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path

PROMPT_TEMPLATE = """\
You are checking whether a chapter chunk shows multi-axis derivative
authorship pattern. Even when individual elements are renamed, multi-axis
overlap = derivative.

Source NCERT chapter:
  Title: {ncert_chapter_title}
  Author: {author}
  Brief plot: {plot_summary}
  Key characters and functions:
{characters}
  Setting: {setting}

Reasonify chunk's comprehension passage / fresh examples / comparative
analysis (the sections most likely to drift):

--- BEGIN ---
{passages_text}
--- END ---

Fill in this table. For each axis, mark YES or NO.

axis_1_character_overlap:
  Question: Does the chunk's fresh content include a character serving the
  same function as a NCERT character (mentor / antagonist / unreliable
  narrator / sacrificial foil), possibly under a different name?
  Answer: YES if any chunk character maps to a NCERT character function,
  with at least 3 traits matching. Else NO.

axis_2_setting_overlap:
  Question: Does the chunk's fresh content occur in the same kind of setting
  as the NCERT chapter (village school in a hill town / urban courtroom /
  family farm / military camp), playing the same narrative role?
  Answer: YES if setting type and narrative role both match. Else NO.

axis_3_plot_beat_overlap:
  Question: Does the chunk's fresh content follow a similar event sequence
  to the NCERT chapter — same problem type, same escalation pattern, same
  kind of resolution?
  Answer: YES if sequence matches across at least 3 of {{problem, rising
  action, climax, resolution}}. Else NO.

Answer JSON only:
{{
  "axis_1_character_overlap": "YES" | "NO",
  "axis_1_evidence": "...",
  "axis_2_setting_overlap": "YES" | "NO",
  "axis_2_evidence": "...",
  "axis_3_plot_beat_overlap": "YES" | "NO",
  "axis_3_evidence": "...",
  "confidence": "high" | "medium" | "low"
}}
"""


@dataclass
class TripleOverlapResult:
    verdict: str  # PASS | SOFT_WARN | HARD_BLOCK
    overlap_count: int  # 0, 1, 2, or 3
    axis_1_character: bool
    axis_2_setting: bool
    axis_3_plot_beat: bool
    evidence: dict[str, str]
    confidence: str
    raw_llm_response: str = ""

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def build_prompt(passages_text: str, chapter_meta: dict) -> str:
    chars = chapter_meta.get("characters", [])
    if isinstance(chars, list):
        chars_text = "\n".join(f"  - {c}" for c in chars) or "  (none provided)"
    else:
        chars_text = json.dumps(chars, ensure_ascii=False, indent=2)
    return PROMPT_TEMPLATE.format(
        ncert_chapter_title=chapter_meta.get("title", "Unknown"),
        author=chapter_meta.get("author", "Unknown"),
        plot_summary=chapter_meta.get("plot_summary", "Not provided"),
        characters=chars_text,
        setting=chapter_meta.get("setting", "Not provided"),
        passages_text=passages_text,
    )


def parse_llm_response(response_text: str) -> TripleOverlapResult:
    import re
    try:
        data = json.loads(response_text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", response_text, re.DOTALL)
        if not m:
            return TripleOverlapResult(
                verdict="HARD_BLOCK", overlap_count=3,
                axis_1_character=True, axis_2_setting=True, axis_3_plot_beat=True,
                evidence={"parse_error": "LLM response did not contain valid JSON"},
                confidence="low", raw_llm_response=response_text,
            )
        data = json.loads(m.group())

    a1 = data.get("axis_1_character_overlap", "NO") == "YES"
    a2 = data.get("axis_2_setting_overlap", "NO") == "YES"
    a3 = data.get("axis_3_plot_beat_overlap", "NO") == "YES"
    count = sum([a1, a2, a3])

    if count == 3:
        verdict = "HARD_BLOCK"
    elif count == 2:
        verdict = "SOFT_WARN"
    else:
        verdict = "PASS"

    return TripleOverlapResult(
        verdict=verdict,
        overlap_count=count,
        axis_1_character=a1,
        axis_2_setting=a2,
        axis_3_plot_beat=a3,
        evidence={
            "axis_1": data.get("axis_1_evidence", ""),
            "axis_2": data.get("axis_2_evidence", ""),
            "axis_3": data.get("axis_3_evidence", ""),
        },
        confidence=data.get("confidence", "medium"),
        raw_llm_response=response_text,
    )


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--chunk-file", required=True)
    p.add_argument("--chapter-meta", required=True)
    p.add_argument("--print-prompt-only", action="store_true")
    args = p.parse_args()

    chunk = json.loads(Path(args.chunk_file).read_text(encoding="utf-8"))
    sections_to_check = []
    for section in ["comparative_analysis", "comprehension_passages", "setting_and_atmosphere"]:
        v = chunk.get(section)
        if v:
            sections_to_check.append(f"=== {section} ===\n{json.dumps(v, ensure_ascii=False, indent=2)}")
    passages_text = "\n\n".join(sections_to_check)

    meta = json.loads(Path(args.chapter_meta).read_text(encoding="utf-8"))
    prompt = build_prompt(passages_text, meta)

    if args.print_prompt_only:
        print(prompt)
    else:
        import sys
        print("ERROR: invoke a judge LLM.", file=sys.stderr)
        print(prompt)
