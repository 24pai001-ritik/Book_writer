"""
§57 moral-rights distortion check (Hindi).

Two-layer detection:
  Layer 1: regex blocklist for known forbidden distortion phrases
  Layer 2: LLM-judge for semantic distortion

Layer 1 is fast, deterministic, and catches the obvious cases ("humorous Kabir",
"modernised Tulsi", etc.). Layer 2 catches subtler distortions of register,
religious context, or aesthetic intention.

This module implements Layer 1. Layer 2 is implemented as a prompt template
in spec/moral_rights_guard/llm_judge_prompt.md and invoked separately by the
orchestrator.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict, field
from pathlib import Path

# ---- Regex blocklist -------------------------------------------------------

# Each entry: (pattern, author, distortion_type, message)
DISTORTION_PATTERNS = [
    # Kabir
    (re.compile(r"(मजेदार|हास्यास्पद|चुटकी(ले|दार))\s*कबीर"),
     "Kabir", "humorous_register",
     "'Humorous Kabir' is forbidden. Kabir's dohas are spiritual–critical poetry; treating them as 'funny' distorts the prophetic register."),

    (re.compile(r"(धर्मनिरपेक्ष|सेक्युलर)\s*कबीर"),
     "Kabir", "secularised",
     "'Secular Kabir' is forbidden. Kabir is explicitly trans-religious; stripping religion produces a different author."),

    (re.compile(r"आधुनिक\s*(रूप\s*में\s*)?कबीर"),
     "Kabir", "modernised_idiom",
     "Modernising Kabir's idiom is rewriting, not analysis."),

    # Tulsidas
    (re.compile(r"आधुनिक\s*(रूप\s*में\s*)?तुलसी(दास)?"),
     "Tulsidas", "modernised_idiom",
     "Modernising Tulsi's Awadhi is rewriting; Awadhi is the work."),

    (re.compile(r"(धर्मनिरपेक्ष|सेक्युलर|de[\s-]?sacrali[zs]ed)\s*तुलसी"),
     "Tulsidas", "desacralized",
     "De-sacralised Tulsi strips devotional context; that context IS the work."),

    # Mira
    (re.compile(r"(धर्मनिरपेक्ष|कृष्ण[\s-]मुक्त|सेक्युलर)\s*मीरा"),
     "Mira", "secularised",
     "Mira without Krishna is not Mira."),

    (re.compile(r"(पारिवारिक|पुनर्गृहीत|reunited)\s*मीरा"),
     "Mira", "patriarchal_redomestication",
     "Recasting Mira's defiance as 'rebellion later resolved' contradicts the biographical canon."),

    # Premchand
    (re.compile(r"(साफ[\s-]सुथरा|सरल|सुधारा\s*गया)\s*प्रेमचंद"),
     "Premchand", "sanitised_speech",
     "Smoothing Premchand's rural speech destroys the realism."),

    (re.compile(r"(सुखद\s*अंत|hopeful\s*ending|redemption)\s*.*?(पूस\s*की\s*रात|कफ़न)"),
     "Premchand", "sanitised_ending",
     "Adding hopeful endings to *पूस की रात* or *कफ़न* distorts the documented author intent."),

    # Nirala
    (re.compile(r"(आसान|सरल|सहज\s*किया\s*गया)\s*निराला"),
     "Nirala", "easy_nirala",
     "Smoothing Nirala's mukt-chhand into measured verse strips the modernist break."),

    # Maithili Sharan Gupt
    (re.compile(r"(साम्प्रदायिक|सेक्ट)\s*(गुप्त|साकेत|यशोधरा)"),
     "Maithili Sharan Gupt", "sectarian_reframing",
     "Sectarian re-framing of Saaket / Yashodhara distorts Gupt's humanistic re-readings."),

    # Subhadra Kumari Chauhan
    (re.compile(r"^[^झ]*झाँसी[^,]+,[^,]+$"),
     "Subhadra Kumari Chauhan", "reduced_to_one_poem",
     "Reducing Chauhan to 'झाँसी की रानी' alone distorts the author's range."),

    # Cross-author
    (re.compile(r'"\s*[^"]+\s*"\s*[—\-–]+\s*(कबीर|तुलसी|मीरा|प्रेमचंद|निराला|गुप्त|भारतेंदु)'),
     "any", "fabricated_quotation_check_required",
     "Quoted passage attributed to PD author. Verify against PD source corpus before publication."),

    (re.compile(r"(कबीर|तुलसी|मीरा)[^\n]{0,40}(हास्य|व्यंग्य\s*केवल|comedy[\s-]?only)"),
     "any", "register_inversion",
     "Reducing bhakti poet to comedy/satire-only distorts documented register."),
]


# ---- Result types ----------------------------------------------------------

@dataclass
class DistortionFinding:
    pattern_id: int
    author: str
    distortion_type: str
    message: str
    matched_text: str
    char_offset: int


@dataclass
class DistortionCheckResult:
    passed: bool
    findings: list[DistortionFinding] = field(default_factory=list)
    needs_llm_judge: bool = True
    llm_judge_prompt_path: str = "spec/moral_rights_guard/llm_judge_prompt.md"

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


# ---- Public API ------------------------------------------------------------

def check_moral_rights_distortion(text: str) -> DistortionCheckResult:
    """
    Layer 1 check. Always run regardless of mode (PD or IN_COPYRIGHT) — §57
    is perpetual.

    Returns passed=True only if NO distortion patterns match. The LLM judge
    (Layer 2) must still be run separately by the orchestrator.
    """
    findings: list[DistortionFinding] = []

    for pattern_id, (pattern, author, dtype, msg) in enumerate(DISTORTION_PATTERNS):
        for m in pattern.finditer(text):
            findings.append(DistortionFinding(
                pattern_id=pattern_id,
                author=author,
                distortion_type=dtype,
                message=msg,
                matched_text=m.group(),
                char_offset=m.start(),
            ))

    return DistortionCheckResult(
        passed=len(findings) == 0,
        findings=findings,
        needs_llm_judge=True,
    )


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    import argparse, sys
    p = argparse.ArgumentParser(description="Check chunk for §57 forbidden distortions.")
    p.add_argument("--input-file", required=True)
    args = p.parse_args()

    text = Path(args.input_file).read_text(encoding="utf-8")
    if args.input_file.endswith(".json"):
        data = json.loads(text)
        def flat(o):
            if isinstance(o, str): return o
            if isinstance(o, dict): return "\n".join(flat(v) for v in o.values())
            if isinstance(o, list): return "\n".join(flat(x) for x in o)
            return ""
        text = flat(data)

    result = check_moral_rights_distortion(text)
    print(result.to_json())
    sys.exit(0 if result.passed else 1)
