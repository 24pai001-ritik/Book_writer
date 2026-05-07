"""
Agent 5 — Clean-Room Literary Author.

THE chunk producer. The Chinese wall ENDS here.

Inputs Agent 5 receives:
  - literary_spec.json (from Agent 2 — JSON, no NCERT prose)
  - english_voice_v1.md or hindi_voice_v1.md (the house voice)
  - question_bank.json (NCERT comprehension questions — facts, allowed)
  - fingerprints JSON (patterns to AVOID)
  - pd_source.txt (ONLY in PD mode — full PD source allowed)

What Agent 5 NEVER receives:
  - The NCERT chapter PDF
  - Any paraphrase of the NCERT chapter
  - Any prior Reasonify draft for this chapter
  - Other publishers' summaries
  - In IN_COPYRIGHT mode: the source text itself

Output: chapter_draft.json — the Prose Chapter Chunk.

This is the agent the legal architecture is built around. The wall
verifier (`tools/chinese_wall/verifier.py`) is run BEFORE this agent
to confirm context contains nothing forbidden.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from english.runtime.agents.base import BaseAgent
from english.tools._common.utils import load_json


PROMPT_PROLOGUE_PD = """\
You are Agent 5 (Clean-Room Literary Author) producing a Reasonify Prose
Chapter Chunk.

Mode: PD. The author of the source work is in the public domain. You MAY
quote ≤25 words per quote with attribution, ONE quote per source MAX.

You have access to:
- The literary spec (themes, craft elements, character functions, comparators)
- The Reasonify house voice document
- The PD source text (full text, attributed)
- NCERT-prescribed questions (to address in exam_preparation)
- The fingerprints catalogue (patterns to AVOID)

You do NOT have access to:
- The NCERT chapter PDF (only the spec — see Chinese wall)
- Other publishers' summaries
- Any prior Reasonify draft

Produce the chapter_draft.json. The chunk has 9 sections (see schema).
Apply the Reasonify house voice rigorously.
"""

PROMPT_PROLOGUE_INCOPYRIGHT = """\
You are Agent 5 (Clean-Room Literary Author) producing a Reasonify Prose
Chapter Chunk.

Mode: IN_COPYRIGHT. The source work is under copyright. You MAY NOT:
- Reproduce ANY source text, even short phrases
- Summarise the chapter's plot
- Track character arcs ("she begins fearful, gains courage, ends triumphant")
- Reproduce dialogue, even paraphrased
- Reproduce specific scenes
- Include character names that appear ONLY in the source (themes/character
  FUNCTION are OK; specific named-character details are not)

You MUST:
- Open with the IN_COPYRIGHT banner verbatim:
  "Read the original chapter in your NCERT textbook for the full text. This
   page provides interpretation, analysis, and exam preparation."
- Stay within the 9-section structure
- Use thematic analysis, craft analysis, character FUNCTION analysis,
  comparative analysis (with PD comparators), vocabulary glosses, exam prep
- Apply the Reasonify house voice rigorously

You have access to: spec, voice doc, question bank, fingerprints catalogue.
You do NOT have access to: source text, NCERT PDF, prior drafts.
"""

SECTION_SCHEMA = """\
{
  "schema": "prose-chunk-1.0",
  "chapter_metadata": {
    "title": "string",
    "author": "string",
    "ncert_class": int,
    "ncert_textbook": "string",
    "ncert_edition": "string",
    "mode": "PD|IN_COPYRIGHT",
    "language": "english|hindi"
  },
  "banner": "string (verbatim banner text in IN_COPYRIGHT mode; empty in PD mode)",
  "contextual_framing": "string (≤300 words: author bio + period + work in oeuvre + chapter context)",
  "thematic_interpretation": "string (≤500 words, 3-5 themes as analytical commentary, NOT plot retelling)",
  "craft_analysis": "string or {main: string, sub_sections: {...}} (≤350 words; structure, POV, tone, devices, symbolism — no quoted examples in IN_COPYRIGHT)",
  "character_interpretation": "string (≤250 words; FUNCTION analysis, NOT arc tracking)",
  "setting_and_atmosphere": "string (≤170 words; setting type and narrative role)",
  "comparative_analysis": "string (≤120 words; pair with 1-2 PD comparators from spec)",
  "vocabulary_glosses": [
    {"word": "string", "gloss": "string (in your own words)"}
  ],
  "exam_preparation": {
    "ncert_questions_addressed": [
      {"question_id": "string", "approach": "string (≤80 words; how to approach this question, NOT model answer if IN_COPYRIGHT)"}
    ],
    "reasonify_original_questions": [
      {"stem": "string", "blooms_level": "string", "marks": int}
    ]
  },
  "_self_check": {
    "voice_match": true,
    "wordcount_within_budget": true,
    "no_ncert_prose_reproduced": true,
    "banner_present_if_required": true,
    "rules_applied": ["string"]
  }
}
"""


class CleanRoomAuthorAgent(BaseAgent):
    agent_id = "05_clean_room_literary_author"
    json_mode = True
    max_tokens = 16000  # Long output
    temperature = 0.7  # creative voice

    def prepare_inputs(self, *, spec_path: Path, voice_doc_path: Path,
                       question_bank_path: Path, fingerprints_path: Path,
                       mode: str, pd_source_path: Path | None = None,
                       playbook_path: Path | None = None,
                       cultural_context_block: str = "",
                       grade: int | None = None,
                       remediation_hints: list[str] | None = None) -> dict:
        spec = load_json(spec_path)
        # If cultural_context_block not provided, sample from library
        if not cultural_context_block:
            try:
                import sys as _sys
                _sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
                from _shared.cultural_context_library.sampler import sample_for_chunk, format_for_prompt
                # Infer subject from spec or chunk metadata
                subject = "english_reading" if self.language == "english" else "hindi_sahitya"
                concepts = []
                for theme in spec.get("themes", []):
                    if isinstance(theme, dict):
                        concepts.append(theme.get("tag", ""))
                # Use grade from kwargs if provided, else default to 7
                resolved_grade = grade or spec.get("chapter_ref", {}).get("ncert_class", 7)
                samples = sample_for_chunk(
                    subject=subject, grade=resolved_grade, concepts=concepts, n=3,
                )
                cultural_context_block = format_for_prompt(samples)
            except Exception as e:
                cultural_context_block = f"(cultural context library not loaded: {e})"

        return {
            "spec": spec,
            "voice_doc": voice_doc_path.read_text(encoding="utf-8"),
            "question_bank": load_json(question_bank_path),
            "fingerprints": load_json(fingerprints_path),
            "mode": mode,
            "pd_source": pd_source_path.read_text(encoding="utf-8") if pd_source_path and pd_source_path.exists() else None,
            "playbook": playbook_path.read_text(encoding="utf-8") if playbook_path and playbook_path.exists() else None,
            "ncert_wordcount": load_json(question_bank_path).get("ncert_wordcount", 1000) if question_bank_path.exists() else 1000,
            "cultural_context_block": cultural_context_block,
            "remediation_hints": remediation_hints or [],
        }

    def build_prompt(self, inputs: dict) -> str:
        prologue = PROMPT_PROLOGUE_PD if inputs["mode"] == "PD" else PROMPT_PROLOGUE_INCOPYRIGHT
        budget = int(inputs.get("ncert_wordcount", 1000) * 1.20)

        sections = [prologue]
        sections.append(f"\n## Output schema\n```json\n{SECTION_SCHEMA}\n```")
        sections.append(f"\n## Word budget\n\nTotal chunk wordcount: ≤ {budget} words (1.20× NCERT chapter).")

        sections.append(f"\n## Reasonify House Voice\n\n{inputs['voice_doc']}")

        if inputs.get("cultural_context_block"):
            sections.append(f"\n{inputs['cultural_context_block']}")

        if inputs.get("playbook"):
            sections.append(f"\n## Pedagogy rules to apply\n\n{inputs['playbook']}")

        sections.append(f"\n## Spec\n```json\n{json.dumps(inputs['spec'], ensure_ascii=False, indent=2)}\n```")
        sections.append(f"\n## NCERT question bank to address\n```json\n{json.dumps(inputs['question_bank'], ensure_ascii=False, indent=2)}\n```")
        sections.append(f"\n## Fingerprints to AVOID\n```json\n{json.dumps(inputs['fingerprints'], ensure_ascii=False, indent=2)}\n```")

        if inputs.get("pd_source"):
            sections.append(f"\n## PD source text (mode=PD; you may quote ≤25 words once with attribution)\n\n---\n{inputs['pd_source']}\n---")

        # V4: feed audit failures from previous attempts back as steering
        hints = inputs.get("remediation_hints") or []
        if hints:
            hint_block = "\n".join(f"- {h}" for h in hints)
            sections.append(
                "\n## CRITICAL — Previous attempt(s) failed audit. Address these specifically:\n"
                f"{hint_block}\n\n"
                "Do not produce content that would trigger the same audit findings again. "
                "Vary phrasing structure, regenerate examples that may have echoed source "
                "material, and recheck for any 8-gram (English) or 5-gram (Hindi) sequences "
                "matching NCERT prose."
            )

        sections.append(
            "\n## Now produce the chunk\n\n"
            "Respond with valid JSON matching the schema above. Apply the voice "
            "rigorously. Stay within budget. In IN_COPYRIGHT mode, the banner is "
            "MANDATORY and the rules are absolute."
        )
        return "\n".join(sections)

    def validate_output(self, output: dict) -> list[str]:
        failures = []
        if output.get("schema") != "prose-chunk-1.0":
            failures.append(f"Schema mismatch: {output.get('schema')!r}")

        meta = output.get("chapter_metadata", {})
        mode = meta.get("mode")
        if mode == "IN_COPYRIGHT":
            banner = output.get("banner", "")
            expected_en = "Read the original chapter in your NCERT textbook"
            expected_hi = "अपनी NCERT पाठ्यपुस्तक में मूल अध्याय पढ़ें"
            if expected_en not in banner and expected_hi not in banner:
                failures.append("IN_COPYRIGHT mode requires the banner verbatim")

        sc = output.get("_self_check", {})
        for flag in ["voice_match", "wordcount_within_budget",
                     "no_ncert_prose_reproduced", "banner_present_if_required"]:
            if flag not in sc:
                failures.append(f"_self_check missing {flag}")

        # Required sections
        for section in ["chapter_metadata", "contextual_framing", "thematic_interpretation",
                        "craft_analysis", "character_interpretation", "setting_and_atmosphere",
                        "comparative_analysis", "vocabulary_glosses", "exam_preparation"]:
            if section not in output:
                failures.append(f"Missing required section: {section}")

        return failures


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--spec", required=True)
    p.add_argument("--voice-doc", required=True)
    p.add_argument("--question-bank", required=True)
    p.add_argument("--fingerprints", required=True)
    p.add_argument("--mode", required=True, choices=["PD", "IN_COPYRIGHT"])
    p.add_argument("--pd-source", default=None)
    p.add_argument("--playbook", default=None)
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    p.add_argument("--output", required=True)
    args = p.parse_args()

    agent = CleanRoomAuthorAgent(language=args.language)
    output, log = agent.run(
        spec_path=Path(args.spec),
        voice_doc_path=Path(args.voice_doc),
        question_bank_path=Path(args.question_bank),
        fingerprints_path=Path(args.fingerprints),
        mode=args.mode,
        pd_source_path=Path(args.pd_source) if args.pd_source else None,
        playbook_path=Path(args.playbook) if args.playbook else None,
    )

    Path(args.output).write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Wrote {args.output}")
    print(f"Tokens: in={log.input_tokens}, out={log.output_tokens}, {log.elapsed_seconds:.1f}s")
