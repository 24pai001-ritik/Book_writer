"""
Base class for all pipeline agents.

Provides:
  - LLM client access via runtime.clients.llm_client.get_client()
  - Prompt template loading from .claude/agents/<id>.md
  - Standard input/output JSON handling with NFC normalization
  - Provenance hooks (input/output hashes)

Subclasses implement:
  - prepare_inputs(self, ...) -> dict     — assembles inputs for the prompt
  - build_prompt(self, inputs: dict) -> str — fills the agent's prompt template
  - process_response(self, response_text, inputs) -> dict — parses LLM output
  - validate_output(self, output: dict) -> list[str] — schema validation
"""

from __future__ import annotations

import json
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Path setup: agent files import from runtime.clients
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from english.runtime.clients.llm_client import get_client, LLMResponse, extract_json
from english.tools._common.utils import sha256_string, sha256_json_canonical, now_iso


@dataclass
class AgentInvocationLog:
    agent_id: str
    model: str
    input_hash: str
    output_hash: str
    context_window_hash: str
    input_tokens: int
    output_tokens: int
    elapsed_seconds: float
    timestamp: str
    json_mode: bool = False
    contained_ncert_text: bool = False


class BaseAgent:
    """Abstract base. Subclass and implement the four hooks."""

    agent_id: str = "base"
    json_mode: bool = True  # most agents emit JSON
    max_tokens: int = 4000
    temperature: float = 0.7
    language: str = "english"  # "english" or "hindi"

    def __init__(self, language: str = "english"):
        self.language = language
        self.client = get_client()
        # Load prompt template
        self._template_path = (
            ROOT / language / ".claude" / "agents" / f"{self.agent_id}.md"
        )

    # ---- Hooks subclasses must implement ----------------------------------

    def prepare_inputs(self, **kwargs) -> dict:
        """Return dict of inputs to be used in build_prompt."""
        return dict(kwargs)

    def build_prompt(self, inputs: dict) -> str:
        """Build the LLM prompt from inputs. Default: load template + append JSON inputs."""
        template = self._load_template()
        return f"{template}\n\n## Inputs\n\n```json\n{json.dumps(inputs, ensure_ascii=False, indent=2)}\n```"

    def process_response(self, response_text: str, inputs: dict) -> dict:
        """Parse the LLM response into the agent's structured output."""
        if self.json_mode:
            return extract_json(response_text)
        return {"text": response_text}

    def validate_output(self, output: dict) -> list[str]:
        """Return list of validation failures. Empty = passed."""
        return []

    def post_process(self, output: dict, inputs: dict) -> dict:
        """Optional final transformation. Default: return as-is."""
        return output

    # ---- Template loader --------------------------------------------------

    def _load_template(self) -> str:
        if self._template_path.exists():
            return self._template_path.read_text(encoding="utf-8")
        return f"# Agent: {self.agent_id}\n\n(template file missing at {self._template_path})"

    # ---- Public entrypoint ------------------------------------------------

    def run(self, **kwargs) -> tuple[dict, AgentInvocationLog]:
        """
        Run this agent. Returns (output_dict, invocation_log).
        """
        # Prepare
        inputs = self.prepare_inputs(**kwargs)
        prompt = self.build_prompt(inputs)
        prompt = unicodedata.normalize("NFC", prompt)

        # Hash inputs
        input_hash = sha256_json_canonical(inputs)
        context_hash = sha256_string(prompt)

        # Invoke
        response = self.client.generate(
            prompt,
            agent_id=self.agent_id,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            json_mode=self.json_mode,
        )

        # Parse + validate + post-process
        try:
            output = self.process_response(response.text, inputs)
        except Exception as e:
            raise RuntimeError(f"{self.agent_id}: failed to parse LLM response: {e}\nResponse: {response.text[:500]}")

        failures = self.validate_output(output)
        if failures:
            raise ValueError(f"{self.agent_id}: output validation failures: {failures}")

        output = self.post_process(output, inputs)
        output_hash = sha256_json_canonical(output)

        log = AgentInvocationLog(
            agent_id=self.agent_id,
            model=response.model,
            input_hash=input_hash,
            output_hash=output_hash,
            context_window_hash=context_hash,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            elapsed_seconds=response.elapsed_seconds,
            timestamp=now_iso(),
            json_mode=self.json_mode,
        )

        return output, log


# ---- Helpers for chinese-wall guarantees ----------------------------------

def assert_no_ncert_text(prompt: str, ncert_text_corpus: list[str] | None = None) -> bool:
    """
    Sanity check: prompt must not contain large chunks of NCERT prose.

    This is a heuristic only — the real wall is enforced by the orchestrator's
    chinese_wall verifier which checks file-allow-lists. This is a belt-and-
    suspenders check inside the agent.
    """
    # If a corpus is provided, do n-gram check
    if ncert_text_corpus:
        prompt_lower = prompt.lower()
        for ncert_text in ncert_text_corpus:
            # Very rough: any 50-char substring of NCERT in the prompt = wall breach
            for i in range(0, len(ncert_text) - 50, 50):
                window = ncert_text[i:i + 50].lower()
                if window in prompt_lower:
                    return False
    return True
