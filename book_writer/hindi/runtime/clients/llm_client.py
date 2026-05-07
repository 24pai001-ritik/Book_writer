"""Hindi LLM client — same module as English, re-exported for symmetry."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3]))

from english.runtime.clients.llm_client import (  # noqa: E402, F401
    LLMResponse,
    LLMClient,
    AnthropicClient,
    GeminiClient,
    MockClient,
    get_client,
    reset_client,
    extract_json,
)
