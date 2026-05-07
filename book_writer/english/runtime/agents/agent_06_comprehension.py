"""
Agent 6 — Comprehension Passage Generator.

Produces FRESH comprehension passages for student practice. Critical:
these passages must NOT mirror the NCERT chapter (no reused character
names, no reused settings, no reused plot beats — Triple Overlap rule).

For literary chapters, comprehension passages serve a different purpose
than scene-retelling: they test the same reading skill (theme inference,
craft awareness, vocabulary in context) using completely independent
material.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from english.runtime.agents.base import BaseAgent
from english.tools._common.utils import load_json


PROMPT_PROLOGUE = """\
You are Agent 6 (Comprehension Passage Generator). Produce 2-3 ORIGINAL
comprehension passages that test the same reading skills as the NCERT
chapter, but with completely independent content.

ABSOLUTE rules — any violation = REJECT:
1. NO character names from the NCERT chapter (or its source work)
2. NO settings matching the NCERT chapter type+role
3. NO plot beats matching the NCERT chapter sequence
4. NO themes that uniquely identify this chapter (general themes are fine —
   "loss" is fine; the very specific theme that drives THIS chapter's plot is
   not)
5. Cultural context: Indian setting, gender-balanced characters, ≥30%
   non-Hindu-coded names if generating for Cl 5-7 (more diverse names by
   default)
6. Each passage 200-400 words for Cl 5-7; 300-500 words for Cl 8-10
7. Each passage tests skills present in the spec's craft_elements

SKILLS TO TEST (per passage, pick 2-3 from spec):
- theme inference
- POV recognition
- tone/register identification
- figurative language interpretation
- vocabulary in context
- character function recognition (NOT character arc)
- author's craft choice analysis

Format response as JSON only.
"""

OUTPUT_SCHEMA = """\
{
  "schema": "comprehension-passages-1.0",
  "passages": [
    {
      "id": "string",
      "title": "string",
      "wordcount": int,
      "passage_text": "string",
      "skills_tested": ["string"],
      "questions": [
        {
          "id": "string",
          "stem": "string",
          "blooms_level": "recall|comprehension|application|analysis|evaluation|synthesis",
          "question_type": "short_answer|long_answer|mcq|reference_to_context",
          "marks": int
        }
      ]
    }
  ]
}
"""


class ComprehensionPassageAgent(BaseAgent):
    agent_id = "06_comprehension_passage_generator"
    json_mode = True
    max_tokens = 8000
    temperature = 0.8  # creative

    def prepare_inputs(self, *, spec_path: Path, voice_doc_path: Path,
                       grade: int, count: int = 2) -> dict:
        return {
            "spec": load_json(spec_path),
            "voice_doc": voice_doc_path.read_text(encoding="utf-8"),
            "grade": grade,
            "count": count,
        }

    def build_prompt(self, inputs: dict) -> str:
        return f"""\
{PROMPT_PROLOGUE}

OUTPUT SCHEMA:
```json
{OUTPUT_SCHEMA}
```

SPEC (extract skills + themes; do NOT reuse NCERT-chapter-specific names/settings):
```json
{json.dumps(inputs["spec"], ensure_ascii=False, indent=2)}
```

REASONIFY HOUSE VOICE:

{inputs["voice_doc"]}

GRADE: {inputs["grade"]}
COUNT: {inputs["count"]} passages

Generate {inputs["count"]} fresh comprehension passages with questions.
"""

    def validate_output(self, output: dict) -> list[str]:
        failures = []
        if output.get("schema") != "comprehension-passages-1.0":
            failures.append("Schema mismatch")
        for i, p in enumerate(output.get("passages", [])):
            for key in ["id", "title", "passage_text", "questions"]:
                if key not in p:
                    failures.append(f"Passage {i} missing {key}")
        return failures


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--spec", required=True)
    p.add_argument("--voice-doc", required=True)
    p.add_argument("--grade", type=int, required=True)
    p.add_argument("--count", type=int, default=2)
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    p.add_argument("--output", required=True)
    args = p.parse_args()

    agent = ComprehensionPassageAgent(language=args.language)
    output, log = agent.run(
        spec_path=Path(args.spec),
        voice_doc_path=Path(args.voice_doc),
        grade=args.grade,
        count=args.count,
    )

    Path(args.output).write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}; passages: {len(output.get('passages', []))}")
