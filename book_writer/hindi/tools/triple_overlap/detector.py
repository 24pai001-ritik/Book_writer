"""Hindi triple-overlap detector — same logic as English."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3]))

from english.tools.triple_overlap.detector import (  # noqa: E402, F401
    TripleOverlapResult,
    parse_llm_response,
)

# Hindi prompt template
HINDI_PROMPT_TEMPLATE = """\
आप जाँच रहे हैं कि एक chunk बहु-अक्षीय व्युत्पन्न-लेखन (multi-axis derivative
authorship) का पैटर्न दिखा रहा है। यदि व्यक्तिगत तत्व नाम बदलकर पेश किए गए हों
तब भी multi-axis overlap = derivative.

मूल NCERT अध्याय:
  शीर्षक: {ncert_chapter_title}
  लेखक: {author}
  संक्षिप्त कथानक: {plot_summary}
  मुख्य पात्र:
{characters}
  सेटिंग: {setting}

Reasonify chunk के comprehension passages / fresh examples / comparative
analysis (वे section जहाँ drift की संभावना सबसे अधिक है):

--- BEGIN ---
{passages_text}
--- END ---

प्रत्येक axis पर YES/NO दें।

axis_1_paatra_overlap (पात्र-अध्यारोपण):
  क्या chunk में कोई ऐसा पात्र है जो NCERT पात्र की समान भूमिका
  (mentor / antagonist / foil) निभा रहा है, भले ही अलग नाम से?

axis_2_sthal_overlap (सेटिंग-अध्यारोपण):
  क्या chunk के fresh content में वैसा ही setting type और narrative role है
  जैसा NCERT अध्याय में?

axis_3_ghatna_krama_overlap (कथानक-क्रम अध्यारोपण):
  क्या chunk का event sequence NCERT से मेल खाता है — समान problem,
  escalation, resolution?

केवल JSON में उत्तर:
{{
  "axis_1_character_overlap": "YES" | "NO",
  "axis_1_evidence": "...",
  "axis_2_setting_overlap": "YES" | "NO",
  "axis_2_evidence": "...",
  "axis_3_plot_beat_overlap": "YES" | "NO",
  "axis_3_evidence": "...",
  "confidence": "high" | "medium" | "low"
}}
"""


def build_prompt_hindi(passages_text: str, chapter_meta: dict) -> str:
    import json
    chars = chapter_meta.get("characters", [])
    if isinstance(chars, list):
        chars_text = "\n".join(f"  - {c}" for c in chars) or "  (कोई नहीं)"
    else:
        chars_text = json.dumps(chars, ensure_ascii=False, indent=2)
    return HINDI_PROMPT_TEMPLATE.format(
        ncert_chapter_title=chapter_meta.get("title", "अज्ञात"),
        author=chapter_meta.get("author", "अज्ञात"),
        plot_summary=chapter_meta.get("plot_summary", "उपलब्ध नहीं"),
        characters=chars_text,
        setting=chapter_meta.get("setting", "उपलब्ध नहीं"),
        passages_text=passages_text,
    )
