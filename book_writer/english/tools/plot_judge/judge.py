"""
Plot-beat preservation detector (Stage 3 of detection cascade).

LLM-as-judge: given the chunk and the chapter_meta, ask a judge LLM whether
the chunk's narrative passages (especially `comparative_analysis` and
`comprehension_passages` from Agent 6) follow the same plot beats as the
NCERT chapter.

Plot beats: setup → inciting incident → rising action → climax → falling
action → resolution. If the chunk's analysis or fresh examples mirror this
sequence with the same kind of events at each beat, that's plot-pattern
preservation = derivative.

This stub provides the prompt template + response schema. The judge LLM is
invoked by the orchestrator using the configured model (Claude/Gemini).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path

PROMPT_TEMPLATE = """\
You are a literary scholar evaluating whether a chapter analysis preserves
the plot structure of a copyrighted source.

Source chapter (NCERT): {ncert_chapter_title}, Class {ncert_class},
Textbook {ncert_textbook}, by {author}.

NCERT chapter plot beats (from chapter_meta):
{plot_beats_json}

Chunk under analysis (Reasonify Prose Chapter Chunk):

--- BEGIN CHUNK ---
{chunk_text}
--- END CHUNK ---

QUESTION: Does the chunk reproduce the source's plot beats?

Specifically check:
1. Does any section of the chunk (especially comparative_analysis,
   comprehension_passages, or setting_and_atmosphere) follow the same
   sequence of events as the NCERT chapter?
2. Are characters with identical functions placed in matching plot positions
   (e.g., antagonist in same beat, mentor in same beat)?
3. Does the chunk's analytical narrative implicitly retell the plot through
   thematic exposition?

Answer JSON only:
{{
  "verdict": "PASS" | "FAIL",
  "matched_beats": [list of NCERT plot beats that appear preserved in the chunk],
  "evidence": "explanation in 2-3 sentences citing specific chunk passages",
  "confidence": "high" | "medium" | "low"
}}

Be strict. Plot-beat preservation = HARD BLOCK in IN_COPYRIGHT mode. If
in doubt, FAIL.
"""


@dataclass
class PlotJudgeResult:
    verdict: str  # PASS | FAIL
    matched_beats: list[str]
    evidence: str
    confidence: str
    raw_llm_response: str = ""

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def build_prompt(chunk_text: str, chapter_meta: dict) -> str:
    return PROMPT_TEMPLATE.format(
        ncert_chapter_title=chapter_meta.get("title", "Unknown"),
        ncert_class=chapter_meta.get("class", "?"),
        ncert_textbook=chapter_meta.get("textbook", "?"),
        author=chapter_meta.get("author", "Unknown"),
        plot_beats_json=json.dumps(chapter_meta.get("plot_beats", []), ensure_ascii=False, indent=2),
        chunk_text=chunk_text,
    )


def parse_llm_response(response_text: str) -> PlotJudgeResult:
    """Parse the JSON response from the judge LLM."""
    try:
        data = json.loads(response_text)
    except json.JSONDecodeError:
        # Try to extract JSON from a code-fenced response
        import re
        m = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", response_text, re.DOTALL)
        if not m:
            return PlotJudgeResult(
                verdict="FAIL",
                matched_beats=[],
                evidence="LLM response did not contain valid JSON",
                confidence="low",
                raw_llm_response=response_text,
            )
        data = json.loads(m.group())

    return PlotJudgeResult(
        verdict=data.get("verdict", "FAIL"),
        matched_beats=data.get("matched_beats", []),
        evidence=data.get("evidence", ""),
        confidence=data.get("confidence", "low"),
        raw_llm_response=response_text,
    )


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--chunk-file", required=True)
    p.add_argument("--chapter-meta", required=True)
    p.add_argument("--print-prompt-only", action="store_true",
                   help="Output the prompt for piping to a model; do not invoke")
    args = p.parse_args()

    chunk_text = Path(args.chunk_file).read_text(encoding="utf-8")
    meta = json.loads(Path(args.chapter_meta).read_text(encoding="utf-8"))
    prompt = build_prompt(chunk_text, meta)

    if args.print_prompt_only:
        print(prompt)
    else:
        # Production: invoke the configured judge LLM here
        print("ERROR: invoke a judge LLM and pass the response to parse_llm_response().", file=__import__("sys").stderr)
        print(prompt)
