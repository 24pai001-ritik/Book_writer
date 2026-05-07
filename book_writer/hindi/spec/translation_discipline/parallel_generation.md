# Translation Discipline — Parallel Generation, Not Translation

> **Status:** V1.0 May 2026.
>
> **Audience:** Agent 5 (Hindi), Agent 7 (Hindi auditor — Delta 6),
> orchestrator, ops team running parallel English/Hindi production.
>
> **The rule:** Hindi chunks are generated **independently from the same
> Layer-1 concept spec**, NEVER translated from English chunks.

---

## Why this is non-negotiable

### 1. Translation is a §14(a)(v) derivative right

Indian Copyright Act §14(a)(v) reserves the translation right to the
copyright holder. Translation of a copyrighted work, even to a different
language, is reproduction.

If Reasonify translates an English chunk to Hindi, three problems arise:

a) The English chunk is Reasonify's, so we own translation rights to
   it — that's not the issue.
b) But the English chunk's *spec ancestry* traces to NCERT. The
   Hindi-translated chunk would inherit any residual NCERT
   structural fingerprints from the English chunk. This compounds
   any latent infringement.
c) NCERT's own ePathshala terms explicitly forbid translating NCERT
   material. While our chunks aren't NCERT, a court hearing
   "Hindi chunk is a translation of English chunk which was clean-roomed
   from NCERT" finds the chain too short. The clean-room story works
   only if Hindi authors had no English chunk in their context.

### 2. Translation produces structural correspondence

A translated text aligns 1-to-1 with its source at sentence and
paragraph boundaries. An independently-generated Hindi chunk does not.
The independence is the audit signal.

### 3. Translation degrades voice

The English voice (Reasonify English V1.0) and Hindi voice (Reasonify
Hindi V1.0 — bhumika tradition) are different products. Translation
gives you bad English voice in Hindi clothing. Independent generation
gives you authentic Hindi voice rooted in the bhumika tradition.

---

## The pipeline rule

### Agent 2 (Spec Extractor) is language-neutral

`literary_spec.json` is the same artefact regardless of which language's
chunk will be generated next. Themes, craft, character functions,
period, comparators — all are pedagogically and conceptually
language-agnostic.

The spec is concept-language: it may use English keys
(`themes`, `narrative_voice`) but the *content* (theme names,
craft observations) can be in either English or Hindi or both. By
convention: keys in English (for tooling), values in the language
of the chapter being spec'd. For NCERT Hindi chapters, values are
in Hindi.

**Implication:** Agent 2 is invoked once per chapter, regardless of
how many language outputs follow.

### Agent 5 (Author) — invoked per language

For an English NCERT chapter:
- Agent 2 emits `literary_spec.json` (values primarily in English)
- Agent 5 (English) generates `chapter_draft_en.json`
- That's the chapter.

For a Hindi NCERT chapter:
- Agent 2 emits `literary_spec.json` (values primarily in Hindi)
- Agent 5 (Hindi) generates `chapter_draft_hi.json`
- That's the chapter.

For chapters that exist in both languages (e.g., conceptually parallel
chapters across NCERT English and Hindi textbooks):
- Spec is generated TWICE — once for each chapter
- Each generates its own chunk independently
- The two chunks are NOT comparable at sentence level
- They are comparable at concept level (same themes, similar craft
  observations, etc.)

### Agent 5 (Hindi) input forbidden list

The Hindi Agent 5's context window MUST NOT include:
- Any Reasonify English chunk
- Any English text from the same author
- Any English NCERT chapter
- Any English Wikipedia entry on the chapter or author
- Any English Reasonify voice doc

The Hindi Agent 5's context window MAY include:
- The `literary_spec.json` (Hindi values)
- The Hindi voice doc (`spec/voice/hindi_voice_v1.md`)
- The Hindi PD source text (PD mode only)
- Hindi-language scholarly comparators (acceptable: bhumika-tradition
  prefaces, Hindi literary criticism)
- General Hindi-language world knowledge (acceptable training-data
  echoes; not searched-for)

The orchestrator (`runtime/orchestrator/run_chapter.py`) enforces this
by constructing Agent 5's context from a fixed allow-list of files.
Anything outside the allow-list = reject.

---

## Agent 7 Delta 6 — Translation-suspect detection

When both English and Hindi chunks for the "same" chapter exist (e.g.,
both reference NCERT Class 7 chapter X, even if they're independent
chapters in their own textbooks):

```python
from sentence_transformers import SentenceTransformer
labse = SentenceTransformer("sentence-transformers/LaBSE")

def translation_suspect_check(en_chunk: dict, hi_chunk: dict) -> Verdict:
    """
    Detects whether the Hindi chunk reads like a translation of the English chunk.

    Properties of a translated chunk:
    - HIGH semantic similarity (LaBSE cosine ≥0.85): the same meaning is
      expressed in both languages
    - HIGH structural correspondence: paragraphs, sentences align 1-to-1

    Properties of an independently-generated chunk:
    - HIGH semantic similarity (LaBSE cosine ≥0.78, ≤0.95): same concepts,
      similar themes, but expressed differently
    - LOW structural correspondence (sentence alignment ≤0.60): the writers
      organised their argument differently

    Pass = (semantic similarity in [0.78, 0.95]) AND (structural correspondence ≤0.60)
    Fail = either (semantic ≥0.95) OR (structural >0.60)
    """

    # Semantic similarity per section
    sec_pairs = [
        (en_chunk["thematic_interpretation"], hi_chunk["thematic_interpretation"]),
        (en_chunk["craft_analysis"], hi_chunk["craft_analysis"]),
        # ... etc.
    ]
    semantic_scores = [labse_cosine(en, hi) for en, hi in sec_pairs]
    semantic_mean = mean(semantic_scores)

    if semantic_mean < 0.78:
        return Fail("Hindi chunk does not match English chunk concepts; verify same chapter")
    if semantic_mean > 0.95:
        return Fail("Hindi chunk reads like translation of English chunk")

    # Structural correspondence
    para_alignment = paragraph_alignment_score(en_chunk, hi_chunk)
    sentence_alignment = sentence_alignment_score(en_chunk, hi_chunk)

    if para_alignment > 0.70:
        return Fail("Paragraphs align 1-to-1 = translation suspected")
    if sentence_alignment > 0.60:
        return Fail("Sentences align too closely = translation suspected")

    return Pass()
```

Implementation in `tools/translation_check/parallel_check.py`.

### What "FAIL" means operationally

If translation-suspect detection FAILs:
- The Hindi chunk is rejected.
- Generate a fresh Hindi chunk from spec, with the orchestrator
  guaranteeing the English chunk is NOT in context.
- Investigate: how did the English chunk leak into Hindi Agent 5's
  context? Likely orchestrator bug or shared session state. Fix.

---

## Edge cases

### Same author, same work, both languages

E.g., Tagore's "Vocation" (NCERT Cl 5 Santoor English; Tagore is also
in Hindi NCERT in different chapters).

If a Hindi NCERT chapter and an English NCERT chapter both treat the
same author/work:
- Each gets its own `literary_spec.json` (drawn from its own NCERT
  chapter)
- Each gets its own Agent 5 generation
- Translation-suspect check still runs (English and Hindi chunks
  about the same work *will* have higher semantic similarity than
  unrelated chapters; tune the upper threshold to 0.92 in this case)

### Hindi chapter that quotes English-language source (rare but happens)

Some Hindi NCERT chapters reference English texts. Reasonify Hindi chunk
treats these as it would any source: cite, don't paraphrase, keep
quotes ≤25 words.

### English chapter that quotes Hindi/Sanskrit source

E.g., an English NCERT chapter on Premchand or Tagore in translation.
The English Reasonify chunk:
- Treats the translation as a separate copyrighted work (Garnett's
  Tagore is PD; modern Tagore translations are not)
- Verifies translator copyright separately
- See `english/spec/pd_manifest/` for English-language PD source list

---

## Operational checklist (per chapter)

Before generating a Hindi chunk:
- [ ] Verify the corresponding English chunk (if any exists) is NOT in
      Agent 5's allowed context list
- [ ] Verify the orchestrator's chinese-wall verifier
      (`tools/chinese_wall/verifier.py`) confirms English chunk hash is
      not in Agent 5's context-window hash chain
- [ ] Generate Hindi chunk from spec
- [ ] Run translation-suspect check (if English chunk exists)
- [ ] If FAIL → investigate and regenerate

---

## NCERT translation-forbidden notice

ePathshala terms explicitly forbid:
- Translating NCERT chapters from English to Hindi or vice versa
- Translating any NCERT material to other Indian languages
- Translating to non-Indian languages
- Distributing translated NCERT material commercially

This is a binding contractual restriction on NCERT users. While
Reasonify chunks are not NCERT material, the ePathshala notice is
relevant because:
- It reinforces that "translation" is legally meaningful for NCERT
  material specifically
- It eliminates any ambiguity that "we just translated" is a defense
- It supports the architectural choice (independent generation) as
  the only NCERT-respectful path
