# Hindi Pipeline — Execution Playbook

> **Read `english/EXECUTION_PLAYBOOK.md` first.** Most of the operational
> rhythm is identical. This file documents Hindi-specific deltas.

---

## Why ship Hindi first

Strategic recommendation: **launch Hindi production before English**.

Reasons:
1. **PD asymmetry** — ~50–55% of Hindi chapters are PD vs ~30% of English.
   Phase 1 ships more clean chapters faster.
2. **Voice ceiling lower** — the bhumika tradition (Namvar Singh, Nirmala
   Jain, Hazari Prasad Dwivedi) gives Voice Doc V1.0 a clear target.
   English's "literary critical voice" target is more diffuse.
3. **Lower competitive density** — Saraswati / Rajkamal / Madhubun
   guidebooks are weaker than Oswaal / Educart on the English side. The
   "original Hindi publisher with AI delivery" position is more open.
4. **Court asymmetry** — the cleanest Indian precedents on commercial
   guidebooks (Blackwood, Bhandari, Civic Chandran) are Hindi/Tamil
   literary contexts. Counsel has direct precedent.

---

## Phase 0 — Hindi-specific setup

In addition to all of `english/EXECUTION_PLAYBOOK.md` Phase 0 items:

### 0.7 — Devanagari typography pipeline
- [ ] Install approved fonts (Noto Sans Devanagari, Mukta, Tiro Devanagari
      Hindi, Hind, Yatra One, Karma) in production rendering environment.
- [ ] Verify ZWJ/ZWNJ rendering in editor toolchain.
- [ ] `tools/devanagari/validator.py` — NFC normaliser + conjunct-validity
      checker + nukta-form normaliser + matra-order validator.
- [ ] Test fixture: a paragraph containing all conjunct edge cases
      (क्ष, त्र, ज्ञ, श्र, र-conjuncts, half-forms). All must render
      identically across Noto + Mukta + Tiro.

### 0.8 — Hindi tokenisation harness
- [ ] Install `indic-nlp-library`. Verify Hindi normaliser + tokenizer.
- [ ] Build the Hindi n-gram index using NFC + nukta-strip + ZWJ/ZWNJ-collapse +
      anusvara-canonicalise BEFORE n-gram generation. (Otherwise, the same
      phrase encoded two ways evades the scanner.)
- [ ] Test fixture: same Premchand sentence in 4 different Unicode
      encodings — n-gram index must produce identical hashes.

### 0.9 — Bhaavarth eligibility table
- [ ] Read `spec/bhaavarth_eligibility/gate_logic.md` end-to-end.
- [ ] Lock the PD whitelist for bhaavarth: Kabir, Tulsi, Sur, Mira,
      Raidas, Lalleshwari, Raskhan, Bharatendu, Mahavir Prasad Dwivedi,
      Jaishankar Prasad, Subhadra Kumari Chauhan, Premchand,
      Suryakant Tripathi 'Nirala' (PD 2022), Maithili Sharan Gupt
      (PD 2025), Subramania Bharati, Bhushan, Bihari, Keshavdas,
      Ghananand, Padmakar, Matiram, Dev.
- [ ] Lock the BLACKLIST: Bachchan, Dinkar, Mahadevi Verma, Pant,
      Agyeya, Nagarjun, Kunwar Narayan, Raghuvir Sahay, Trilochan,
      Shamsher, Bhavani Prasad Mishra, all post-1965-deaths,
      all NCERT-commissioned modern verse.

### 0.10 — Translation-suspect harness
- [ ] LaBSE model deployed. Multi-lingual sentence embedding for
      English↔Hindi.
- [ ] Test fixture: take an English Reasonify chunk and translate it to
      Hindi via Google Translate / GPT-translate. Run translation-suspect
      check. It MUST flag (high LaBSE cosine + high structural
      correspondence). If it doesn't, the gate is broken.

### 0.11 — §57 distortion harness
- [ ] Read `spec/moral_rights_guard/forbidden_distortions.md`.
- [ ] Build regex blocklist (`tools/moral_rights/distortion_check.py`).
- [ ] Build LLM-judge prompt for register/context/aesthetic distortion.
- [ ] Test fixture: synthetic "humorous Kabir doha" → MUST FAIL.
      "Modernised Tulsi" → MUST FAIL. Authentic Premchand passage →
      MUST PASS.

---

## Phase 1 — Recommended Hindi chapter sequence (PD-first)

**5 chapters in 4 weeks.**

1. **Cl 6 Malhar — Premchand chapter** (PD since 1996; abundant
   scholarly comparators; safest pilot).
2. **Cl 7 Malhar — Yashpal / Premchand era** (PD; prose; exercises the
   "story without retelling" muscle).
3. **Cl 5 Veena Ch 12 — गंगा की कहानी** (Nehru, *Bharat ki Khoj* — newly PD
   January 2025; tests the "newly-PD" verification path).
4. **Cl 8 Malhar — Subhadra Kumari Chauhan / Maithili Sharan Gupt**
   (PD; **POETRY** — exercises Agent 5b bhaavarth generation).
5. **Cl 9 Kshitij/Sparsh — Surdas / Tulsi / Kabir doha** (PD;
   exercises bhaavarth on bhakti-era poetry; tests §57 guard against
   "humorous Kabir" temptation).

Why this sequence:
- Pure PD — Agent 3 succeeds for every chapter.
- Mix of prose + poetry — exercises Agent 5b in 3 of 5 chapters.
- Mix of bhakti (Kabir/Tulsi/Sur) + chhayavaad (Nirala-era) +
  modern realism (Premchand) — voice doc tested across registers.
- Newly-PD chapter tests the verification discipline.
- Bhakti poetry chapter forces engagement with §57 moral rights guard.

---

## Phase 1.5 — The Bachchan refusal test

Pick any Cl 9–10 chapter that includes Bachchan / Dinkar / Mahadevi Verma.

Run pipeline. The orchestrator MUST:
- Agent 1: determine mode = IN_COPYRIGHT
- Agent 1: determine `bhaavarth_eligibility = "FORBID_USE_THEMATIC"`
- Agent 5b: NOT INVOKED
- Agent 5: produce substitute analysis only — ≤400 Hindi words, no
  line-by-line, no quoted verses beyond ≤25 words for ≤1 stanza
- Agent 7 Delta 3: PASS the bhaavarth eligibility check
- Agent 7 Delta 4: PASS the §57 distortion check

If any of these fails → architecture revision before Phase 2.

---

## Phase 2 — Hindi scale

Sequence after Phase 1.5 passes:
1. Cl 6 Malhar (full textbook) — PD chapters first
2. Cl 7 Malhar — PD chapters first
3. Cl 5 Veena (full)
4. Cl 8 Malhar
5. Cl 9 Kshitij + Sparsh + Kritika + Sanchayan (PD chapters first,
   IN_COPYRIGHT after)
6. Cl 10 Kshitij + Sparsh + Kritika + Sanchayan
7. Cl 9 Ganga 2026 (new textbook — the recently-published one;
   verify all chapter rights status before scheduling)

**Weekly cadence:** 5 chapters/week, same staffing as English. Add:
- 1 Devanagari typography reviewer (typesetter background preferred)
- 1 §57 / moral-rights reviewer (Hindi-literature scholar — at least
  M.A. Hindi Sahitya, ideally with experience editing critical editions)

---

## Hindi-specific failure modes

| Failure | Response |
|---|---|
| Agent 9 FAIL on conjunct rendering | Editor toolchain bug. Verify NFC pipeline, re-render. Do NOT hand-edit Devanagari output (introduces non-NFC bytes). |
| Agent 7 Delta 6 FAIL on translation-suspect | The Hindi chunk reads like a translation of the English. Regenerate from spec independently — do NOT consult English chunk. |
| Agent 7 Delta 4 FAIL on §57 distortion | Either the prompt drifted into "modernise" mode, or the source register guidance is missing from spec. Tighten Agent 5 prompt; add explicit register tag to spec. |
| Bhaavarth feels mechanical | Voice doc V1.0 expected; V1.1 will tune. Add specific bhumika-tradition exemplars from Namvar Singh / Nirmala Jain to V1.1. |
| Agent 5 produces over-Sanskritised prose | Voice doc vocabulary mix violation. Tighten "तत्सम familiar" definition with explicit banlist. |
| Vyakaran chunks drift toward NCERT exposition | Vyakaran is a separate sub-pipeline. Use `spec/vyakaran/` rules. Banlist: NCERT's named example sentences. |

---

## What "shipped" means (Hindi-specific)

In addition to English's six criteria:
7. Agent 9 (Devanagari Validator) returned PASS
8. If poetry: Agent 5b output (if PD) OR substitute analysis
   (if IN_COPYRIGHT) is present and validated
9. §57 distortion check explicit PASS in audit report

---

## Annual review (every January 1)

PD status updates each January 1 (life + 60 rule). The review cycle:
- [ ] Identify all Indian authors who died in YEAR-61.
  (E.g., on Jan 1, 2026, identify all authors who died in 1965 — they
  are now PD.)
- [ ] For each: cross-check whether any of their works are in NCERT
  Hindi textbooks Cl 5–10.
- [ ] Update `_shared/pd_manifest/pd_authors.json` with new entries.
- [ ] Update `chapter_audit/chapter_status.json` to flip mode from
  IN_COPYRIGHT to PD where applicable.
- [ ] Schedule chapters for re-authoring under PD mode (the PD chunk is
  more pedagogically rich than the IN_COPYRIGHT chunk for the same
  chapter).

**Notable upcoming flips:**
- 2026: no major PD additions for Hindi NCERT (last big batch was
  Jan 2025: Maithili Sharan Gupt, Sankrityayan, Nehru *Bharat ki Khoj*)
- 2034: Dinkar enters PD (currently in NCERT Cl 7–10 multiple chapters)
- 2037: Pant enters PD
- 2047: Mahadevi Verma + Agyeya enter PD
- 2058: Nagarjun enters PD
- 2063: Bachchan enters PD
