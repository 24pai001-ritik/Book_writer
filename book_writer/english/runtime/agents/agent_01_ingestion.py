"""
Agent 1 — Literary Ingestion (English + Hindi).

Reads NCERT PDF + image folder, emits structured chapter_meta.json and
question_bank.json.

This agent is part of the "contaminated team" — it reads NCERT directly.
Its OUTPUT must be carefully shaped:
  - chapter_meta: facts only (title, author, page count, figure refs, themes,
    period, character list as functional tags). NO NCERT prose passages.
  - question_bank: NCERT comprehension questions (verbatim — questions are
    facts that exist independent of literary expression).

The Chinese wall is enforced AFTER this agent. Agent 2 (Spec Extractor) also
reads NCERT but emits only structured spec — never NCERT prose.

Agent 5 (Author) NEVER receives Agent 1's full PDF text — only the
chapter_meta and question_bank artefacts.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from english.runtime.agents.base import BaseAgent, AgentInvocationLog
from english.tools._common.pdf_extractor import extract_pdf, ExtractedDocument


# ---- Agent 1 Prompt -------------------------------------------------------

PROMPT_PROLOGUE = """\
You are Agent 1 (Literary Ingestion) in the Reasonify clean-room pipeline.

Your job: read the extracted NCERT PDF text below and emit structured
metadata + a question bank. You are part of the "contaminated team" — you
may read the NCERT prose. But your OUTPUT must be shaped carefully:

CHAPTER_META requirements:
- Facts only: title, author, page count, figure references (image positions),
  themes (as taxonomy tags, not prose), period/movement, character names
  with FUNCTIONAL tags (e.g., "antagonist", "narrator-foil", "mentor-figure"),
  setting (as taxonomy tags).
- NO NCERT prose passages, NO summaries longer than 25 words, NO scene
  descriptions, NO dialogue.
- Approx wordcount of NCERT chapter (used for downstream 1.20× budget).

QUESTION_BANK requirements:
- All NCERT questions from "Working with the text" / "Working with the poem"
  / "Comprehension Check" / "पाठ से" / "भाषा की बात" sections.
- Reproduce verbatim (questions are facts; questions ≠ literary expression).
- Tag each by Bloom level (recall, comprehension, application, analysis,
  evaluation, synthesis) and approximate marks (where given).

Format your response as JSON only — no preamble, no markdown.
"""

OUTPUT_SCHEMA = """\
{
  "schema": "lit-ingest-1.0",
  "chapter_meta": {
    "title": "string",
    "author": "string",
    "author_death_year": null | int,
    "publication_year": null | int,
    "ncert_class": int,
    "ncert_textbook": "string",
    "ncert_chapter_id": "string",
    "ncert_edition": "string",
    "approx_wordcount": int,
    "page_count": int,
    "figures": [{"page": int, "rough_position": "top|middle|bottom", "caption_present": bool}],
    "genre": "prose|poetry|drama|essay",
    "themes": [string],
    "period_movement": "string",
    "characters": [{"name": "string", "function": "antagonist|narrator-foil|mentor|protagonist|chorus|other"}],
    "setting": {"type": "string", "narrative_role": "string"},
    "language": "english|hindi"
  },
  "question_bank": {
    "schema": "lit-qbank-1.0",
    "questions": [
      {
        "id": "string",
        "stem": "string",
        "section_label": "string (NCERT section name)",
        "blooms_level": "recall|comprehension|application|analysis|evaluation|synthesis",
        "marks": null | int,
        "question_type": "short_answer|long_answer|mcq|reference_to_context|other"
      }
    ]
  }
}
"""


# ---- Agent 1 implementation -----------------------------------------------

class IngestionAgent(BaseAgent):
    agent_id = "01_literary_ingestion"
    json_mode = True
    max_tokens = 8000
    temperature = 0.3  # extraction wants determinism

    def prepare_inputs(self, *, ncert_pdf: Path, image_folder: Path,
                       grade: int, textbook: str, chapter_id: str,
                       ncert_edition: str = "unspecified") -> dict:
        # Extract PDF text first
        if not ncert_pdf.exists():
            raise FileNotFoundError(f"NCERT PDF not found: {ncert_pdf}")

        language_hint = "hin" if self.language == "hindi" else "eng"
        doc = extract_pdf(ncert_pdf, language_hint=language_hint)

        # List image files (Agent 4 maps these later; Agent 1 just enumerates)
        image_files = []
        if image_folder.exists():
            for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
                image_files.extend(p.name for p in image_folder.glob(ext))

        return {
            "ncert_pdf_path": str(ncert_pdf),
            "extracted_text": doc.full_text,
            "page_count": doc.page_count,
            "extraction_method": doc.extraction_method,
            "language_detected": doc.language_detected,
            "approx_wordcount": doc.approx_wordcount,
            "figures_in_pdf": doc.figures,
            "image_files": image_files,
            "grade": grade,
            "textbook": textbook,
            "chapter_id": chapter_id,
            "ncert_edition": ncert_edition,
        }

    def build_prompt(self, inputs: dict) -> str:
        return f"""\
{PROMPT_PROLOGUE}

OUTPUT SCHEMA (respond with valid JSON matching this shape):

```json
{OUTPUT_SCHEMA}
```

INPUTS:

Grade: {inputs["grade"]}
Textbook: {inputs["textbook"]}
Chapter ID: {inputs["chapter_id"]}
NCERT Edition: {inputs["ncert_edition"]}
Page Count: {inputs["page_count"]}
Approx Wordcount: {inputs["approx_wordcount"]}
Language Detected: {inputs["language_detected"]}
Image Files Available: {len(inputs["image_files"])}

EXTRACTED NCERT CHAPTER TEXT:

---
{inputs["extracted_text"]}
---

Now produce the JSON output.
"""

    def validate_output(self, output: dict) -> list[str]:
        failures = []
        if output.get("schema") != "lit-ingest-1.0":
            failures.append(f"Schema must be lit-ingest-1.0, got {output.get('schema')!r}")
        if "chapter_meta" not in output:
            failures.append("Missing chapter_meta")
        if "question_bank" not in output:
            failures.append("Missing question_bank")
        meta = output.get("chapter_meta", {})
        for key in ["title", "author", "approx_wordcount", "genre", "language"]:
            if key not in meta:
                failures.append(f"chapter_meta missing required key: {key}")
        return failures


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--pdf", required=True)
    p.add_argument("--image-folder", required=True)
    p.add_argument("--grade", type=int, required=True)
    p.add_argument("--textbook", required=True)
    p.add_argument("--chapter-id", required=True)
    p.add_argument("--ncert-edition", default="unspecified")
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    p.add_argument("--out-meta", required=True)
    p.add_argument("--out-qbank", required=True)
    args = p.parse_args()

    agent = IngestionAgent(language=args.language)
    output, log = agent.run(
        ncert_pdf=Path(args.pdf),
        image_folder=Path(args.image_folder),
        grade=args.grade,
        textbook=args.textbook,
        chapter_id=args.chapter_id,
        ncert_edition=args.ncert_edition,
    )

    Path(args.out_meta).write_text(
        json.dumps(output["chapter_meta"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    Path(args.out_qbank).write_text(
        json.dumps(output["question_bank"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {args.out_meta} and {args.out_qbank}")
    print(f"Tokens: in={log.input_tokens}, out={log.output_tokens}, elapsed={log.elapsed_seconds:.1f}s")
