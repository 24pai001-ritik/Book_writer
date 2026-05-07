# Hindi Pipeline — Architecture

> **Inheritance:** Same 8-agent skeleton as `english/ARCHITECTURE.md`
> **Deltas from English:** bhaavarth gating, §57 moral-rights guard, Devanagari typography, translation discipline, 50%+ PD advantage

This document only covers what's DIFFERENT from English. Read `english/ARCHITECTURE.md`
first; everything there applies to Hindi unless contradicted below.

---

## The Hindi advantage (the structural asymmetry)

~50–55% of the Class 5–10 Hindi curriculum is **already PD as of May 2026**:

| PD wave | Authors entering PD | Status |
|---|---|---|
| Centuries | Kabir, Tulsi, Sur, Mira, Raidas, Bharatendu | Use freely with §57 guard |
| Old PD | Premchand (PD 1997), J.P. Prasad (PD 1998), M.P. Dwivedi (PD 1999) | Use freely with §57 guard |
| Recent PD | Subhadra Kumari Chauhan (PD 2009), **Nirala (PD 2022)** | Use with §57 guard; bhaavarth permitted |
| Newly PD (still warm) | **Maithili Sharan Gupt (PD 2025)**, **Rahul Sankrityayan (PD 2024)**, **Nehru *Bharat ki Khoj* English original (PD 2025; Hindi translation FLAGGED)** | Verify ingestion happened post-PD-date |

In-copyright Hindi authors (CRITICAL risk, no source text in storage):
Bachchan (PD 2064), Mahadevi Verma (PD 2048), Dinkar (PD 2035), Pant (PD 2038),
Agyeya (PD 2048), Nagarjun (PD 2059), Bhavani Prasad Mishra (PD 2046),
Mohan Rakesh (PD 2033), Shekhar Joshi (PD 2083), Yatindra Mishra (living),
Kanhaiyalal Mishra Prabhakar (PD 2056), Jagdish Chandra Mathur (PD 2039).

---

## Five Hindi-specific deltas

### Delta 1 — Bhaavarth gating (a hard binary gate)

Bhaavarth (line-by-line poem explanation) is the most legally dangerous Hindi
pedagogy move. It is the exact *Blackwood v. Parasuraman* fact pattern applied
to Hindi: paraphrasing prescribed literary works for students = infringement.

**Hard gate before any bhaavarth emission:**

```python
def bhaavarth_eligibility(poem_author):
    """
    Returns: PERMIT_FULL | FORBID_USE_THEMATIC | FORBID_FLAG_FOR_REVIEW
    """
    current_year = 2026  # update at boundary
    if poem_author.death_year is None:
        return "FORBID_FLAG_FOR_REVIEW"
    if poem_author.death_year + 60 < current_year:
        # Economic copyright lapsed; bhaavarth permitted but §57 still applies
        return "PERMIT_FULL"  # always paired with §57 guard
    # Author still in copyright
    return "FORBID_USE_THEMATIC"
```

The PD whitelist (May 2026 snapshot):
- Pre-1965 deaths: Kabir, Tulsi, Sur, Mira, Raidas, Bharatendu, M.P. Dwivedi,
  Premchand, J.P. Prasad, Subhadra Kumari Chauhan, Lalleshwari, Raskhan
- Newly entered: **Nirala (PD 2022), Sankrityayan (PD 2024), Gupt (PD 2025)**

The blacklist (FORBID_USE_THEMATIC — only abstract analysis, no bhaavarth):
- Pant (PD 2038), Dinkar (PD 2035), Mahadevi (PD 2048), Agyeya (PD 2048),
  Nagarjun (PD 2059), Bachchan (PD 2064), Bhavani Prasad Mishra (PD 2046),
  Bhushan Mishra Prabhakar (PD 2056), Mohan Rakesh (PD 2033), Mathur (PD 2039)

For blacklist authors, Agent 5 produces a **substitute analysis schema**:
- contextual_framing (80-120 words)
- abstract theme list
- craft observations (chhand tag, alankar, voice, structure note)
- ≤15 शब्दार्थ entries (dictionary form, NO example sentences using poem syntax)
- HOTS questions about technique/period/comparison
- Total length ≤400 Hindi words
- N-gram overlap with known-poem corpus ≥6-token match → REJECT

See `spec/bhaavarth_eligibility/gate_logic.md` for the full decision logic.

### Delta 2 — §57 moral-rights guard (perpetual)

Even for PD poets, §57 of the Copyright Act (as amended 2012) gives:
- **Paternity right** (right to be identified)
- **Integrity right** (right against distortion / mutilation / derogatory action)

These are **perpetual** and survive PD. So even though Kabir is PD, "humorous
Kabir" violates §57. Per *Amar Nath Sehgal v. UOI* (Del HC 2005).

**Forbidden distortions** (this list is enforced by Agent 7 as a hard regex/LLM check):

| Author class | Forbidden |
|---|---|
| Kabir, Raidas | Humorous tone; modernised idiom; secularised content erasing devotional/Bhakti context; sectarian re-framing; mockery of devotional content |
| Tulsi | Modernised as casual idiom; desacralised Tulsi (removing Ram-bhakti centre); politicised re-framing |
| Mira | Secularised Mira erasing Krishna devotion; "feminist Mira" projection that erases the religious-mystical dimension (interpretation OK; projection that erases NOT OK) |
| Sur | Modernised; bhakti context stripped |
| Premchand | Anachronistic political re-framing; cleaned-up Premchand erasing the unflinching realism |
| Nirala | "Easy-Nirala" smoothing of deliberate roughness; metrical cleanup that erases the poet's deliberate mukt-chhand experiments |
| Gupt | Sectarian re-framing of Saaket / Yashodhara |
| ALL | Fabricated quotation; meaning-inverting truncation; register substitution; mockery |

See `spec/moral_rights_guard/forbidden_distortions.md` for the full enumeration.

### Delta 3 — Devanagari typography pipeline

English has no font politics. Hindi has font politics that block production.

**Approved fonts (SIL OFL 1.1 verified):**
- Noto Sans Devanagari (primary UI/body, 9 weights + variable axes)
- Noto Serif Devanagari (long-form PDFs)
- Mukta (alternate body, by Ek Type, OFL)
- Tiro Devanagari Hindi (literary/poetry/bhaavarth — Murty Classical Library;
  the only OFL Devanagari italic available)
- Hind (UI controls)
- Yatra One (display only; railway-signage-inspired, OFL)

**Forbidden fonts (HARD BLOCK on ingest):**
- **Mangal** (Microsoft EULA prohibits self-hosting / web-conversion / embedding)
- **Kruti Dev** (proprietary AND non-Unicode glyph-to-ASCII mapping that breaks
  search, indexing, ML, and screen-readers)
- **Chanakya** (proprietary)
- **Walkman-Chanakya** (proprietary)
- Any other proprietary Devanagari font without explicit OFL/CC licence

**Ingest rule:** any input file with code-point histogram primarily in U+0020–U+007E
that is "supposed" to be Hindi is FLAGGED as legacy-encoded → run through
Indic NLP / AKSHARAMUKHA converter → reject if conversion confidence <0.95.

**NFC normalization** mandatory at three boundaries:
1. Ingest (Agent 1 normalizes all text to Unicode NFC before any processing)
2. Pre-Agent-5 (literary_spec.json strings are NFC-normalized before context window)
3. Pre-render (output passes through NFC normalizer before file write)

**Conjunct test fixture covers:** क्ष, त्र, ज्ञ, श्र, द्ध, द्व, ट्ट, क्क, घ्न, द्य, ह्म,
र्म, र्क + ZWJ/ZWNJ behavior + nukta forms (क़, ज़, ड़, फ़) + chandrabindu vs
anusvara minimal pairs (हंस vs हँस — distinct meanings).

**Mātrā alignment edge cases** documented in `spec/typography/edge_cases.md`:
- ि (i-matra) logical-vs-visual order
- reph (र्) hook collision
- pre-base + reph combo
- below-base descenders
- tall-conjunct PDF clipping

**Print spec:**
- Body: 11pt (Cl 5-6: 12pt; Cl 9-10: 10.5pt)
- Line-height: 1.7× minimum
- Tracking: 0
- OpenType features REQUIRED: `akhn rphf blwf half pstf vatu cjct init pres abvs blws psts haln kern mark mkmk`
- HarfBuzz ≥4.0
- Never letter-space (breaks शिरोरेखा / the connecting headstroke)

See `spec/typography/devanagari_pipeline.md` for the full spec.

### Delta 4 — Translation discipline (NEVER translate from English)

**Hard rule:** NEVER translate Reasonify English chunks to Hindi or vice versa.
ALWAYS generate independently from the same Layer-1 spec via Agent 5-HIN.

**Why:** Translation is a §14(a)(v) restricted right. The output of an English-to-Hindi
translation is a derivative work of the English Reasonify chunk. While we own the
English chunk's copyright, the translation creates a separately-managed derivative
that complicates IP. Independent generation from the same Layer-1 spec produces two
INDEPENDENT works that share no derivative relationship.

**Architectural enforcement:**
1. Separate isolated processes (different containers, different LLM context windows)
2. Agent 5-HIN's prompt is in Hindi with Hindi-only exemplars
3. Static analyzer forbids `import` of `googletrans / deep_translator /
   transformers.MarianMTModel` in Hindi-generation service
4. Compliance Auditor runs translation-detection thresholds:
   - Semantic similarity (LaBSE cosine) MUST be ≥0.78 (else SEMANTIC_DRIFT flag —
     Hindi and English should be teaching the same concepts)
   - Structural correspondence MUST FAIL — `sentence_count_ratio ≤ 0.92` AND
     `paragraph_structure_match` AND `sentence_alignment_ratio ≤ 0.60`
   - If all three structural-correspondence checks BREACH the upper threshold
     (i.e., Hindi reads like a translation of English) → TRANSLATION_SUSPECTED →
     REJECT and regenerate Hindi from spec

Operational summary: structural-correspondence <50% required; semantic-similarity
~80% expected.

See `spec/translation_discipline/parallel_generation.md` for the full enforcement
pipeline.

### Delta 5 — Hindi Voice Document (V1)

Hindi voice is a fundamentally different design than English voice. Hindi readers
have inherited centuries of *bhumika* (introductory commentary) tradition —
Namvar Singh, Ramvilas Sharma, Nirmala Jain, Hazari Prasad Dwivedi. This is the
target register, NOT the rote textbook voice of Saraswati / Vidya Mandir guides.

**10 voice traits** (operationalised in `spec/voice/hindi_voice_v1.md`):

1. **स्पष्टता** (clarity) — max 2 nested clauses; one main idea per sentence
2. **गर्मजोशी** (warmth) — आप-form throughout instructional voice; never scolding
3. **तटस्थ रजिस्टर** — neither hyper-Sanskritic nor hyper-Persianised; educated
   North Indian conversational-formal middle
4. **बातचीत-औपचारिक संतुलन** — conversational structure, formal register
5. **भारतीय संदर्भ से उदाहरण** — ₹ not $; मीरा/ज़ोया not John/Mary
6. **छात्र को सीधा संबोधन** — आप only in instructional voice; तू/तुम only in
   quoted dialogue
7. **NCERT signature avoidance** — banned phrases (see fingerprint catalog)
8. **Anti-textbook formality** — no "अतः सिद्ध हुआ" / "महान कवि" / "अत्यंत महत्वपूर्ण"
9. **Narrative momentum** — even expository prose has forward motion
10. **Age-graded vocabulary** — see grade-mix below

**Vocabulary mix per grade:**
| Grade | तद्भव/everyday | तत्सम familiar | Urdu-Persian everyday |
|---|---|---|---|
| Cl 5-6 | 70% | 20% | 10% |
| Cl 7-8 | 50% | 35% | 15% |
| Cl 9-10 | 40% | 40% | 20% |

**Sentence length** (mean / cap):
| Grade | Mean | Cap |
|---|---|---|
| Cl 5-6 | 8-12 | 18 |
| Cl 7-8 | 10-15 | 22 |
| Cl 9-10 | 12-20 | 28 |

**Voice balance:** 70% active / 20% imperative / 10% passive (specific banned
passive constructions enumerated in voice doc).

**Cultural register:** आप-form throughout; names with ≥30% non-Hindu-coded +
≥40% female-coded + ≥20% gender-neutral roles.

**70 IN/OUT exemplar pairs** delivered in V1.0; 30 more pending in V1.1.

---

## Hindi-specific agents (additions to the 8 from English)

The 8-agent template is preserved. Two Hindi-specific add-ons:

### Agent 5b — Bhaavarth Generator (Hindi only, PD mode for poetry only)

Invoked AFTER Agent 5 when:
- chapter_type == "poetry"
- mode == PD
- author in PD whitelist (per bhaavarth_eligibility gate)
- §57 guard passes

Produces a 4-layer bhaavarth structure for each verse:
1. **शब्दार्थ** (word meanings, dictionary form)
2. **अन्वय** (grammatical re-ordering for clarity)
3. **भावार्थ** (interpretive meaning, the actual line-by-line explanation)
4. **विशेष** (craft observations: chhand, alankar, ras, deliberate choices)

Output appended to Prose Chapter Chunk under section 4 (`craft_analysis`) as
sub-section 4a.

For in-copyright poetry, Agent 5b is NEVER invoked. Pipeline halts with
mode=IN_COPYRIGHT; abstract theme/craft analysis only.

### Devanagari Typography Validator (gate before publish)

Runs as part of Agent 7. Checks:
- Output text is valid NFC-normalized Devanagari
- All conjuncts render correctly (no broken halant + consonant sequences)
- ZWJ/ZWNJ used only where appropriate
- Mātrā ordering is correct
- No legacy-encoded Devanagari (Mangal/Kruti Dev artifact bytes)
- No mixed-script bleed (Latin Roman in body text where Devanagari expected)

Implemented in `tools/devanagari/validator.py`.

---

## Hindi n-gram cascade — tokenization deltas

Stages 1-5 of Agent 7 are the same as English, but Stage 1 (n-gram) needs
Hindi-specific tokenization.

**Pipeline:** Indic NLP Library (anoopkunchukuttan / AI4Bharat) →
`IndicNormalizerFactory` with `remove_nuktas=True` → anusvara/chandrabindu
canonicalization (collapse नँ→नं only when followed by consonant) → ZWJ/ZWNJ
removal where invisible → mātrā position correction → `indic_tokenize.trivial_tokenize(lang="hi")`.

**Edge case fixtures** (test inputs the tokenizer must handle correctly):
- मॉल vs माल — distinct (oblique-vowel preserved)
- तब़ vs तब — identical post-strip (nukta on त doesn't change canonical token)
- क्‍ष vs क्ष — identical post-ZWJ-collapse
- नं vs नँ before त — identical (anusvara-chandrabindu before consonant collapses)
- माँ vs मां — distinct (chandrabindu over vowel preserved as semantically meaningful)

Stricter threshold: 5-gram hard-block for in-copyright Hindi (vs English's
8-gram in some cases). Hindi literary phrases are dense — fewer grams encode
more.

---

## File map (Hindi-specific extensions)

```
hindi/
├── (everything from english/ structure)
├── spec/
│   ├── bhaavarth_eligibility/      gate_logic.md, whitelist.json, blacklist.json
│   ├── moral_rights_guard/         forbidden_distortions.md, distortion_detector_prompts.md
│   ├── typography/                 devanagari_pipeline.md, edge_cases.md, font_licences.md
│   ├── vyakaran/                   H.VYAKARAN strand rules (32 rules)
│   ├── translation_discipline/     parallel_generation.md, detector_thresholds.md
│   └── voice/                      hindi_voice_v1.md (10 traits + 70 exemplars + 30 banned phrases)
├── tools/
│   ├── bhaavarth_gate/             gate.py + tests
│   ├── moral_rights/               distortion_check.py + LLM judge prompt
│   ├── devanagari/                 validator.py + nfc.py + edge_case_tests.py
│   └── translation_check/          parallel_check.py
└── .claude/agents/
    ├── (8 standard from english/)
    ├── 05b_bhaavarth_generator.md   Hindi-only, PD-only
    └── 09_devanagari_validator.md   integrates with Agent 7
```

See `EXECUTION_PLAYBOOK.md` for the actual command sequence.
