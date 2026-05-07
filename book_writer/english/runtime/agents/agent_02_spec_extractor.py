"""
Agent 2 — Literary Spec Extractor.

Reads NCERT chapter (still in contaminated team) and emits structured
literary_spec.json. The spec is the ONLY artefact that crosses the Chinese
wall to Agent 5 (Author).

Critical rule: spec must contain NO NCERT prose. Spec is structured facts:
- Themes (taxonomy + 1-line interpretations in Agent 2's own words)
- Craft elements (POV, structure, tone, devices) as labels + analytic notes
- Character functions (NOT character arcs — function is structural role)
- Comparators (other PD authors with similar themes/craft, for Agent 5
  to use in comparative_analysis)
- Period/movement context (Agent 2's words)
- Bhaavarth eligibility flag (Hindi only)
- Moral rights critical flag (Hindi PD authors with §57 sensitivity)

Spec self-check block: every spec must include `_self_check` confirming:
- contains_ncert_prose: false
- contains_chapter_summary: false
- contains_quoted_dialogue: false
- contains_plot_sequence: false

Agent 5 (and Agent 7's auditor) will reject the spec if any of these is true.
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
You are Agent 2 (Literary Spec Extractor) in the Reasonify clean-room pipeline.

You sit in the "contaminated team" — you may read NCERT prose. But your
OUTPUT crosses the Chinese wall to Agent 5 (Author), who NEVER sees NCERT.
Therefore your spec must contain NO NCERT prose.

CRITICAL RULES:
1. NO sentences from NCERT. Not even paraphrased. Themes and craft are
   labels + your own analytic notes.
2. NO plot summaries longer than 25 words.
3. NO scene reconstructions.
4. NO direct character-arc tracking. Use FUNCTION instead:
   - WRONG: "Sita begins fearful, gains courage, ends transformed"
   - RIGHT: {"name": "Sita", "function": "protagonist-undergoing-moral-test",
            "thematic_role": "embodies the chapter's central question of obedience-vs-conscience"}
5. Themes are taxonomy tags + ≤25-word analytic gloss.
6. NO direct quotation of NCERT prose.

You MAY include:
- Themes as labels with concise interpretive notes (your words)
- Period/movement classification (taxonomy)
- Genre + form classification
- POV / narrative voice / structure as labels
- Devices used (with NO quoted examples — just "uses sound symbolism" / "uses
  free indirect discourse" — labels, not examples)
- Character list as functional tags
- Setting as type + narrative role
- Comparators: 2-3 other (PD only) authors with similar themes/craft.
  Format: "Author / Work — connection in 15 words"
- For Hindi: bhaavarth_eligibility flag, moral_rights_critical flag

Format response as JSON only.
"""

OUTPUT_SCHEMA = """\
{
  "schema": "lit-spec-1.0",
  "chapter_ref": {
    "title": "string",
    "author": "string",
    "ncert_class": int,
    "ncert_textbook": "string",
    "ncert_edition": "string"
  },
  "genre": "prose|poetry|drama|essay",
  "period_movement": "string",
  "themes": [
    {"tag": "string", "interpretation": "string (≤25 words, your own)"}
  ],
  "craft_elements": {
    "narrative_voice": "string (label)",
    "pov": "first|second|third-limited|third-omniscient|other",
    "structure": "string (label, e.g. 'in medias res', 'Freytag pyramid', 'circular')",
    "tone": "string (label)",
    "devices": ["string (labels only, no quoted examples)"],
    "register": "string (formal|informal|archaic|mixed)"
  },
  "characters": [
    {"name": "string", "function": "string", "thematic_role": "string (≤25 words)"}
  ],
  "setting": {
    "type": "string (taxonomy: village school|urban courtroom|forest|farm|...)",
    "narrative_role": "string (≤15 words)"
  },
  "comparators": [
    {"author": "string", "work": "string", "connection": "string (≤15 words)", "is_pd": true}
  ],
  "moral_rights_critical": false,
  "bhaavarth_eligibility": "PERMIT_FULL|FORBID_USE_THEMATIC|FORBID_FLAG_FOR_REVIEW|NOT_APPLICABLE",
  "_self_check": {
    "contains_ncert_prose": false,
    "contains_chapter_summary": false,
    "contains_quoted_dialogue": false,
    "contains_plot_sequence": false
  }
}
"""


class SpecExtractorAgent(BaseAgent):
    agent_id = "02_literary_spec_extractor"
    json_mode = True
    max_tokens = 8000
    temperature = 0.4

    def prepare_inputs(self, *, chapter_meta_path: Path,
                       ncert_chapter_text: str | None = None,
                       mode: str = "PD") -> dict:
        meta = load_json(chapter_meta_path)
        return {
            "chapter_meta": meta,
            "ncert_chapter_text": ncert_chapter_text or "(text not provided in this run; see chapter_meta)",
            "mode": mode,
            "language": self.language,
        }

    def build_prompt(self, inputs: dict) -> str:
        return f"""\
{PROMPT_PROLOGUE}

OUTPUT SCHEMA:
```json
{OUTPUT_SCHEMA}
```

INPUTS:

Mode: {inputs["mode"]}
Language: {inputs["language"]}

Chapter metadata:
```json
{json.dumps(inputs["chapter_meta"], ensure_ascii=False, indent=2)}
```

NCERT chapter text (you may read; do NOT include in output):
---
{inputs["ncert_chapter_text"]}
---

Now produce the JSON spec. Remember: NO NCERT prose in your output.
The `_self_check` block must report all four flags as false.
"""

    def validate_output(self, output: dict) -> list[str]:
        failures = []
        if output.get("schema") != "lit-spec-1.0":
            failures.append(f"Schema must be lit-spec-1.0, got {output.get('schema')!r}")

        sc = output.get("_self_check", {})
        for flag in ["contains_ncert_prose", "contains_chapter_summary",
                     "contains_quoted_dialogue", "contains_plot_sequence"]:
            if sc.get(flag) is not False:
                failures.append(f"_self_check.{flag} must be explicitly false")

        # Length check on themes interpretations (≤25 words rule)
        for i, theme in enumerate(output.get("themes", [])):
            interp = theme.get("interpretation", "")
            wc = len(interp.split())
            if wc > 25:
                failures.append(f"Theme {i} interpretation is {wc} words (>25)")

        return failures


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--meta", required=True)
    p.add_argument("--ncert-text-file", help="Path to extracted NCERT text (from Agent 1)")
    p.add_argument("--mode", required=True, choices=["PD", "IN_COPYRIGHT", "HUMAN_REVIEW"])
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    p.add_argument("--output", required=True)
    args = p.parse_args()

    ncert_text = ""
    if args.ncert_text_file:
        ncert_text = Path(args.ncert_text_file).read_text(encoding="utf-8")

    agent = SpecExtractorAgent(language=args.language)
    output, log = agent.run(
        chapter_meta_path=Path(args.meta),
        ncert_chapter_text=ncert_text,
        mode=args.mode,
    )

    Path(args.output).write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {args.output}")
    print(f"Tokens: in={log.input_tokens}, out={log.output_tokens}, {log.elapsed_seconds:.1f}s")
