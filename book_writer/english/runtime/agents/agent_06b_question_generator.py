"""
Agent 6b — Question Instance Generator.

Produces calibrated-difficulty question instances with:
  - Bloom-level alignment
  - Difficulty bands (easy / medium / hard / board)
  - Mark-weighted variants
  - Multiple solution paths per question
  - Distractor diagnostics (each MCQ wrong-answer → misconception_id)

This is what gives Reasonify a moat over R.D. Sharma / Lakhmir Singh — they
ship calibrated questions but no per-distractor diagnostics, no multiple
solution paths, no automatic Bloom coverage.

Outputs question_instances.json which Agent 5 (or a downstream merger)
splices into the chunk's exam_preparation.reasonify_original_questions field.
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
You are Agent 6b (Question Instance Generator). Produce calibrated
question instances for this chunk's exam_preparation section.

REQUIREMENTS:

1. Bloom-level coverage. Every question must be tagged with one of:
   recall | comprehension | application | analysis | evaluation | synthesis.
   The set of questions must cover at least 4 different Bloom levels.

2. Difficulty bands. Tag each question:
   easy | medium | hard | board (board = exam-paper-level).
   Distribution per chunk: ~40% easy, 40% medium, 15% hard, 5% board.

3. Multiple solution paths. For every non-MCQ question, provide ≥1
   answer_path. For complex questions provide 2-3 (e.g., thematic +
   craft + comparative for literature; algebraic + geometric +
   intuitive for math). Each path must be self-contained.

4. Distractor diagnostics. Every MCQ option (A/B/C/D) that is incorrect
   must have a `misconception_id` referencing
   `_shared/misconceptions/index.json`. Pick from the catalogue listed in
   the inputs — do not invent new IDs. If no existing ID fits, propose a
   new one with prefix `proposed_` for human review.

5. Cultural grounding. Use the Cultural Context Library scenarios
   provided in inputs. Track which scenario_ids you used in the
   `cultural_context_used` array.

6. Mark allocation. Match CBSE marking conventions:
   - 1-mark MCQ
   - 2-mark short-answer (≤30 words expected)
   - 3-mark short-answer (40-60 words)
   - 5-mark long-answer (80-120 words)

7. Each question MUST be solvable from the chunk's content alone.
   No outside knowledge required.

JSON only.
"""

OUTPUT_SCHEMA = """\
{
  "schema": "question-instances-1.0",
  "chunk_id": "string",
  "blooms_coverage": {
    "recall": int, "comprehension": int, "application": int,
    "analysis": int, "evaluation": int, "synthesis": int
  },
  "difficulty_distribution": {
    "easy": int, "medium": int, "hard": int, "board": int
  },
  "questions": [
    {
      "id": "q_<uuid>",
      "stem": "string",
      "blooms_level": "recall|comprehension|application|analysis|evaluation|synthesis",
      "difficulty_band": "easy|medium|hard|board",
      "marks": int,
      "question_type": "mcq|short_answer|long_answer|reference_to_context",
      "cultural_context_used": ["scenario_id"],
      "answer_paths": [
        {
          "approach_name": "string",
          "ideal_for": "string",
          "steps": ["string"],
          "common_mistake": "string"
        }
      ],
      "distractor_diagnostics": {
        "options": [
          {
            "option_label": "A|B|C|D",
            "text": "string",
            "is_correct": bool,
            "misconception_id": "string (required if !is_correct; pick from catalogue or use proposed_<slug>)",
            "remediation_hint": "string (≤30 words)"
          }
        ]
      }
    }
  ]
}
"""


class QuestionInstanceGeneratorAgent(BaseAgent):
    agent_id = "06b_question_instance_generator"
    json_mode = True
    max_tokens = 12000
    temperature = 0.6

    def prepare_inputs(self, *, chunk_path: Path, voice_doc_path: Path,
                       grade: int, count: int = 12,
                       cultural_context: str = "",
                       misconceptions_path: Path | None = None) -> dict:
        chunk = load_json(chunk_path)
        misconceptions = (
            load_json(misconceptions_path) if misconceptions_path and misconceptions_path.exists()
            else {}
        )
        return {
            "chunk": chunk,
            "voice_doc": voice_doc_path.read_text(encoding="utf-8"),
            "grade": grade,
            "count": count,
            "cultural_context_block": cultural_context,
            "misconceptions_catalogue": misconceptions,
        }

    def build_prompt(self, inputs: dict) -> str:
        misc_summary = []
        for cat, items in inputs.get("misconceptions_catalogue", {}).get("categories", {}).items():
            for it in items:
                misc_summary.append(f"  - `{it['id']}` ({cat}): {it['label']}")
        misc_list = "\n".join(misc_summary[:60]) if misc_summary else "  (catalogue not loaded)"

        return f"""\
{PROMPT_PROLOGUE}

OUTPUT SCHEMA:
```json
{OUTPUT_SCHEMA}
```

GRADE: {inputs["grade"]}
COUNT: {inputs["count"]} questions

CHUNK CONTENT (questions must be answerable from this alone):
```json
{json.dumps(inputs["chunk"], ensure_ascii=False, indent=2)}
```

REASONIFY HOUSE VOICE (apply to question stems and answer paths):

{inputs["voice_doc"]}

MISCONCEPTION CATALOGUE (reference these `misconception_id`s):

{misc_list}

CULTURAL CONTEXT scenarios you may draw from:

{inputs.get("cultural_context_block", "(no scenarios provided for this run)")}

Now generate {inputs["count"]} question instances.
"""

    def validate_output(self, output: dict) -> list[str]:
        failures = []
        if output.get("schema") != "question-instances-1.0":
            failures.append("Schema mismatch")

        questions = output.get("questions", [])
        if not questions:
            failures.append("No questions produced")
            return failures

        # Check Bloom coverage
        blooms_used = set(q.get("blooms_level") for q in questions)
        if len(blooms_used) < 4:
            failures.append(f"Bloom coverage only {len(blooms_used)} levels (<4); used: {blooms_used}")

        # Check answer_paths present
        for i, q in enumerate(questions):
            if q.get("question_type") != "mcq":
                if not q.get("answer_paths"):
                    failures.append(f"Question {i} ({q.get('id')}): missing answer_paths")

        # Check distractor diagnostics on MCQs
        for i, q in enumerate(questions):
            if q.get("question_type") == "mcq":
                options = (q.get("distractor_diagnostics") or {}).get("options", [])
                if not options:
                    failures.append(f"MCQ {i} missing distractor_diagnostics.options")
                    continue
                for opt in options:
                    if not opt.get("is_correct") and not opt.get("misconception_id"):
                        failures.append(
                            f"MCQ {i} option {opt.get('option_label')}: missing misconception_id (incorrect option must have one)"
                        )

        return failures


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--chunk", required=True)
    p.add_argument("--voice-doc", required=True)
    p.add_argument("--grade", type=int, required=True)
    p.add_argument("--count", type=int, default=12)
    p.add_argument("--cultural-context", default="")
    p.add_argument("--misconceptions", default=str(ROOT / "_shared/misconceptions/index.json"))
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    p.add_argument("--output", required=True)
    args = p.parse_args()

    cc_block = ""
    if args.cultural_context:
        cc_path = Path(args.cultural_context)
        if cc_path.exists():
            cc_block = cc_path.read_text(encoding="utf-8")

    agent = QuestionInstanceGeneratorAgent(language=args.language)
    output, log = agent.run(
        chunk_path=Path(args.chunk),
        voice_doc_path=Path(args.voice_doc),
        grade=args.grade, count=args.count,
        cultural_context=cc_block,
        misconceptions_path=Path(args.misconceptions),
    )
    Path(args.output).write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}; questions: {len(output.get('questions', []))}")
