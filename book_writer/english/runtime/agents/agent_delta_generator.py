"""
Delta Chunk Generator.

For a given base Singularity Chunk, generates overlays for one or more
learner profiles:
  - struggling_learner — extra examples, simpler vocabulary, more probes
  - advanced_learner — deeper questions, comparative literature, cross-subject
  - ESL_learner — vocabulary simplifications, syntactic clarity
  - L2_speaker (Hindi/English second-language) — bilingual scaffolding

Output deltas are NEVER independent chunks. They reference the base via
`base_chunk_id` + `base_chunk_hash`. Singularity applies them at render time.

The delta_overlay system means we don't need to author 4× chunks for 4
learner profiles. We author 1 base chunk + N tiny deltas.
"""

from __future__ import annotations

import hashlib
import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from english.runtime.agents.base import BaseAgent
from english.tools._common.utils import load_json


PROMPT_PROLOGUE = """\
You are the Delta Chunk Generator. Read the base Singularity Chunk and
produce an overlay for the specified learner profile.

PROFILE BEHAVIOURS:

`struggling_learner`:
- Add 1-2 extra concrete examples per dense concept
- Add 2-3 misconception probes ("If you thought X, here is why...")
- Vocabulary simplifications: identify any word above grade level and
  give simpler synonym
- Augment_after on contextual_framing, thematic_interpretation,
  craft_analysis sections — never replace

`advanced_learner`:
- Add 2-3 advanced extension questions (analytical, evaluative, synthetical)
- Comparative-literature pointers (PD comparators with deeper craft notes)
- Cross-subject hooks (history connection, science connection)
- Augment_after on comparative_analysis and exam_preparation sections

`ESL_learner` (English as second language):
- Vocabulary simplifications dictionary (every word ≥ B1 level → A2 synonym)
- Syntactic-simplification rewrites of 1-2 sentences in main sections
- Pronunciation hints for tricky names (e.g., Tagore, Premchand)
- Replace mode for sentences that are syntactically complex

`L2_speaker` (Hindi as second language):
- Bilingual glossing: Hindi-Devanagari word + English transliteration + meaning
- Cultural-context expansions when references are India-specific
- Replace mode for idiomatic Hindi that won't translate

FORBIDDEN:
- Do NOT contradict the base chunk's facts
- Do NOT change the base's voice — match it exactly
- Do NOT add NCERT-derived content (clean-room rule still applies)
- Do NOT make the delta bigger than 30% of the base chunk's wordcount

JSON only.
"""

OUTPUT_SCHEMA = """\
{
  "schema": "delta-chunk-1.0",
  "id": "delta_<uuid>",
  "base_chunk_id": "string (must match input)",
  "base_chunk_hash": "string (sha256 of base chunk; provided in input)",
  "learner_profile": {
    "target_audience": "struggling_learner|advanced_learner|ESL_learner|L2_speaker|remediation_after_error|exam_revision",
    "trigger_conditions": [
      {"signal": "string", "threshold": "string"}
    ]
  },
  "overlay_sections": {
    "<section_name>": {
      "mode": "replace|augment_before|augment_after|interleave",
      "content": "string"
    }
  },
  "extra_examples": ["string"],
  "extra_misconception_probes": ["string"],
  "vocabulary_simplifications": [
    {"original": "string", "simplified": "string"}
  ],
  "advanced_extensions": ["string"],
  "estimated_extra_minutes": int,
  "_self_check": {
    "voice_match_with_base": true,
    "no_contradiction_with_base": true,
    "no_new_ncert_prose": true
  }
}
"""


class DeltaChunkGeneratorAgent(BaseAgent):
    agent_id = "delta_chunk_generator"
    json_mode = True
    max_tokens = 8000
    temperature = 0.6

    def prepare_inputs(self, *, base_chunk_path: Path, voice_doc_path: Path,
                       target_audience: str) -> dict:
        chunk = load_json(base_chunk_path)
        chunk_hash = hashlib.sha256(
            json.dumps(chunk, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        return {
            "base_chunk": chunk,
            "base_chunk_id": chunk.get("id") or "missing_id",
            "base_chunk_hash": chunk_hash,
            "voice_doc": voice_doc_path.read_text(encoding="utf-8"),
            "target_audience": target_audience,
            "delta_id": f"delta_{uuid.uuid4().hex[:12]}",
        }

    def build_prompt(self, inputs: dict) -> str:
        return f"""\
{PROMPT_PROLOGUE}

OUTPUT SCHEMA:
```json
{OUTPUT_SCHEMA}
```

INPUTS:

target_audience: {inputs["target_audience"]}
base_chunk_id: {inputs["base_chunk_id"]}
base_chunk_hash: {inputs["base_chunk_hash"]}
delta_id: {inputs["delta_id"]}

REASONIFY HOUSE VOICE (match exactly):

{inputs["voice_doc"][:3000]}

BASE CHUNK:
```json
{json.dumps(inputs["base_chunk"], ensure_ascii=False, indent=2)}
```

Now produce the delta overlay for `{inputs["target_audience"]}`.
"""

    def validate_output(self, output: dict) -> list[str]:
        failures = []
        if output.get("schema") != "delta-chunk-1.0":
            failures.append("Schema mismatch")
        if not output.get("base_chunk_id"):
            failures.append("Missing base_chunk_id")
        if not output.get("base_chunk_hash"):
            failures.append("Missing base_chunk_hash")
        sc = output.get("_self_check", {})
        for flag in ["voice_match_with_base", "no_contradiction_with_base", "no_new_ncert_prose"]:
            if sc.get(flag) is not True:
                failures.append(f"_self_check.{flag} must be True")
        return failures


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--base-chunk", required=True)
    p.add_argument("--voice-doc", required=True)
    p.add_argument("--target-audience", required=True,
                   choices=["struggling_learner", "advanced_learner",
                           "ESL_learner", "L2_speaker", "remediation_after_error", "exam_revision"])
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    p.add_argument("--output", required=True)
    args = p.parse_args()

    agent = DeltaChunkGeneratorAgent(language=args.language)
    output, log = agent.run(
        base_chunk_path=Path(args.base_chunk),
        voice_doc_path=Path(args.voice_doc),
        target_audience=args.target_audience,
    )
    Path(args.output).write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}")
