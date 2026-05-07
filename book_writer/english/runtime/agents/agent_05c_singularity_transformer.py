"""
Agent 5c — Singularity Chunk 2.0 Transformer.

Takes a prose-chunk-1.0 (Agent 5 output) plus the literary spec (Agent 2
output) and emits a singularity-chunk-2.0 with the AI-tutor consumption
fields the schema demands:

  - knowledge_graph: prerequisite_chunks, successor_chunks,
    concepts_introduced/reinforced/assumed
  - tutor_metadata: 5 session modes (lecture/explore/supportive/revise/testing),
    tutor_prompts per mode, adaptive_difficulty hints, delta_overlays roster
  - cultural_context_used: which CCL scenarios appeared in the prose chunk
  - distractor_diagnostics: option-level misconception_id + remediation_chunk_id
    for every MCQ wrong-answer
  - answer_paths: multiple solution paths for non-MCQ questions

This is a pure transformation. The Chinese wall is preserved: the
transformer never sees NCERT prose, only the prose chunk that already
passed the wall.

CALL ORDER:
    Agent 5 (Author) → produces prose-chunk-1.0
    Agent 7 (Auditor) → audits the prose chunk
    Agent 5c (this) → IF audit PASS/BORDERLINE, produces singularity-chunk-2.0

The singularity chunk is what the AI tutor consumes; the prose chunk is
what the printed book consumes. Same source of truth, two surfaces.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from english.runtime.agents.base import BaseAgent


SECTION_SCHEMA_HINT = """{
  "schema": "singularity-chunk-2.0",
  "id": "<uuid>",
  "base_prose_chunk_id": "<id of the prose chunk this was transformed from>",
  "chapter_metadata": {<copy from prose chunk>},
  "knowledge_graph": {
    "prerequisite_chunks": [<chunk_ids learner must complete first, e.g. earlier-grade chunks>],
    "successor_chunks": [<chunk_ids that build on this>],
    "concepts_introduced": [<concept name strings>],
    "concepts_reinforced": [<concept name strings>],
    "concepts_assumed": [<concept name strings>]
  },
  "tutor_metadata": {
    "session_modes": ["lecture", "explore", "supportive", "revise", "testing"],
    "tutor_prompts": {
      "lecture": "<2-3 sentence tutor opener for delivering this chapter as a lecture>",
      "explore": "<2-3 sentence opener that invites the learner to investigate>",
      "supportive": "<2-3 sentence opener for a struggling learner>",
      "revise": "<2-3 sentence opener for revision before exam>",
      "testing": "<2-3 sentence opener for an assessment session>"
    },
    "adaptive_difficulty": {
      "struggling_signal": "<what learner behaviour would suggest tutor should drop to a delta_struggling>",
      "advanced_signal": "<what learner behaviour would suggest tutor should switch to a delta_advanced>",
      "esl_signal": "<what behaviour suggests delta_esl is needed>"
    },
    "delta_overlays_available": ["delta_struggling", "delta_advanced", "delta_esl"]
  },
  "cultural_context_used": [<CCL scenario IDs that appear in prose chunk, e.g. "ccl_kirana_001">],
  "answer_paths_added": <int>,
  "distractor_diagnostics_added": <int>,
  "transformer_metadata": {
    "transformed_from": "<prose chunk hash>",
    "transformed_at": "<iso timestamp>"
  }
}
"""


PROMPT = """\
You are Agent 5c, the Singularity Chunk 2.0 Transformer.

You receive a prose-chunk-1.0 (the printed-book version) and the literary
spec it was generated from. You produce a singularity-chunk-2.0 — the same
chunk extended with AI-tutor consumption fields.

This is a pure transformation. You MUST NOT add new content, change wording,
or invent facts beyond what is already in the prose chunk and the spec.
Your only job is to derive the AI-tutor metadata from what already exists.

==================== INPUT: PROSE CHUNK ====================
{prose_chunk_json}
==================== END INPUT ====================

==================== INPUT: LITERARY SPEC ====================
{literary_spec_json}
==================== END INPUT ====================

==================== TASK ====================

Produce a JSON document conforming to this shape:

{schema_hint}

Specific guidance:

1. knowledge_graph.concepts_introduced — extract from spec.concepts where
   they're flagged as "introduced" (or, if absent, infer from chunk's
   thematic_interpretation as the new ideas this chapter brings).

2. knowledge_graph.concepts_reinforced — concepts the chunk uses but does
   not introduce; they were established in earlier chunks.

3. knowledge_graph.concepts_assumed — concepts the chunk uses without
   explanation, expecting the learner to already know them.

4. knowledge_graph.prerequisite_chunks / successor_chunks — leave as empty
   arrays unless the spec explicitly references prior or follow-up chapter
   IDs. Do NOT invent chunk IDs.

5. tutor_prompts — write 5 short openers (2-3 sentences each) using the
   chapter's voice and the spec's themes. Examples:
     lecture:    "Today we'll read Tagore's 'Vocation' together. Notice how..."
     explore:    "Look at the three figures the speaker watches. What do they..."
     supportive: "If poetry feels hard, start here: just one image at a time..."
     revise:     "Quick recap before your test — three themes, three figures..."
     testing:    "Open your notebook. Three short questions to check your..."

6. cultural_context_used — scan the prose chunk for CCL scenario IDs
   (format: ccl_*_NNN). Include only those actually appearing. If none, []
   is fine.

7. distractor_diagnostics_added — if the prose chunk's exam_preparation
   section has MCQs, count how many had distractors mapped to misconception
   IDs. If none, 0.

8. answer_paths_added — for each non-MCQ question, suggest 1-2 alternative
   solution paths in addition to the chunk's existing approach. Capture
   them in tutor_metadata.alternate_paths_per_question (key = question
   index, value = list of approach strings). Do not modify the original
   answer_path; only add alternates.

9. adaptive_difficulty signals — describe in plain language what learner
   behaviour during a Singularity session would trigger a switch to each
   delta. Examples:
     struggling_signal: "Learner asks 'what does X mean' more than twice
                         per minute, OR rephrases the question back to the
                         tutor without attempting an answer."
     advanced_signal:   "Learner answers within 5 seconds AND volunteers
                         a connection to a topic outside the chapter."
     esl_signal:        "Learner asks for word-meanings of >3 common
                         English words, OR types responses in Hindi."

10. transformer_metadata.transformed_from — copy the input prose chunk's id;
    the transformer pipeline will overwrite with the actual hash.

Output ONLY valid JSON. No prose explanation, no markdown fences.
"""


class SingularityTransformerAgent(BaseAgent):
    agent_id = "05c_singularity_transformer"
    max_tokens = 4000
    json_mode = True
    temperature = 0.2  # Low — this is a transformation, not generation

    def __init__(self, language: str = "english"):
        super().__init__()
        self.language = language

    def prepare_inputs(self, *,
                       prose_chunk_path: Path,
                       literary_spec_path: Path) -> dict:
        prose_chunk = json.loads(prose_chunk_path.read_text(encoding="utf-8"))
        literary_spec = json.loads(literary_spec_path.read_text(encoding="utf-8"))
        return {
            "prose_chunk": prose_chunk,
            "literary_spec": literary_spec,
        }

    def build_prompt(self, inputs: dict) -> str:
        return PROMPT.format(
            prose_chunk_json=json.dumps(inputs["prose_chunk"], ensure_ascii=False, indent=2)[:12000],
            literary_spec_json=json.dumps(inputs["literary_spec"], ensure_ascii=False, indent=2)[:6000],
            schema_hint=SECTION_SCHEMA_HINT,
        )

    def process_response(self, response_text: str, inputs: dict) -> dict:
        # V4: stamp identifying fields BEFORE validate runs
        output = json.loads(response_text)
        prose_chunk = inputs["prose_chunk"]
        output["schema"] = "singularity-chunk-2.0"
        output.setdefault("id", f"sing_{uuid.uuid4().hex[:12]}")
        output["base_prose_chunk_id"] = prose_chunk.get("id") or "missing"
        output.setdefault("chapter_metadata", prose_chunk.get("chapter_metadata", {}))
        output.setdefault("transformer_metadata", {})
        output["transformer_metadata"]["transformed_at"] = datetime.now(timezone.utc).isoformat()
        return output

    def post_process(self, output: dict, inputs: dict) -> dict:
        # No-op; everything happens in process_response
        return output

    def validate_output(self, output: dict) -> list[str]:
        failures = []
        if output.get("schema") != "singularity-chunk-2.0":
            failures.append(f"schema mismatch: {output.get('schema')!r}")
        for required in ("knowledge_graph", "tutor_metadata", "base_prose_chunk_id"):
            if required not in output:
                failures.append(f"missing required field: {required}")
        # Knowledge graph must have all five concept lists (even if empty)
        kg = output.get("knowledge_graph", {})
        for k in ("prerequisite_chunks", "successor_chunks",
                  "concepts_introduced", "concepts_reinforced", "concepts_assumed"):
            if k not in kg:
                failures.append(f"knowledge_graph missing: {k}")
        # Tutor metadata must have all 5 modes
        tm = output.get("tutor_metadata", {})
        prompts = tm.get("tutor_prompts", {})
        for mode in ("lecture", "explore", "supportive", "revise", "testing"):
            if mode not in prompts or not prompts[mode]:
                failures.append(f"tutor_prompts missing or empty: {mode}")
        return failures
