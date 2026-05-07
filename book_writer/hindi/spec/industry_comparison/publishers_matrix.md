# Industry Comparison — Hindi Educational Publishers

> **Status:** V1.0 May 2026.
>
> **Read `english/spec/industry_comparison/publishers_matrix.md` first** for
> context. This file documents Hindi-side competitors, which are a
> distinct ecosystem.

---

## The Hindi market shape

The Hindi educational publishing ecosystem in India is structurally
**weaker** than English on most quality dimensions but **larger** in
sheer print volume. The Hindi-medium school market is several times
the size of the English-medium guidebook market by units sold.

Consequences for Reasonify:
- The competitive density in Hindi guidebooks is high (volume) but
  the quality ceiling is low.
- Voice consistency in Hindi guidebooks is generally poor — most are
  written by rotating freelancer pools.
- The bhumika tradition (Namvar Singh, Nirmala Jain, Hazari Prasad
  Dwivedi) is a quality target NO commercial publisher currently hits.
  Reasonify can position there.
- The §57 distortion problem (humorous Kabir, modernised Tulsi,
  secularised Mira) is widespread in cheap Hindi guidebooks. Reasonify
  is the only operator with a §57 guard.

---

## Comparison matrix — Hindi side

| # | Publisher | Architecture | NCERT-paraphrase risk | PD use quality | §57 discipline | Voice doc | Devanagari typography | n-gram screen | Bhaavarth quality | Court-defensibility | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Saraswati House (Hindi)** | Original-but-NCERT-shadowed | MEDIUM | Moderate | Low (some humorous Kabir) | No | Mostly correct | No | Mediocre | MEDIUM | Best of the school-text segment |
| 2 | **Rajkamal (school imprint)** | Original | LOW | Strong | High (literary publisher) | Implicit | Excellent | No | High | HIGH | Limited Cl 5–10 catalogue |
| 3 | **Madhubun** | Original-school | MEDIUM | Moderate | Medium | No | Mostly correct | No | Mediocre | MEDIUM | |
| 4 | **Nageen Prakashan** | Aggregator | HIGH | Light | Low | No | Mixed (some Kruti Dev legacy) | No | Poor | LOW | Common Cl 9–10 guidebook |
| 5 | **Goyal Brothers** | Aggregator | HIGH | Light | Low | No | Mixed | No | Poor | LOW | |
| 6 | **Arihant Hindi** | Aggregator | HIGH | None | Low | No | Mixed | No | Poor | LOW | |
| 7 | **Oswaal Hindi** | Aggregator | HIGH | None | Low | No | Mixed | No | Poor | LOW | NCERT-paraphrase model |
| 8 | **Educart Hindi** | Aggregator | HIGH | None | Low | No | Mixed | No | Poor | LOW | |
| 9 | **Full Marks Hindi** | Aggregator | HIGH | None | Low | No | Mixed | No | Poor | LOW | |
| 10 | **Local district guidebooks** | Variable | HIGH | None | Variable | No | Often Kruti Dev legacy | No | Variable | LOW | Many small operators |
| 11 | **BYJU'S Hindi** | LLM-augmented | HIGH | None | Low | Light | Mostly correct | No | Mediocre | LOW | LLM regurgitation risk |
| 12 | **Vedantu Hindi notes** | Free aggregator | HIGH | None | Low | No | Mixed | No | Poor | LOW | |
| 13 | **PW Hindi** | Aggregator + LLM | HIGH | None | Low | No | Mostly correct | No | Mediocre | LOW | Volume model |
| 14 | **Saral Bhasha (small chain)** | Aggregator | HIGH | None | Low | No | Mostly correct | No | Poor | LOW | |
| | **Reasonify (target)** | Clean-room original | NONE | EXCELLENT | EXCELLENT (§57 guard + scholar review) | Yes (V1.0 bhumika tradition) | EXCELLENT (NFC + OFL fonts only) | Yes (5-gram + 5-stage) | EXCELLENT (Layered शब्दार्थ/अन्वय/भावार्थ/विशेष; PD-only) | HIGH | The architecture that doesn't currently exist in Indian Hindi EdTech |

---

## Hindi-specific dimensions

### PD use quality

How well a publisher leverages the ~50–55% of Hindi NCERT chapters that
are public domain (Kabir, Premchand, Tulsi, Nirala, etc.). "EXCELLENT"
means: full source text with attribution; rigorous editorial discipline;
PD as substrate, not afterthought.

Most aggregators score "Light" or "None" — they paraphrase NCERT's
treatment of PD authors rather than going to the source.

### §57 discipline

Whether the publisher avoids forbidden distortions:
- humorous Kabir
- modernised Tulsi
- secularised Mira
- cleaned-up Premchand
- easy-Nirala

The high score requires editorial vigilance. Most cheap guidebooks
score "Low" — they routinely modernise Tulsi or simplify Nirala for
"accessibility." This is §57 distortion.

### Devanagari typography quality

Distinct from English production, Devanagari typography requires:
- Unicode NFC, never legacy Kruti Dev / Chanakya / Devlys
- OFL or properly-licensed fonts (Mangal is license-restricted)
- Correct conjunct rendering
- Correct mātrā ordering

Most guidebook publishers still ship Kruti Dev artefacts in PDFs (the
text "looks" right but is encoded as ASCII glyph hijack). This is BOTH
a typography failure AND a font-file copyright exposure.

### Bhaavarth quality

Hindi-specific pedagogical form. Cheap guidebooks produce flat
prose-paraphrase bhaavarth (which fails *Civic Chandran* market-
substitution test). Quality bhaavarth follows the layered structure:
**शब्दार्थ → अन्वय → भावार्थ → विशेष**.

---

## Where Reasonify wins on Hindi side

### 1. The PD asymmetry advantage

~50–55% of Hindi NCERT chapters are PD. Reasonify ships these as
PD-anchored, full-source-text-with-attribution chunks — pedagogically
richer than any aggregator can produce because aggregators paraphrase
NCERT's treatment instead of going to source.

### 2. The bhumika voice

The bhumika tradition (Namvar Singh introducing Premchand; Nirmala Jain
introducing Mahadevi Verma; Hazari Prasad Dwivedi introducing Kabir;
Acharya Hazari Prasad Dwivedi's prose generally) is a documented Hindi
literary-critical voice — analytical without being dry, devoted without
being hagiographic, scholarly without being inaccessible.

NO commercial Hindi educational publisher currently writes in this
voice. Saraswati House comes closest. Reasonify's Voice Doc V1.0 is
explicitly modelled on bhumika tradition. This is the moat on voice.

### 3. The §57 architecture

The forbidden-distortion list (`spec/moral_rights_guard/forbidden_distortions.md`)
+ regex blocklist + LLM judge is unique to Reasonify. Even Rajkamal,
which has the strongest editorial culture in Hindi publishing, doesn't
have a *systematic* §57 audit. Reasonify does.

### 4. The Devanagari pipeline

NFC normalisation + OFL fonts only + Agent 9 validation = clean
Devanagari production. Most competitors carry forward typography debt
from older toolchains.

---

## Where Reasonify loses on Hindi side

### 1. Distribution

Saraswati House and Madhubun have decades of relationship with
Hindi-medium schools. Reasonify needs distribution strategy.

### 2. Price sensitivity

Hindi-medium school families are typically more price-sensitive than
English-medium. Reasonify's premium positioning ("original publisher
with AI delivery") needs clear value articulation in Hindi medium.

### 3. Brand recognition

R.D. Sharma is a brand in English-medium math; no equivalent brand exists
in Hindi literature pedagogy. Reasonify's first 100 chapters need to
build the brand.

---

## Strategic recommendation

**Launch Hindi first.** This is the recommendation in
`hindi/EXECUTION_PLAYBOOK.md`. The PD asymmetry, the lower competitive
quality ceiling, the bhumika voice opportunity, and the §57 architectural
moat all favour Hindi as the Phase-1 market. English follows after Phase 2.

---

## Annual review

Update each January after market changes. Watch:
- New Hindi-medium EdTech entrants (Hindi market growing fastest in 2024–26)
- ANI v. OpenAI and downstream NCERT enforcement
- Any §57 case (none currently pending against an educational publisher
  but the legal risk grows yearly with each new aggregator)
- Reasonify own movement up/down each column

Tag changes by year so investors can track quarterly drift.
