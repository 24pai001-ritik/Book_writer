"""Hindi character-arc-tracking detector."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3]))

from english.tools.character_judge.judge import (  # noqa: E402, F401
    CharacterJudgeResult,
    parse_llm_response,
)

HINDI_PROMPT_TEMPLATE = """\
आप एक हिंदी साहित्य के विद्वान हैं। आपको जाँचना है कि एक IN_COPYRIGHT अध्याय के
chunk में पात्र-विश्लेषण ने function-vs-arc भेद का पालन किया है या नहीं।

मूल अध्याय: {ncert_chapter_title}, लेखक: {author}.

Chunk का character_interpretation section:

--- BEGIN ---
{character_section}
--- END ---

भेद:

CHARACTER FUNCTION (अनुमत) — कृति की अर्थ-व्यवस्था में पात्र की संरचनात्मक भूमिका
का वर्णन। उदाहरण:
- "खलनायक नायक की नैतिक दृढ़ता को परखने का कार्य करता है।"
- "गुरु नायक के संदेहों का बाह्यीकरण करने वाला foil है।"

CHARACTER ARC (IN_COPYRIGHT mode में निषिद्ध) — पात्र के बदलाव के क्रम के माध्यम
से कथानक का पुनर्कथन। उदाहरण:
- "वह पहले डरी हुई थी, परीक्षा से साहस पाया, अंत में बदल गई।"
- "वह कायर था, पर बुद्धिमान वृद्ध से मिलकर साहसी बना।"

प्रश्न: क्या chunk का character_interpretation function से arc-tracking में
पार पहुँच रहा है?

केवल JSON में उत्तर:
{{
  "verdict": "PASS" | "FAIL",
  "violations": [...],
  "evidence": "2-3 वाक्य",
  "confidence": "high" | "medium" | "low"
}}

IN_COPYRIGHT mode में सीमा-रेखा (borderline) मामलों में भी FAIL दें।
"""


def build_prompt_hindi(character_section_text: str, chapter_meta: dict) -> str:
    return HINDI_PROMPT_TEMPLATE.format(
        ncert_chapter_title=chapter_meta.get("title", "अज्ञात"),
        author=chapter_meta.get("author", "अज्ञात"),
        character_section=character_section_text,
    )
