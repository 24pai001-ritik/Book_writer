"""
Agent 5b — Bhaavarth Generator (Hindi only).

Invoked AFTER Agent 5 ONLY when:
  - Language is Hindi
  - Genre is poetry
  - bhaavarth_eligibility == "PERMIT_FULL" (PD author per whitelist)
  - §57 moral-rights critical flag is honoured (no humorous Kabir, etc.)

Produces 4-layer bhaavarth structure:
  शब्दार्थ — word/phrase glosses for archaic/dialectal/Sanskrit-tatsama
  अन्वय     — syntactic re-ordering for prose-readable sense
  भावार्थ    — thematic/emotional meaning
  विशेष      — craft notes (meter, alankara, rasa, contextual significance)

Output is appended to chapter_draft.json as section 4a (sub-section of
craft_analysis).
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
आप Agent 5b (Bhaavarth Generator) हैं। आप केवल तभी invoke किए जाते हैं जब:
- भाषा हिंदी है
- विधा कविता है
- रचयिता PD whitelist में हैं (Kabir, Tulsidas, Mira, Surdas, Premchand,
  Subhadra Kumari Chauhan, Nirala (PD 2022), Maithili Sharan Gupt (PD 2025), etc.)
- §57 moral-rights guard pass हो चुका है

आपका कार्य: 4-स्तरीय bhaavarth संरचना उत्पन्न करना।

LAYER 1 — शब्दार्थ (10–20% शब्द-बजट):
  - केवल archaic / dialectal / Sanskrit-tatsama शब्दों का gloss
  - Modern Khari Boli शब्दों को gloss न करें
  - प्रत्येक gloss आपके शब्दों में हो

LAYER 2 — अन्वय (20–30%):
  - काव्यात्मक syntax को prose-readable क्रम में पुनर्रचना
  - शब्दों को बदलें नहीं — बस क्रम सीधा करें
  - मूल verse के साथ एकत्र दिखाएँ

LAYER 3 — भावार्थ (30–40%):
  - कविता / पद / दोहे का thematic + emotional अर्थ
  - सपाट गद्य-पुनर्कथन न हो — वह *Civic Chandran* market-substitution test fail करता है
  - rather विश्लेषणात्मक होना चाहिए — जैसे bhumika-tradition (Namvar Singh, Hazari Prasad Dwivedi) में

LAYER 4 — विशेष (20–30%):
  - छंद (दोहा/सोरठा/चौपाई/सवैया/मुक्त छंद/etc.)
  - अलंकार (अनुप्रास, उपमा, रूपक, इत्यादि — पहचानें और उद्धरण के बिना नाम लें)
  - रस (शृंगार/करुण/वीर/शांत/etc.)
  - सांदर्भिक महत्व (period/movement/author की sensibilities)

§57 अनुच्छेद का पालन — कभी भी:
- "मजेदार कबीर" / "हास्यास्पद कबीर" का स्वर न लें
- तुलसी को आधुनिक-धर्मनिरपेक्ष रूप में न ढालें
- मीरा से कृष्ण-भक्ति न मिटाएँ
- प्रेमचंद की rural-speech roughness को न smooth करें
- निराला की मुक्त-छंद roughness को न smooth करें

JSON में उत्तर दें।
"""

OUTPUT_SCHEMA = """\
{
  "schema": "bhaavarth-1.0",
  "verse_text": "string (PD verse being analysed; ≤4 lines per layer call)",
  "shabdaarth": [
    {"shabd": "string", "gloss": "string"}
  ],
  "anvay": "string (prose-readable reordering)",
  "bhaavarth": "string (analytical, NOT flat retelling)",
  "vishesh": {
    "chhand": "string",
    "alankara": ["string"],
    "rasa": "string",
    "context_note": "string"
  },
  "_self_check": {
    "respects_register": true,
    "no_humorous_distortion": true,
    "no_modernised_idiom": true,
    "no_secularised_devotional": true
  }
}
"""


class BhaavarthAgent(BaseAgent):
    agent_id = "05b_bhaavarth_generator"
    json_mode = True
    max_tokens = 4000
    temperature = 0.7

    def __init__(self):
        super().__init__(language="hindi")

    def prepare_inputs(self, *, spec_path: Path, pd_source_path: Path,
                       chapter_draft_path: Path,
                       moral_rights_guard_path: Path) -> dict:
        spec = load_json(spec_path)
        if not pd_source_path.exists():
            raise FileNotFoundError(f"PD source missing: {pd_source_path}")
        return {
            "spec": spec,
            "pd_verse_text": pd_source_path.read_text(encoding="utf-8"),
            "chapter_draft": load_json(chapter_draft_path),
            "moral_rights_guard": moral_rights_guard_path.read_text(encoding="utf-8") if moral_rights_guard_path.exists() else "",
        }

    def build_prompt(self, inputs: dict) -> str:
        return f"""\
{PROMPT_PROLOGUE}

OUTPUT SCHEMA:
```json
{OUTPUT_SCHEMA}
```

SPEC:
```json
{json.dumps(inputs["spec"], ensure_ascii=False, indent=2)}
```

PD VERSE TEXT (आप full text पढ़ सकते हैं; 4 layers में विश्लेषण करें):
---
{inputs["pd_verse_text"]}
---

§57 MORAL RIGHTS GUARD (forbidden distortions):

{inputs["moral_rights_guard"]}

अब bhaavarth उत्पन्न करें। 4-layer संरचना का पालन करें। §57 का सम्मान।
"""

    def validate_output(self, output: dict) -> list[str]:
        failures = []
        if output.get("schema") != "bhaavarth-1.0":
            failures.append(f"Schema mismatch: {output.get('schema')!r}")
        for layer in ["shabdaarth", "anvay", "bhaavarth", "vishesh"]:
            if layer not in output:
                failures.append(f"Missing layer: {layer}")
        sc = output.get("_self_check", {})
        for flag in ["respects_register", "no_humorous_distortion",
                     "no_modernised_idiom", "no_secularised_devotional"]:
            if sc.get(flag) is not True:
                failures.append(f"_self_check.{flag} must be true (got {sc.get(flag)!r})")
        return failures


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--spec", required=True)
    p.add_argument("--pd-source", required=True)
    p.add_argument("--chapter-draft", required=True)
    p.add_argument("--moral-rights-guard", default="")
    p.add_argument("--output", required=True)
    args = p.parse_args()

    agent = BhaavarthAgent()
    output, log = agent.run(
        spec_path=Path(args.spec),
        pd_source_path=Path(args.pd_source),
        chapter_draft_path=Path(args.chapter_draft),
        moral_rights_guard_path=Path(args.moral_rights_guard) if args.moral_rights_guard else Path(""),
    )

    Path(args.output).write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}")
