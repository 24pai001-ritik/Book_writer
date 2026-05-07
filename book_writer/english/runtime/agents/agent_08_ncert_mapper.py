"""
Agent 8 — NCERT↔Reasonify Mapper.

Produces a structured mapping table that a teacher can use to navigate
between NCERT and Reasonify content.

Mapping is a chapter-level deliverable that says: "NCERT Cl 7 Poorvi
section X.Y maps to Reasonify section a.b at confidence Z; relation is
1:1 / 1:N / N:1 / N:N."

Used by:
- Teacher portal (so teachers can see "for NCERT page 47, read Reasonify
  pages 31-34")
- Reasonify-Books indices (cross-reference at end of each Reasonify book)
- Singularity AI tutor (so it can switch context between NCERT-style
  and Reasonify-style explanations)

This is a JSON-only LLM call. No NCERT prose retrieved by Agent 8 — it
reads only chapter_meta + the Reasonify chunk.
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
You are Agent 8 (NCERT↔Reasonify Mapper). Produce a mapping table that
helps teachers navigate between NCERT and Reasonify content for the same
chapter.

Read NCERT chapter metadata (sections, page count, figures) and the Reasonify
chunk's section structure. Produce a mapping where each entry says:

- Which NCERT section (or NCERT_Q for question reference) maps to which
  Reasonify section
- Relation type: 1:1, 1:N (one NCERT section → multiple Reasonify), N:1, or N:N
- Confidence: 0.0 to 1.0
- Teacher note: 1-2 sentences explaining what the teacher should know

JSON only.
"""

OUTPUT_SCHEMA = """\
{
  "schema": "ncert-mapping-1.0",
  "chapter_ref": {
    "ncert_class": int,
    "ncert_textbook": "string",
    "ncert_chapter_id": "string",
    "reasonify_chunk_id": "string"
  },
  "mapping": [
    {
      "ncert": {"section_label": "string", "page": int | null, "section_type": "narrative|question|glossary|exercise|figure"},
      "reasonify": {"section": "contextual_framing|thematic_interpretation|craft_analysis|character_interpretation|setting_and_atmosphere|comparative_analysis|vocabulary_glosses|exam_preparation|banner"},
      "relation": "1:1|1:N|N:1|N:N",
      "confidence": float,
      "teacher_note": "string (1-2 sentences)"
    }
  ]
}
"""


class NCERTBookMapperAgent(BaseAgent):
    agent_id = "08_ncert_book_mapper"
    json_mode = True
    max_tokens = 4000
    temperature = 0.3

    def prepare_inputs(self, *, chapter_meta_path: Path, chapter_draft_path: Path) -> dict:
        meta = load_json(chapter_meta_path)
        chunk = load_json(chapter_draft_path)
        chunk_summary = {
            "chapter_metadata": chunk.get("chapter_metadata", {}),
            "section_summaries": {
                "contextual_framing_words": len(str(chunk.get("contextual_framing", "")).split()),
                "thematic_interpretation_words": len(str(chunk.get("thematic_interpretation", "")).split()),
                "craft_analysis_words": len(str(chunk.get("craft_analysis", "")).split()),
                "character_interpretation_words": len(str(chunk.get("character_interpretation", "")).split()),
                "setting_and_atmosphere_words": len(str(chunk.get("setting_and_atmosphere", "")).split()),
                "comparative_analysis_words": len(str(chunk.get("comparative_analysis", "")).split()),
                "vocabulary_glosses_count": len(chunk.get("vocabulary_glosses", []) or []),
                "exam_prep_questions_count": len(
                    (chunk.get("exam_preparation", {}) or {}).get("ncert_questions_addressed", []) or []
                ),
            },
        }
        return {"chapter_meta": meta, "chunk_summary": chunk_summary}

    def build_prompt(self, inputs: dict) -> str:
        return f"""\
{PROMPT_PROLOGUE}

OUTPUT SCHEMA:
```json
{OUTPUT_SCHEMA}
```

NCERT CHAPTER METADATA:
```json
{json.dumps(inputs["chapter_meta"], ensure_ascii=False, indent=2)}
```

REASONIFY CHUNK STRUCTURE:
```json
{json.dumps(inputs["chunk_summary"], ensure_ascii=False, indent=2)}
```

Produce the mapping JSON.
"""

    def validate_output(self, output: dict) -> list[str]:
        failures = []
        if output.get("schema") != "ncert-mapping-1.0":
            failures.append("Schema mismatch")
        for i, m in enumerate(output.get("mapping", [])):
            if "ncert" not in m or "reasonify" not in m or "relation" not in m:
                failures.append(f"Mapping {i} missing required fields")
        return failures


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--meta", required=True)
    p.add_argument("--chunk", required=True)
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    p.add_argument("--output", required=True)
    args = p.parse_args()

    agent = NCERTBookMapperAgent(language=args.language)
    output, log = agent.run(
        chapter_meta_path=Path(args.meta),
        chapter_draft_path=Path(args.chunk),
    )
    Path(args.output).write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Wrote {args.output}; mappings: {len(output.get('mapping', []))}")
