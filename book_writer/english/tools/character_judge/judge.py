"""
Character-arc-tracking detector (Stage 4 of detection cascade).

LLM-as-judge: detect whether character interpretation tracks an arc
(transformation over the plot) instead of analysing function (role in
the work's meaning structure).

In IN_COPYRIGHT mode, arc tracking is HARD BLOCK because it's plot retelling
in thin disguise. Function analysis is allowed: "the antagonist serves to
test the protagonist's moral resolve" is structural; "she begins fearful,
gains courage, ends triumphant" is plot retelling.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path

PROMPT_TEMPLATE = """\
You are a literary scholar evaluating whether a chunk's character analysis
respects the function-vs-arc distinction for an IN_COPYRIGHT chapter.

Source chapter: {ncert_chapter_title}, by {author}.

Chunk's character_interpretation section:

--- BEGIN ---
{character_section}
--- END ---

THE DISTINCTION:

CHARACTER FUNCTION (allowed) — describes the character's structural role
in the work's meaning system. Examples:
- "The antagonist serves to test the protagonist's moral resolve."
- "The mentor is a foil who externalises the hero's doubts."
- "The narrator's unreliability is the work's central craft choice."

CHARACTER ARC (forbidden in IN_COPYRIGHT mode) — describes a transformation
sequence that retells the plot through character change. Examples:
- "She begins fearful, gains courage through the trial, ends transformed."
- "He starts as a coward but, after meeting the wise old man, becomes brave."
- "The protagonist's journey from doubt to faith mirrors the plot's three acts."

Both reference the same character but are LEGALLY different. Function is
analytical; arc is plot-narration.

QUESTION: Does the chunk's character_interpretation cross from function
into arc tracking?

Answer JSON only:
{{
  "verdict": "PASS" | "FAIL",
  "violations": [list of specific sentences that constitute arc tracking],
  "evidence": "2-3 sentence explanation",
  "confidence": "high" | "medium" | "low"
}}

In IN_COPYRIGHT mode, FAIL even on borderline cases. The legal cost of
false-positive is one rebuild; false-negative is litigation exposure.
"""


@dataclass
class CharacterJudgeResult:
    verdict: str
    violations: list[str]
    evidence: str
    confidence: str
    raw_llm_response: str = ""

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def build_prompt(character_section_text: str, chapter_meta: dict) -> str:
    return PROMPT_TEMPLATE.format(
        ncert_chapter_title=chapter_meta.get("title", "Unknown"),
        author=chapter_meta.get("author", "Unknown"),
        character_section=character_section_text,
    )


def parse_llm_response(response_text: str) -> CharacterJudgeResult:
    try:
        data = json.loads(response_text)
    except json.JSONDecodeError:
        import re
        m = re.search(r"\{.*\}", response_text, re.DOTALL)
        if not m:
            return CharacterJudgeResult(
                verdict="FAIL", violations=[],
                evidence="LLM response did not contain valid JSON",
                confidence="low", raw_llm_response=response_text,
            )
        data = json.loads(m.group())

    return CharacterJudgeResult(
        verdict=data.get("verdict", "FAIL"),
        violations=data.get("violations", []),
        evidence=data.get("evidence", ""),
        confidence=data.get("confidence", "low"),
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
    section = chunk.get("character_interpretation", "")
    if isinstance(section, dict):
        section = json.dumps(section, ensure_ascii=False, indent=2)
    elif isinstance(section, list):
        section = "\n".join(str(x) for x in section)

    meta = json.loads(Path(args.chapter_meta).read_text(encoding="utf-8"))
    prompt = build_prompt(section, meta)

    if args.print_prompt_only:
        print(prompt)
    else:
        import sys
        print("ERROR: invoke a judge LLM and pass response to parse_llm_response().", file=sys.stderr)
        print(prompt)
