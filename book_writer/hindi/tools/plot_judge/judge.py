"""Hindi plot judge — same as English with Hindi prompt translation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3]))

from english.tools.plot_judge.judge import (  # noqa: E402, F401
    PlotJudgeResult,
    parse_llm_response,
    PROMPT_TEMPLATE as _ENGLISH_TEMPLATE,
)

# Hindi-language prompt template (same logic, Hindi instructions)
HINDI_PROMPT_TEMPLATE = """\
आप एक हिंदी साहित्य के विद्वान हैं। आपको यह जाँचना है कि एक रीज़नीफ़ाई "Prose Chapter
Chunk" मूल NCERT अध्याय के कथानक-संरचना (plot structure) को संरक्षित तो नहीं कर रहा।

मूल अध्याय (NCERT): {ncert_chapter_title}, कक्षा {ncert_class}, पाठ्यपुस्तक
{ncert_textbook}, लेखक: {author}.

NCERT अध्याय के कथानक-बिंदु (chapter_meta से):
{plot_beats_json}

जाँचा जाने वाला Reasonify chunk:

--- BEGIN CHUNK ---
{chunk_text}
--- END CHUNK ---

प्रश्न: क्या यह chunk मूल अध्याय के plot beats को दोहरा रहा है?

विशेष रूप से देखें:
1. क्या chunk का कोई section (विशेषतः comparative_analysis,
   comprehension_passages, या setting_and_atmosphere) NCERT अध्याय की
   घटना-क्रम का अनुसरण कर रहा है?
2. क्या मेल-खाते कथानक-स्थानों पर समान कार्य वाले पात्र रखे गए हैं?
3. क्या chunk का विश्लेषणात्मक कथन परोक्ष रूप से कथानक का पुनर्कथन है?

केवल JSON में उत्तर दें:
{{
  "verdict": "PASS" | "FAIL",
  "matched_beats": [...],
  "evidence": "2-3 वाक्यों में स्पष्टीकरण",
  "confidence": "high" | "medium" | "low"
}}

कठोरता बरतें। IN_COPYRIGHT mode में plot-beat preservation = HARD BLOCK।
"""


def build_prompt_hindi(chunk_text: str, chapter_meta: dict) -> str:
    import json
    return HINDI_PROMPT_TEMPLATE.format(
        ncert_chapter_title=chapter_meta.get("title", "अज्ञात"),
        ncert_class=chapter_meta.get("class", "?"),
        ncert_textbook=chapter_meta.get("textbook", "?"),
        author=chapter_meta.get("author", "अज्ञात"),
        plot_beats_json=json.dumps(chapter_meta.get("plot_beats", []), ensure_ascii=False, indent=2),
        chunk_text=chunk_text,
    )
