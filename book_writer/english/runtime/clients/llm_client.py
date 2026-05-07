"""
Unified LLM client for Reasonify pipeline.

Primary: Anthropic Claude (Opus 4.7 for Agent 5; Sonnet for Agents 1/4/8;
Haiku for cheap classification).

Fallback: Google Gemini 2.5 (when Claude is rate-limited or for parallelism).

Configuration via environment variables:
    ANTHROPIC_API_KEY   — required
    GEMINI_API_KEY      — optional (enables fallback)
    REASONIFY_MODEL_*   — per-agent model override (see _DEFAULT_MODELS)

Usage:
    from runtime.clients.llm_client import get_client
    client = get_client()
    response = client.generate(
        prompt="...",
        agent_id="05_clean_room_literary_author",
        max_tokens=8000,
    )
    print(response.text)
    print(response.input_tokens, response.output_tokens)
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Optional

# Soft imports — fail late so the rest of the pipeline can be imported even
# without the LLM SDKs available (useful for testing tools in isolation).
try:
    import anthropic
    _HAS_ANTHROPIC = True
except ImportError:
    _HAS_ANTHROPIC = False

try:
    import google.generativeai as genai
    _HAS_GEMINI = True
except ImportError:
    _HAS_GEMINI = False


# ---- Per-agent model defaults ---------------------------------------------

_DEFAULT_MODELS = {
    # Heavy reasoning + literary voice — needs the strongest model
    "02_literary_spec_extractor": "claude-opus-4-7",
    "05_clean_room_literary_author": "claude-opus-4-7",
    "05b_bhaavarth_generator": "claude-opus-4-7",
    "07_literary_compliance_auditor": "claude-opus-4-7",

    # Plot/character/triple judges — strong reasoning, smaller context
    "plot_judge": "claude-opus-4-7",
    "character_judge": "claude-opus-4-7",
    "triple_overlap": "claude-opus-4-7",

    # Structured extraction + mapping — Sonnet sufficient
    "01_literary_ingestion": "claude-sonnet-4-6",
    "04_image_concept_mapper": "claude-sonnet-4-6",
    "06_comprehension_passage_generator": "claude-sonnet-4-6",
    "08_ncert_book_mapper": "claude-sonnet-4-6",

    # Cheap classification (e.g. PD-mode triage if added)
    "_cheap": "claude-haiku-4-5-20251001",
}


# ---- Response wrapper ------------------------------------------------------

@dataclass
class LLMResponse:
    text: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    stop_reason: str = ""
    raw: dict = field(default_factory=dict)
    elapsed_seconds: float = 0.0
    provider: str = "anthropic"  # or "gemini"


# ---- Base client interface -------------------------------------------------

class LLMClient:
    """Abstract base. Implementations: AnthropicClient, GeminiClient."""

    def generate(
        self,
        prompt: str,
        *,
        agent_id: str = "",
        system: Optional[str] = None,
        max_tokens: int = 4000,
        temperature: float = 0.7,
        json_mode: bool = False,
        max_retries: int = 3,
    ) -> LLMResponse:
        raise NotImplementedError


# ---- Anthropic implementation ----------------------------------------------

class AnthropicClient(LLMClient):
    """Wrapper around anthropic.Anthropic with retry logic."""

    def __init__(self, api_key: Optional[str] = None):
        if not _HAS_ANTHROPIC:
            raise ImportError(
                "anthropic package not installed. Run: pip install anthropic>=0.40.0"
            )
        api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY not set. Export the key or pass api_key="
            )
        self.client = anthropic.Anthropic(api_key=api_key)

    def generate(
        self,
        prompt: str,
        *,
        agent_id: str = "",
        system: Optional[str] = None,
        max_tokens: int = 4000,
        temperature: float = 0.7,
        json_mode: bool = False,
        max_retries: int = 3,
    ) -> LLMResponse:
        model = _resolve_model(agent_id)

        if json_mode:
            # Anthropic supports JSON via prompt instruction
            prompt = (
                f"{prompt}\n\n"
                "Respond with valid JSON only — no preamble, no commentary, "
                "no markdown fences."
            )

        kwargs = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system

        start = time.time()
        last_err = None
        for attempt in range(max_retries):
            try:
                resp = self.client.messages.create(**kwargs)
                elapsed = time.time() - start

                text = "".join(
                    block.text for block in resp.content
                    if hasattr(block, "text")
                )

                return LLMResponse(
                    text=text,
                    model=model,
                    input_tokens=resp.usage.input_tokens,
                    output_tokens=resp.usage.output_tokens,
                    stop_reason=resp.stop_reason or "",
                    raw=resp.model_dump() if hasattr(resp, "model_dump") else {},
                    elapsed_seconds=elapsed,
                    provider="anthropic",
                )
            except anthropic.RateLimitError as e:
                last_err = e
                wait = 2 ** attempt * 5
                print(f"[anthropic] rate limit; waiting {wait}s (attempt {attempt + 1}/{max_retries})")
                time.sleep(wait)
            except anthropic.APIConnectionError as e:
                last_err = e
                wait = 2 ** attempt
                time.sleep(wait)
            except anthropic.APIStatusError as e:
                if e.status_code in (500, 502, 503, 504, 529):
                    last_err = e
                    wait = 2 ** attempt * 3
                    time.sleep(wait)
                else:
                    raise
        raise RuntimeError(f"Anthropic LLM failed after {max_retries} retries: {last_err}")


# ---- Gemini implementation -------------------------------------------------

class GeminiClient(LLMClient):
    """Fallback for parallelism or rate-limit absorption."""

    _MODEL_MAP = {
        # Map agent_id keys to a Gemini model. Prefer Pro for heavy agents.
        "05_clean_room_literary_author": "gemini-2.5-pro",
        "05b_bhaavarth_generator": "gemini-2.5-pro",
        "02_literary_spec_extractor": "gemini-2.5-pro",
        "07_literary_compliance_auditor": "gemini-2.5-pro",
        "plot_judge": "gemini-2.5-pro",
        "character_judge": "gemini-2.5-pro",
        "triple_overlap": "gemini-2.5-pro",
    }

    def __init__(self, api_key: Optional[str] = None):
        if not _HAS_GEMINI:
            raise ImportError(
                "google-generativeai not installed. Run: pip install google-generativeai"
            )
        api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not set.")
        genai.configure(api_key=api_key)

    def generate(
        self,
        prompt: str,
        *,
        agent_id: str = "",
        system: Optional[str] = None,
        max_tokens: int = 4000,
        temperature: float = 0.7,
        json_mode: bool = False,
        max_retries: int = 3,
    ) -> LLMResponse:
        model_name = self._MODEL_MAP.get(agent_id, "gemini-2.5-flash")

        config = {
            "max_output_tokens": max_tokens,
            "temperature": temperature,
        }
        if json_mode:
            config["response_mime_type"] = "application/json"

        full_prompt = (system + "\n\n" + prompt) if system else prompt

        start = time.time()
        for attempt in range(max_retries):
            try:
                model = genai.GenerativeModel(model_name)
                resp = model.generate_content(
                    full_prompt,
                    generation_config=config,
                )
                elapsed = time.time() - start
                text = resp.text if hasattr(resp, "text") else ""
                usage = getattr(resp, "usage_metadata", None)
                return LLMResponse(
                    text=text,
                    model=model_name,
                    input_tokens=getattr(usage, "prompt_token_count", 0) if usage else 0,
                    output_tokens=getattr(usage, "candidates_token_count", 0) if usage else 0,
                    stop_reason=str(getattr(resp.candidates[0], "finish_reason", "")) if resp.candidates else "",
                    raw={},
                    elapsed_seconds=elapsed,
                    provider="gemini",
                )
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                time.sleep(2 ** attempt)
        raise RuntimeError("Gemini LLM failed")


# ---- Mock client for testing ----------------------------------------------

class MockClient(LLMClient):
    """Returns canned responses. Use REASONIFY_USE_MOCK=1 to enable.

    V4: agent-aware. Returns schema-shaped JSON per agent_id so the demo
    runs end-to-end in mock mode without API calls.
    """

    def generate(
        self,
        prompt: str,
        *,
        agent_id: str = "",
        max_tokens: int = 4000,
        json_mode: bool = False,
        **kwargs,
    ) -> LLMResponse:
        if json_mode:
            text = json.dumps(_mock_response_for(agent_id))
        else:
            text = (
                f"[MOCK RESPONSE for {agent_id}]\n"
                f"Prompt was {len(prompt)} chars.\n"
                "Set REASONIFY_USE_MOCK=0 and provide ANTHROPIC_API_KEY for real generation."
            )
        return LLMResponse(
            text=text,
            model=f"mock-{agent_id}",
            input_tokens=len(prompt) // 4,
            output_tokens=len(text) // 4,
            stop_reason="end_turn",
            provider="mock",
        )


def _mock_response_for(agent_id: str) -> dict:
    """Schema-shaped mock responses. Keep these minimal but valid."""
    a = (agent_id or "").lower()

    if "01" in a or "ingestion" in a:
        return {
            "schema": "lit-ingest-1.0",
            "chapter_meta": {
                "title": "Vocation",
                "author": "Rabindranath Tagore",
                "approx_wordcount": 220,
                "genre": "poem",
                "language": "english",
                "ncert_class": 5,
                "ncert_textbook": "Santoor",
                "ncert_chapter_number": 9,
            },
            "question_bank": {
                "schema": "ncert-questions-1.0",
                "ncert_wordcount": 220,
                "questions": [
                    {"id": "q1", "stem": "Why does the speaker envy the hawker?", "marks": 3},
                    {"id": "q2", "stem": "What does the speaker want to be?", "marks": 2},
                ],
            },
            "image_inventory": {"images": []},
        }

    if "02" in a or "spec_extractor" in a or "spec extract" in a:
        return {
            "schema": "lit-spec-1.0",
            "chapter_ref": {
                "title": "Vocation", "author": "Rabindranath Tagore",
                "ncert_class": 5, "ncert_textbook": "Santoor",
            },
            "themes": [
                {"tag": "freedom_vs_constraint",
                 "description": "Tension between childhood imagination and adult routine."},
                {"tag": "longing", "description": "Yearning for the unstructured life."},
            ],
            "craft_notes": {"structure": "Three parallel stanzas, watching-longing-contrast pattern."},
            "character_function_notes": "Hawker, gardener, watchman as figures of envied freedom.",
            "comparator_briefs": [{"author": "William Wordsworth", "work": "We Are Seven",
                                    "why": "Childhood perception, similar period."}],
            "vocabulary_glosses": [{"word": "hawker", "gloss": "street vendor"}],
            "_self_check": {
                "contains_ncert_prose": False,
                "contains_chapter_summary": False,
                "contains_quoted_dialogue": False,
                "contains_plot_sequence": False,
            },
        }

    if "04" in a or "image_mapper" in a:
        return {"schema": "image-bindings-1.0", "bindings": []}

    if "05c" in a or "singularity_transformer" in a:
        return {
            "schema": "singularity-chunk-2.0",
            "knowledge_graph": {
                "prerequisite_chunks": [],
                "successor_chunks": [],
                "concepts_introduced": ["freedom_vs_constraint", "longing"],
                "concepts_reinforced": [],
                "concepts_assumed": ["narrator", "stanza"],
            },
            "tutor_metadata": {
                "session_modes": ["lecture", "explore", "supportive", "revise", "testing"],
                "tutor_prompts": {
                    "lecture": "Today we read Tagore's Vocation. Watch how the speaker watches.",
                    "explore": "Look at the three figures the speaker watches. What do they have in common?",
                    "supportive": "If poetry feels hard, start with one image at a time.",
                    "revise": "Quick recap: three figures, three stanzas, one feeling.",
                    "testing": "Open your notebook. Three short questions to check understanding.",
                },
                "adaptive_difficulty": {
                    "struggling_signal": "Learner asks for word meanings repeatedly.",
                    "advanced_signal": "Learner connects to other freedom-themed poems.",
                    "esl_signal": "Learner types in Hindi or asks for translations.",
                },
                "delta_overlays_available": ["delta_struggling", "delta_advanced", "delta_esl"],
            },
            "cultural_context_used": [],
            "answer_paths_added": 0,
            "distractor_diagnostics_added": 0,
        }

    if a.endswith("05") or "clean_room" in a or "_author" in a or "literary_author" in a:
        return {
            "schema": "prose-chunk-1.0",
            "id": "prose_mock_001",
            "chapter_metadata": {
                "title": "Vocation", "author": "Rabindranath Tagore",
                "ncert_class": 5, "ncert_textbook": "Santoor",
                "ncert_edition": "Santoor-2024",
                "mode": "PD", "language": "english",
            },
            "banner": "",
            "contextual_framing": "Rabindranath Tagore (1861-1941) wrote this poem for The Crescent Moon (1913), a collection of children's verse. The poem captures a schoolboy's imagined freedom from his routine.",
            "thematic_interpretation": "Three figures the speaker watches - the hawker, the gardener, the watchman - become emblems of an unconstrained life. The poem builds through parallel stanzas, each ending with the speaker's longing 'I wish I were...'. The dichotomy between observed freedom and the speaker's school routine drives every image. Tagore grounds this universal feeling of constraint in the concrete details of Bengali street life.",
            "craft_analysis": "Three-stanza parallel structure mirrors the speaker's three observed figures. Each stanza follows watching, longing, contrast. The poet uses imagery and apostrophe.",
            "character_interpretation": "The hawker, gardener, watchman serve as figures of envied freedom rather than as developed characters. Their function is structural - they externalise the speaker's longing.",
            "setting_and_atmosphere": "A child's vantage point - window, gate, lane - frames the urban Bengali setting of the poem.",
            "comparative_analysis": "Wordsworth's We Are Seven shares this attention to childhood perception, though Tagore's tone is gentler.",
            "vocabulary_glosses": [
                {"word": "hawker", "gloss": "street vendor calling out goods to sell"},
                {"word": "watchman", "gloss": "night guard on patrol"},
            ],
            "exam_preparation": {
                "ncert_questions_addressed": [
                    {"question_id": "q1", "approach": "Identify what the hawker has that the speaker lacks - free movement, autonomy."}
                ],
                "reasonify_original_questions": [
                    {"stem": "Why does the speaker observe these three figures specifically?",
                     "blooms_level": "analyze", "marks": 4,
                     "answer_paths": [{"steps": ["each works independently", "each is outdoors", "each is unsupervised"]}]},
                    {"stem": "How does the parallel structure reinforce the theme?",
                     "blooms_level": "evaluate", "marks": 5,
                     "answer_paths": [{"steps": ["repeated watching-longing-contrast pattern", "creates accumulating envy"]}]},
                ],
            },
            "_self_check": {
                "voice_match": True,
                "wordcount_within_budget": True,
                "no_ncert_prose_reproduced": True,
                "banner_present_if_required": True,
                "rules_applied": ["clean_room", "voice_doc"],
            },
        }

    if "06b" in a or "question_generator" in a or "question_instance" in a:
        return {
            "schema": "question-instances-1.0",
            "ncert_wordcount": 220,
            "bloom_distribution": {"remember": 3, "understand": 3, "apply": 1,
                                   "analyze": 3, "evaluate": 2, "create": 0},
            "questions": [
                {"id": "q1", "stem": "Identify the central feeling expressed in the poem.",
                 "blooms_level": "remember", "difficulty": "easy", "marks": 1,
                 "question_type": "short",
                 "answer_paths": [{"approach": "name the longing for freedom",
                                   "steps": ["read first stanza", "identify wish phrase"]}]},
                {"id": "q2", "stem": "Why does the speaker envy the hawker?",
                 "blooms_level": "understand", "difficulty": "easy", "marks": 2,
                 "question_type": "short",
                 "answer_paths": [{"approach": "list freedoms hawker has",
                                   "steps": ["movement", "no schedule"]}]},
                {"id": "q3", "stem": "Compare the three figures the speaker watches.",
                 "blooms_level": "analyze", "difficulty": "medium", "marks": 4,
                 "question_type": "long",
                 "answer_paths": [{"approach": "tabular comparison",
                                   "steps": ["hawker", "gardener", "watchman"]}]},
                {"id": "q4", "stem": "Evaluate the parallel structure's effect.",
                 "blooms_level": "evaluate", "difficulty": "hard", "marks": 5,
                 "question_type": "long",
                 "answer_paths": [{"approach": "trace each stanza's pattern",
                                   "steps": ["watching", "longing", "contrast"]}]},
                {"id": "q5", "stem": "Apply Tagore's frame to a modern child's life.",
                 "blooms_level": "apply", "difficulty": "medium", "marks": 3,
                 "question_type": "long",
                 "answer_paths": [{"approach": "transpose figures to today",
                                   "steps": ["who would the speaker watch", "why"]}]},
            ],
        }

    if a.endswith("06") or "comprehension" in a:
        return {"schema": "comprehension-passages-1.0", "passages": [
            {"id": "p1", "title": "The Boatman",
             "passage_text": "On the river bend a small boat waits, painted blue. The boatman ties his rope and waits. The afternoon is hot, and the river runs slow. He watches the children walking home from school along the bund. He waves; they wave back.",
             "questions": [
                 {"stem": "What does the boatman do?", "marks": 2}
             ]},
        ]}

    if "08" in a or "ncert_mapper" in a or "book_mapper" in a:
        return {"schema": "ncert-mapping-1.0", "mapping": [
            {"ncert": {"chapter": 9, "section": "9.1", "title": "Vocation"},
             "reasonify": {"chapter": 1, "section": "1.1", "title": "Tagore's Vocation"},
             "relation": "1:1", "confidence": 0.92,
             "teacher_note": "Same poem; our chapter adds craft analysis and 4 board-level questions."}
        ]}

    if "delta" in a:
        return {
            "schema": "delta-chunk-1.0",
            "base_chunk_id": "prose_mock_001",
            "base_chunk_hash": "mockhash",
            "target_audience": "struggling",
            "overlay_sections": [
                {"section": "thematic_interpretation",
                 "mode": "augment_before",
                 "content": "Before reading, think about a time you wished you could do what someone else was doing."},
            ],
            "vocabulary_simplifications": [],
            "advanced_extensions": [],
            "_self_check": {
                "voice_match_with_base": True,
                "no_contradiction_with_base": True,
                "no_new_ncert_prose": True,
            },
        }

    if "plot_judge" in a:
        return {"verdict": "PASS", "matched_beats": 0, "evidence": "", "confidence": 0.9}

    if "character_judge" in a:
        return {"verdict": "PASS", "evidence": "Function-based, no arc.", "confidence": 0.9}

    if "triple" in a:
        return {"verdict": "PASS", "evidence": "No triple overlap.", "confidence": 0.9}

    if "voice_judge" in a or "voice" in a:
        return {"verdict": "OVERRIDE_PASS", "reason": "Mock voice judge sees no drift."}

    # Fallback
    return {"schema": "mock-1.0", "agent_id": agent_id, "mock": True}


# ---- Resolution ------------------------------------------------------------

def _resolve_model(agent_id: str) -> str:
    """Resolve which model to use for a given agent. Env override beats default."""
    env_key = f"REASONIFY_MODEL_{agent_id.upper()}"
    env_override = os.environ.get(env_key)
    if env_override:
        return env_override
    return _DEFAULT_MODELS.get(agent_id, _DEFAULT_MODELS["_cheap"])


# ---- Singleton accessor ---------------------------------------------------

_GLOBAL_CLIENT: Optional[LLMClient] = None


def get_client() -> LLMClient:
    """Get the configured LLM client (singleton)."""
    global _GLOBAL_CLIENT
    if _GLOBAL_CLIENT is not None:
        return _GLOBAL_CLIENT

    if os.environ.get("REASONIFY_USE_MOCK") == "1":
        _GLOBAL_CLIENT = MockClient()
        return _GLOBAL_CLIENT

    provider = os.environ.get("REASONIFY_LLM_PROVIDER", "anthropic").lower()
    if provider == "anthropic":
        _GLOBAL_CLIENT = AnthropicClient()
    elif provider == "gemini":
        _GLOBAL_CLIENT = GeminiClient()
    else:
        raise ValueError(
            f"Unknown REASONIFY_LLM_PROVIDER: {provider!r}. "
            "Set to 'anthropic' or 'gemini'."
        )
    return _GLOBAL_CLIENT


def reset_client():
    """For tests."""
    global _GLOBAL_CLIENT
    _GLOBAL_CLIENT = None


# ---- Helpers --------------------------------------------------------------

def extract_json(response_text: str) -> dict:
    """
    Extract JSON from an LLM response. Handles bare JSON, markdown-fenced JSON,
    and text-with-embedded-JSON fallback.
    """
    text = response_text.strip()

    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try fenced
    import re
    m = re.search(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass

    # Find first balanced JSON object
    start = text.find("{")
    if start >= 0:
        depth = 0
        in_string = False
        escape = False
        for i in range(start, len(text)):
            ch = text[i]
            if escape:
                escape = False
                continue
            if ch == "\\":
                escape = True
                continue
            if ch == '"' and not escape:
                in_string = not in_string
                continue
            if in_string:
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[start:i + 1])
                    except json.JSONDecodeError:
                        break

    raise ValueError(
        f"Could not extract JSON from LLM response (first 200 chars): {text[:200]!r}"
    )


# ---- CLI for testing ------------------------------------------------------

if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Test the LLM client.")
    p.add_argument("--prompt", required=True)
    p.add_argument("--agent-id", default="01_literary_ingestion")
    p.add_argument("--max-tokens", type=int, default=500)
    args = p.parse_args()

    client = get_client()
    resp = client.generate(args.prompt, agent_id=args.agent_id, max_tokens=args.max_tokens)
    print(f"Model: {resp.model}")
    print(f"Tokens: in={resp.input_tokens}, out={resp.output_tokens}")
    print(f"Elapsed: {resp.elapsed_seconds:.2f}s")
    print(f"Stop: {resp.stop_reason}")
    print("---")
    print(resp.text)
