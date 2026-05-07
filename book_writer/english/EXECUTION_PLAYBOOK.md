# English Pipeline — Execution Playbook

> **What this is:** the day-to-day operational guide. CLAUDE.md tells you the
> standing orders; ARCHITECTURE.md tells you what each agent does; this file
> tells you **what to do, in what order, this week**.

---

## Phase 0 — Setup (before any chapter ships)

These are mechanical; no creative decisions. ~2 weeks one engineer.

### 0.1 — Counsel retainer
- [ ] Engage one of: Saikrishna Associates / Anand and Anand / Khaitan / Cyril
      Amarchand. Budget ₹15–40L for full pipeline review.
- [ ] Send them: `_shared/legal/legal_framework.md`, `english/ARCHITECTURE.md`,
      `english/CLAUDE.md`, the Prose Chapter Chunk schema, three sample
      chunks (one PD, one IN_COPYRIGHT, one BORDERLINE).
- [ ] Ask for: written opinion on (a) clean-room methodology defensibility,
      (b) IN_COPYRIGHT mode banner adequacy, (c) audit trail sufficiency.

### 0.2 — N-gram scanner build
- [ ] Build `tools/ngram/build_index.py` against air-gapped NCERT corpus
      (Classes 5–10 English textbooks: Santoor, Poorvi, Beehive/Moments
      legacy, First Flight 2026, Footprints 2026).
- [ ] Index stores **n-gram hashes only**, never source text. The index
      itself must not be a derivative store.
- [ ] Per-edition tagging: `ncert_edition` field on every n-gram entry.
- [ ] Test against Phase-0 known-leak fixture: the prior "Jahnavi" failure
      (Kamala Nair "The Day the River Spoke") — the scanner MUST flag.

### 0.3 — PD corpus seeding
- [ ] Fetch the 16 English PD authors from `_shared/pd_manifest/pd_authors.json`
      via Agent 3 (`tools/pd_sourcer/fetch_all.py`).
- [ ] SHA-256 hash + OpenTimestamps anchor each fetched file. Calendar
      submission (3 calendars) — verify all 3 confirm.
- [ ] Store in `pd_corpus/<author_slug>/<work_slug>/` with `provenance.json`.

### 0.4 — Voice doc V1.0 socialisation
- [ ] Read `spec/voice/english_voice_v1.md`. All 10 traits, all 100 in/out
      exemplars, all banned phrases.
- [ ] Have one editor + one writer + one teacher mark up the doc with
      questions. Resolve. Lock V1.0.

### 0.5 — Schema validation harness
- [ ] `tools/_common/schema_validator.py` — strict JSON-Schema validator
      for all 5 schemas (`prose-chunk-1.0`, `lit-spec-1.0`, `lit-ingest-1.0`,
      `lit-qbank-1.0`, `audit-report-1.0`).
- [ ] Wire into orchestrator. Any agent output failing schema validation
      = halt run, preserve outputs for inspection.

### 0.6 — Provenance pipeline
- [ ] `tools/provenance/init_ots.sh` — install OpenTimestamps client,
      verify Bitcoin calendar reachable.
- [ ] Weekly cron: hash all chunks shipped that week → submit to OTS →
      store proof in `runs/_archive/<week>/ots_proofs/`.
- [ ] Dry-run: anchor a test file, wait 24 hours, verify proof.

### 0.7 — Test fixture
- [ ] One known-good IN_COPYRIGHT chapter (suggest Cl 9 Beehive *The Sound
      of Music* — Evelyn Glennie / KSS Pillai, IN_COPYRIGHT).
- [ ] One known-good PD chapter (suggest Cl 5 Santoor Ch 9 Tagore "Vocation").
- [ ] Both run end-to-end through the pipeline. Both must PASS.

---

## Phase 1 — First production chapters (PD-first)

**Goal:** Ship 5 chapters in 4 weeks with the editorial team plateauing
to "minor polish" by chapter 5.

### Recommended Phase-1 chapter sequence (English)

1. **Cl 5 Santoor Ch 9 — *Vocation*** (Tagore, PD)
2. **Cl 5 Santoor Ch 5 — *The Talkative Barber*** (PD-equivalent / public folk tale)
3. **Cl 6 Poorvi — *The Friendly Mongoose*** (PD-equivalent, *Panchatantra*)
4. **Cl 7 Honeycomb (legacy) Ch — *The Three Questions*** (Tolstoy, PD)
5. **Cl 9 Beehive — *The Road Not Taken*** (Frost, PD as of 2024)

Why this sequence:
- Pure PD — Agent 3 succeeds for every chapter, full source available.
- Wide grade band — exercises Cl 5/6/7/9 voice variants.
- Mix of poetry + prose — exercises Agent 5 in both modes.
- Tagore + Frost are well-anthologised — abundant public scholarly
  comparators for Agent 5's `comparative_analysis` section.

### Per-chapter workflow (Days 1–5)

**Day 1 — Ingestion**
- Run Agent 1. Verify mode = PD. Verify `chapter_meta.json` has
  `approx_wordcount` (this drives the 1.20× budget).
- Run Agent 2. Read `literary_spec.json` end-to-end. **Confirm no NCERT
  prose leaked into spec.** Lawyer's check, not just engineering.

**Day 2 — Sourcing + Image binding**
- Run Agent 3 (PD source fetch). Verify SHA-256 + OTS.
- Run Agent 4 (Image-Concept Mapper). Verify image rights (Wikimedia
  Commons CC0/CC-BY for biographical portraits; never traced from NCERT).

**Day 3 — Authoring**
- Run Agent 5. Generate chunk. Run schema validation. **Eyeball check
  by editor: does the voice match V1.0?** If not, regenerate; do not
  hand-edit.
- Run Agent 6 (fresh comprehension passage if applicable).

**Day 4 — Audit**
- Run Agent 7. All 10 checks (C1–C10) MUST pass. The 5-stage detection
  cascade MUST pass.
- BORDERLINE → editor review. FAIL → return to Agent 5 with trim
  instructions. Max 2 retry rounds. Then HUMAN_REVIEW.

**Day 5 — Mapping + Sign-off**
- Run Agent 8 (NCERT↔Reasonify mapper). Teacher portal mapping table.
- Subject expert sign-off → pedagogue sign-off → voice editor sign-off →
  senior editor sign-off → publication.
- Provenance dossier complete. OTS anchor scheduled.

### Phase-1 acceptance criteria

The pipeline is "ready to scale" when:
- 5 chapters PASS Agent 7 first-time (no rebuild)
- Editorial polish time drops below 30 minutes per chapter (from
  Chapter 1's expected 4 hours)
- Voice doc V1.1 is locked (drift corrections from Phase-1 production)
- N-gram scanner false-positive rate < 5% on flagged content
- Counsel signs off on at least 2 production chapters

---

## Phase 1.5 — The Jahnavi rebuild (the redemption test)

The "Jahnavi" English chunk in the prior content was a verbatim leak of
Kamala Nair's "The Day the River Spoke" (NCERT *Poorvi* 2024).
**This is the IN_COPYRIGHT validation case.**

- [ ] Take Cl 7 Poorvi U1 (the Jahnavi/River chapter)
- [ ] Run pipeline in IN_COPYRIGHT mode
- [ ] Agent 5 must produce: banner + thematic interpretation (rivers
      as boundary/connector across world literature) + craft analysis
      (sound symbolism, narrative voice as river-voice) + character
      function (the river as more-than-character) + comparative analysis
      (Tagore's river poems, Wendell Berry, Mary Oliver)
- [ ] Agent 7 must PASS — specifically, n-gram overlap with the original
      Kamala Nair text must be ZERO 8-gram matches
- [ ] Counsel reviews the rebuilt chunk. If counsel signs off →
      IN_COPYRIGHT mode is validated. If not → architecture revision.

This is the proof point. Without it, Phase 2 (scale) is premature.

---

## Phase 2 — Scale (after Phase 1.5 passes)

**Sequence:**
1. Finish Cl 5 Santoor English (10 chapters total)
2. Finish Cl 6 Poorvi English
3. Cl 9 Beehive (legacy) — remaining PD chapters first
4. Cl 9 First Flight (2026) — PD chapters first, IN_COPYRIGHT after
5. Cl 10 First Flight (2026 sequence) — same

**Weekly cadence:** 5 chapters/week with 2 writers + 1 editor + 1
auditor + 1 lawyer-on-call (1 hour/week for borderline review).

**Quality gates:**
- Weekly: random spot-check 1 in 5 chapters by senior editor.
  If voice drift detected → halt, recalibrate Voice Doc.
- Monthly: counsel review of 3 random chapters. If concern → halt.
- Quarterly: external IP audit (third-party).

**The "do not skip" rules:**
- Never start a new textbook before the previous textbook has 80%
  chapters PASSED through Agent 7 first-time.
- Never run two new authors in IN_COPYRIGHT mode in the same week
  (voice drift compounds).
- Never let voice doc become >2 weeks stale relative to production
  (correct drift early).

---

## Phase 3 — IN_COPYRIGHT scale + Grammar/Writing

After Phase 2 has shipped Cl 5–10 PD chapters:
- Activate IN_COPYRIGHT track at full capacity (Cl 5 First Flight Bond,
  Cl 6 Poorvi Sudha Murty, etc.)
- Begin grammar/writing chunks (separate sub-pipeline using
  `spec/grammar_pedagogy/`)
- Begin ASL/CASLT speaking-listening chunks
  (`spec/asl_caslt/`)

---

## Common failure modes & responses

| Failure | Response |
|---|---|
| Agent 7 FAIL on n-gram | Always. Return to Agent 5. Common cause: Agent 5 picked up an NCERT phrase via training-data echo. Tighten prompt. |
| Agent 7 FAIL on plot-judge | The character-arc trap. Rewrite character section as **function**, not arc. |
| Voice drift across 5 chapters | Recalibrate voice doc. Add new "out" exemplars from production drift. |
| Agent 5 wordcount overrun | Tighten budget enforcement in prompt. Likely an under-specified budget per section. |
| OTS submission fails | Network issue. Retry. Three calendars must confirm before chunk is "anchored". |
| Editor pushes back on voice | Voice editor escalates to senior editor. Voice doc is the contract; rewrite chunk, not rewrite voice. |
| Counsel raises concern | HALT. Resolve concern before next chapter ships. |

---

## What "shipped" means

A chapter is shipped when:
1. Agent 7 returned PASS
2. All 4 human reviewers signed off
3. Provenance dossier is complete and OTS-anchored
4. The chunk is in `runs/<id>/published/` AND copied to
   `Reasonify Books/<grade>/<textbook>/<ch_id>/`
5. The teacher mapping (Agent 8 output) is in the teacher portal
6. The chunk's hash is in the weekly OTS anchor batch

Less than all six = not shipped. No exceptions.
