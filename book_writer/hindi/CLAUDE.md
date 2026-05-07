# Reasonify Hindi Pipeline — Operator Briefing

> **You are operating the Reasonify Hindi literary pipeline.** Read this file
> first, every run.
>
> **Read `english/CLAUDE.md` first if you haven't.** This file documents
> Hindi-specific deltas only. The wall, the modes, the banner, the forbidden
> patterns, the provenance discipline are identical.

## Why Hindi is different (and why we should ship it first)

**The PD asymmetry.** ~50–55% of NCERT Hindi chapters across Classes 5–10 are
public domain (Premchand 1936, Nirala 2022, Maithili Sharan Gupt 2025, Kabir,
Tulsi, Sur, Mira, Bharatendu, Prasad, Subhadra Kumari Chauhan 2008, Nehru
*Bharat ki Khoj* 2025, etc.). English has ~30%.

This means Hindi can ship higher PD-density chapters first, building a clean
Phase-1 corpus while in-copyright English chapters wait for the IN_COPYRIGHT
authoring track to mature.

**See:** `_shared/pd_manifest/pd_authors.json` for the verified list with
death years and approved PD source URLs.

## Hindi-specific non-negotiables

### H1 — Bhaavarth is gated

Hindi has a unique pedagogical form: **bhaavarth** (line-by-line poem
explanation, often with paraphrase + paraphrase-of-paraphrase). For
in-copyright poems, bhaavarth is the *Blackwood* fact pattern in pure
form — line-by-line paraphrase = adaptation under §2(a)(v).

Therefore:
- **PD poems (Kabir, Tulsi, Mira, Premchand-era, Nirala, Gupt, Bharati,
  Bhushan, Bihari, etc.)**: bhaavarth allowed. Use Agent 5b
  (Bhaavarth Generator) AFTER Agent 5. Layer structure: शब्दार्थ /
  अन्वय / भावार्थ / विशेष.
- **In-copyright poems (Bachchan, Dinkar, Mahadevi Verma, Pant, Agyeya,
  Nagarjun, all post-1965-deaths)**: bhaavarth FORBIDDEN. Use the
  substitute analysis schema: ≤400 Hindi words, theme + craft +
  comparator only. NO line-by-line treatment. NO quoted verses
  beyond ≤25 words for ≤1 stanza.

The gate is a hard binary at Agent 1 (mode determination) and re-checked
at Agent 7 (auditor). See:
- `spec/bhaavarth_eligibility/gate_logic.md`
- `.claude/agents/05b_bhaavarth_generator.md`
- `.claude/agents/07_literary_compliance_auditor.md` (Delta 3)

### H2 — §57 moral rights are perpetual

Section 57 (paternity + integrity) **survives copyright expiry** and
binds even PD use. This means:

- ❌ "Humorous Kabir" / "मजेदार कबीर" / "कबीर की चुटकी" — distortion of register
- ❌ "Modernised Tulsi" stripped of devotional context
- ❌ "Secularised Mira" with Krishna devotion erased
- ❌ "Cleaned-up Premchand" smoothing the deliberate roughness of dalit-peasant speech
- ❌ "Easy Nirala" smoothing mukt-chhand into measured verse
- ❌ Sectarian re-framing of Gupt's Saaket / Yashodhara
- ❌ Any meaning-inverting truncation, fabricated quotation, anachronistic
  political re-framing

See: `spec/moral_rights_guard/forbidden_distortions.md`. Agent 5 must
check `literary_spec.moral_rights_critical` and apply the forbidden-
distortion list. Agent 7 runs regex + LLM-judge re-check.

### H3 — Translation discipline (NEVER translate)

Hindi chunks MUST be generated **independently** from the same Layer-1
concept spec — never from the English chunk's prose. Translation is a
§14(a)(v) derivative right; ePathshala explicitly forbids translating
NCERT.

The pipeline guards this:
- Agent 5 (Hindi) input: `literary_spec.json` + Hindi voice doc only.
- The English `chapter_draft.json` is NEVER in Agent 5 (Hindi)'s
  context window. Verified by `tools/chinese_wall/verifier.py`.
- Agent 7 (Hindi) Delta 6 runs translation-suspect detection: LaBSE
  cosine ≥0.78 (concepts match) AND structural correspondence ≤0.60
  (sentences DON'T align 1-to-1) — both required.

See: `spec/translation_discipline/parallel_generation.md`.

### H4 — Devanagari typography

All output must be:
- Unicode NFC-normalised
- ZWJ/ZWNJ used correctly
- Conjuncts rendered through Unicode (halant + consonant), NEVER through
  legacy ASCII glyph encoding (Mangal, Kruti Dev, Chanakya — these are
  banned — they're font-file copyright issues AND they produce broken
  text on modern systems)

Approved fonts (SIL OFL, free for commercial use):
- Noto Sans Devanagari / Noto Serif Devanagari (Google + Adobe + SIL)
- Mukta (Ek Type, OFL)
- Tiro Devanagari Hindi (David Březina, OFL)
- Hind (Indian Type Foundry, OFL)
- Yatra One (Catharsis Fonts, OFL)
- Karma (Indian Type Foundry, OFL)

Banned fonts:
- Mangal (Microsoft, license-restricted)
- Kruti Dev (Modular InfoTech, legacy ASCII glyph hack)
- Chanakya (legacy ASCII)
- Any Marathi/Hindi shareware not under OFL or equivalent

See: `spec/typography/devanagari_pipeline.md`,
     `tools/devanagari/validator.py`, and
     `.claude/agents/09_devanagari_validator.md`.

### H5 — Cultural register

- Always **आप-form** in instructional voice. Reserve तू/तुम for quoted dialogue
  ONLY. NCERT slips into तुम in some chapters (especially Cl 5–6) — Reasonify
  does not.
- ≥30% non-Hindu-coded names in fresh examples (Aisha, Ali, Maria, Sebastián,
  David, Fatima)
- ≥40% female-coded names
- ≥20% gender-neutral role titles (शिक्षक not शिक्षिका, चिकित्सक not
  डॉक्टरनी, इंजीनियर unmarked) unless quoting an authentic role title

### H6 — Vocabulary mix per grade

| Grade | तद्भव/everyday | तत्सम familiar | Urdu-Persian everyday |
|---|---|---|---|
| Cl 5–6 | 70% | 20% | 10% |
| Cl 7–8 | 50% | 35% | 15% |
| Cl 9–10 | 40% | 40% | 20% |

Sentence length:
- Cl 5–6: mean 8–12, cap 18
- Cl 7–8: mean 10–15, cap 22
- Cl 9–10: mean 12–20, cap 28

Voice balance: 70% active / 20% imperative / 10% passive.

See: `spec/voice/hindi_voice_v1.md`.

## How to run a chapter

```bash
cd /path/to/book_writer/hindi
python runtime/orchestrator/run_chapter.py \
  --class 6 \
  --textbook Malhar \
  --chapter <n> \
  --ncert-pdf /path/to/NCERT_Malhar_Cl6_Ch<n>.pdf \
  --image-folder /path/to/malhar_cl6_ch<n>_images/ \
  --voice-doc spec/voice/hindi_voice_v1.md \
  --output runs/malhar_cl6_ch<n>_$(date +%Y%m%d_%H%M%S)/
```

The orchestrator runs the same 8-agent sequence as English, plus:
- Agent 5b (Bhaavarth Generator) — invoked AFTER Agent 5, only if
  `literary_spec.bhaavarth_eligibility == "PERMIT_FULL"`
- Agent 9 (Devanagari Validator) — runs in parallel with Agent 7;
  both must PASS for publication

## Recommended Phase-1 pilot

**Hindi Class 6 *Malhar* — Premchand chapter** (PD since 1996, full source
available, robust scholarly comparators, low risk profile).

OR: **Class 5 *Veena* Ch 12** (गंगा की कहानी by Nehru, *Bharat ki Khoj*
PD as of January 2025).

Either is a clean PD pilot that exercises the full pipeline including
Agent 3 (PD Source Fetcher) and Agent 5b. Don't pilot Bachchan, Dinkar,
Mahadevi Verma — those are IN_COPYRIGHT until the 2030s–2060s.

## Where Hindi-specific things live

```
hindi/
├── CLAUDE.md                          ← you are here
├── ARCHITECTURE.md                    ← Hindi deltas over English architecture
├── EXECUTION_PLAYBOOK.md
├── .claude/agents/
│   ├── 01_literary_ingestion.md
│   ├── 02_literary_spec_extractor.md
│   ├── 03_pd_source_fetcher.md
│   ├── 04_image_concept_mapper.md
│   ├── 05_clean_room_literary_author.md
│   ├── 05b_bhaavarth_generator.md          ← Hindi-only
│   ├── 06_comprehension_passage_generator.md
│   ├── 07_literary_compliance_auditor.md
│   ├── 08_ncert_book_mapper.md
│   └── 09_devanagari_validator.md          ← Hindi-only
├── spec/
│   ├── voice/hindi_voice_v1.md             ← critical
│   ├── bhaavarth_eligibility/              ← Hindi-only
│   ├── moral_rights_guard/                 ← Hindi-emphasis
│   ├── typography/                         ← Hindi-only (Devanagari)
│   ├── translation_discipline/             ← Hindi-only
│   ├── vyakaran/                           ← Hindi-only (grammar)
│   ├── fingerprints/                       ← NCERT Hindi fingerprint catalogue
│   ├── industry_comparison/                ← Hindi-side publishers (Saraswati, etc.)
│   └── ... (rest mirrors english/)
└── tools/
    ├── bhaavarth_gate/                     ← Hindi-only
    ├── moral_rights/                       ← Hindi-emphasis
    ├── devanagari/                         ← Hindi-only
    ├── translation_check/                  ← Hindi-only (LaBSE)
    └── ... (rest mirrors english/)
```

## When in doubt

1. **Read** `_shared/legal/legal_framework.md` first — legal reasoning is
   subject- and language-agnostic.
2. **Read** `english/CLAUDE.md` second — most decisions are the same.
3. **Apply** the test: *"If NCERT disappeared tomorrow, does this chunk
   stand alone?"*
4. For poetry specifically: *"Is this bhaavarth allowed for THIS author?"*
   Check `spec/bhaavarth_eligibility/gate_logic.md`. If no → substitute
   analysis only.
5. **Halt** and tag HUMAN_REVIEW. Better to delay than infringe.
