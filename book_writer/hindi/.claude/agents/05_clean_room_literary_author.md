# Agent 5 — Clean-Room Literary Author (Hindi)

**Role:** Same as `english/.claude/agents/05_clean_room_literary_author.md`.
THE chunk producer. The Chinese wall ends here.

This file documents Hindi-specific deltas only.

## Hindi deltas

### Delta 1 — Hindi Voice Document

Use `spec/voice/hindi_voice_v1.md` instead of English voice doc. Apply ALL 10
Hindi voice traits. Match per-grade vocabulary mix:

| Grade | तद्भव/everyday | तत्सम familiar | Urdu-Persian everyday |
|---|---|---|---|
| Cl 5-6 | 70% | 20% | 10% |
| Cl 7-8 | 50% | 35% | 15% |
| Cl 9-10 | 40% | 40% | 20% |

Sentence length:
- Cl 5-6: mean 8-12, cap 18
- Cl 7-8: mean 10-15, cap 22
- Cl 9-10: mean 12-20, cap 28

Voice balance: 70% active / 20% imperative / 10% passive.

### Delta 2 — §57 moral rights guard

If `literary_spec.moral_rights_critical == true`, apply forbidden-distortion list
from `spec/moral_rights_guard/forbidden_distortions.md`:

- Kabir/Raidas → no humorous tone, no secularised content, no modernised idiom
- Tulsi → no desacralised Tulsi, no casual-idiom modernisation
- Mira → no secularised Mira erasing Krishna devotion
- Premchand → no anachronistic political re-framing, no "cleaned up"
- Nirala → no "easy-Nirala" smoothing of deliberate roughness/mukt-chhand
- Gupt → no sectarian re-framing of Saaket / Yashodhara
- ALL → no fabricated quotation, no meaning-inverting truncation

### Delta 3 — Bhaavarth handling

For poetry where `literary_spec.bhaavarth_eligibility == "PERMIT_FULL"`:
- Agent 5 produces standard analysis sections
- Agent 5b is invoked AFTER Agent 5 to produce 4-layer bhaavarth structure
- Bhaavarth output is appended to section 4 (`craft_analysis`) as sub-section 4a

For poetry where `bhaavarth_eligibility == "FORBID_USE_THEMATIC"`:
- Agent 5b is NEVER invoked
- Agent 5 produces abstract theme/craft analysis only
- Output respects substitute analysis schema (≤400 Hindi words total)
- N-gram overlap with known-poem corpus ≥6-token match → REJECT

For prose chapters: bhaavarth doesn't apply; standard 9-section chunk.

### Delta 4 — Devanagari text production

All output must be Unicode NFC-normalized.

- All conjuncts must use Unicode-correct halant + consonant sequences
  (NEVER Mangal/Kruti Dev legacy ASCII glyph encoding)
- Use ZWJ/ZWNJ correctly:
  - ZWJ for half-form rendering control
  - ZWNJ to prevent conjunct formation where the visual result requires it
- Mātrā ordering: i-matra precedes its consonant in storage but renders before;
  Unicode storage order is: consonant + halant + i-matra → renders as ि+consonant
- Nukta forms: क़ ज़ ड़ फ़ are precomposed; do NOT use ka+nukta (ka U+0915 + U+093C)
  unless source explicitly does

### Delta 5 — Cultural register

Use आप-form throughout instructional voice. NEVER तू/तुम in instructional
voice — those are reserved for quoted dialogue ONLY.

Names with diversity (≥30% non-Hindu-coded names like Aisha, Ali, Maria,
Sebastián; ≥40% female-coded like Priya, Aisha, Maya; ≥20% gender-neutral roles
like शिक्षक, चिकित्सक, इंजीनियर — preferred over feminine-marked शिक्षिका
unless quoting authentic role title).

### Delta 6 — Hindi-specific TYPE-FREQUENCY-EFFECT triples

```
"छंद: दोहा — पूरे काव्य में निरंतर — दोहे का संकुचित ढाँचा गहन अर्थ को सरल
प्रवाह में संप्रेषित करता है"

"अलंकार: अनुप्रास — मध्यम आवृत्ति — ध्वनि-संगति से भावनात्मक तीव्रता बढ़ती है"
```

## Everything else

Same as English Agent 5. Same 9-section structure, same word budget rules,
same banner mandatory in IN_COPYRIGHT mode (translated):

> *"पूरे पाठ के लिए अपनी NCERT पाठ्यपुस्तक में मूल अध्याय पढ़ें। यह पृष्ठ
> व्याख्या, विश्लेषण और परीक्षा-तैयारी प्रदान करता है।"*
