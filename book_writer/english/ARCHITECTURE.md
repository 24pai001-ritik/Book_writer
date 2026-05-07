# English Pipeline — Architecture

> **Inheritance:** 8-agent clean-room pipeline from `book_writer/science/`
> **Adaptation:** Concept-graph replaced by literary-spec; new mode-routing for PD vs in-copyright

This document defines how the English pipeline produces Reasonify chapters for
CBSE Classes 5-10 (Santoor, Poorvi, Kaveri, First Flight, Footprints) without
infringing NCERT or the underlying authors' copyright.

---

## The fundamental adaptation from science to literature

Math/Science pipeline assumes chapters teach **concepts** that can be extracted
into a concept-graph (nodes + edges + objectives). That works for photosynthesis;
it does not work for *The Last Leaf* or *Vocation*. A literary chapter is not a
"concept" — it is a literary work, taught through interpretation around it.

The English (and Hindi) pipeline therefore produces a **literary_spec.json** in
place of the science **concept_graph.json**. Where science extracts {concepts,
theorems, problem_archetypes}, literature extracts {themes, craft_elements,
character_functions, setting_atmosphere, comparative_anchors, period_movement}.

The Chinese wall, the n-gram check, the word-budget ceiling, the provenance
dossier — all preserved unchanged. Only the JSON contract between Agent 2 and
Agent 5 changes shape.

---

## Mode routing — the critical decision

At ingestion (Agent 1), every chapter is classified into one of three **operating
modes** based on `_shared/chapter_audit/chapter_status.json`:

| Mode | When | Agent 5 receives | Quotation policy | Bhaavarth |
|---|---|---|---|---|
| **PD** | author.death_year + 60 < current_year AND verified PD source available | literary_spec.json + Voice Doc + PD source text | Full quotation with attribution | N/A (English) |
| **IN_COPYRIGHT** | author still copyrighted OR NCERT-commissioned | literary_spec.json + Voice Doc ONLY (no source text, ever) | ZERO quotation from NCERT chapter; ≤25-word quotes from PD comparators only | N/A |
| **HUMAN_REVIEW** | chapter_status.status == FLAGGED | Pipeline halts; legal review required | — | — |

The mode is determined ONCE at ingestion and propagated through every downstream
agent's prompt. There is no "switch modes mid-run" path — that would defeat the
Chinese wall.

---

## The 8 agents

```
NCERT chapter PDF + image folder URL
         │
         ▼
[1] Literary Ingestion ──► chapter_meta.json + question_bank.json
         │                            │
         │  (Mode determined HERE)    │
         │                            │
         ▼                            ▼
[2] Literary Spec Extractor          (For PD mode only:)
    │       │                       [3] PD Source Fetcher ──► pd_source.txt + hash
    │       │                                                       │
    │       └────────────────► literary_spec.json                    │
    │       (No NCERT text, structured metadata only)                │
    │                                                                │
    ▼                                                                │
╔════════════════════════════════════════╗                          │
║         CHINESE WALL (hard)            ║                          │
║  Agent 5 input = JSON spec + Voice     ║                          │
║  Agent 5 input ≠ NCERT prose, ever     ║                          │
║  Hash verification at boundary         ║                          │
╚════════════════════════════════════════╝                          │
         │                                                           │
         ▼                                                           │
[5] Clean-Room Literary Author ◄─── (PD source if PD mode) ─────────┘
         │
         ▼
    Prose Chapter Chunk (draft)
         │
         ▼
[6] Comprehension Passage Generator ──► fresh practice passages
         │
         ▼
[7] Literary Compliance Auditor (5-stage cascade)
         │  ┌─ n-gram (5/6/7/8/12-gram hash lookup, in-copyright corpus)
         │  ├─ semantic similarity (paraphrase-multilingual-MiniLM-L12-v2 cosine)
         │  ├─ plot-shape LLM judge
         │  ├─ character-arc LLM judge
         │  └─ triple-overlap (theme + plot + setting)
         │
         ▼
PASS / BORDERLINE / FAIL  (any stage fail = REJECT)
         │
         ▼ (if PASS)
[8] NCERT-Book Mapper ──► teacher mapping (NCERT § ↔ Reasonify §)
         │
         ▼
   Published Prose Chapter Chunk + audit summary + provenance dossier
```

---

## Agent specs (one paragraph each — full prompts in `.claude/agents/`)

### Agent 1 — Literary Ingestion

Reads NCERT chapter PDF + GCS image folder. Extracts ONLY structural metadata:
chapter title, author, page numbers, NCERT-prescribed comprehension questions
(verbatim — these are facts, not protected expression), vocabulary glossary
entries, illustration metadata. **Does NOT extract chapter prose into output JSON,
even as scratchpad.** For in-copyright works, `body_text_extracted: false`,
`body_text_handle: null`. For PD works, body text routes to CORPUS_B with provenance
handle.

Output: `chapter_meta.json` (lit-ingest-1.0 schema) + `question_bank.json`
(lit-qbank-1.0 schema).

**Defense in depth:** orchestrator pre-strips chapter body using exercise-heading
regex BEFORE invoking the LLM. So even if the prompt fails, the model never sees
in-copyright body.

### Agent 2 — Literary Spec Extractor

Two strictly-separated modes.

**PD mode:** receives full primary text. May produce plot outline. May quote
≤25 words per quote with attribution.

**IN_COPYRIGHT mode:** receives ONLY metadata sources — author biography,
period/movement essay, oeuvre summary, secondary critical essays. **Explicitly
NOT the NCERT chapter text.** Themes/craft assertions must be derivable from
author oeuvre + period + secondary criticism.

Forbidden in IN_COPYRIGHT mode: plot summary, scene-by-scene synopsis,
character-arc description, any sentence beginning "The chapter shows…" /
"The story tells…" / "When the protagonist…".

Output: `literary_spec.json` (lit-spec-1.0 schema) requires 3-5 themes (each
with ≥1 source_ref), craft elements, character functions, setting/atmosphere,
≥2 comparative PD references, period/movement.

JSON-Schema includes a conditional `allOf` clause that hard-validates
`_self_check.{plot_summary_present, character_arc_present, scene_paraphrase_present}`
all `false` when mode is IN_COPYRIGHT.

### Agent 3 — PD Source Fetcher (PD mode only)

Fetches verified PD source from `_shared/pd_manifest/pd_authors.json` URL.
Verifies HTTP 200, computes SHA-256, anchors via OpenTimestamps. Stores in
`pd_corpus/`. Skipped entirely in IN_COPYRIGHT mode.

### Agent 4 — Image-Concept Mapper (lightly used for English)

Mostly N/A for literature. Used only for biographical illustration mapping
(author photos, period-context illustrations). Skipped if no images.

### Agent 5 — Clean-Room Literary Author **(THE chunk producer)**

Receives ONLY:
- `literary_spec.json` (from Agent 2)
- Voice Document (English V1 — see `spec/voice/`)
- `question_bank.json` (NCERT questions to address in exam_preparation section)
- For PD mode additionally: PD source text from Agent 3

Produces the fixed 9-section **Prose Chapter Chunk**:

1. `chapter_metadata` — title, author, NCERT chapter ref, banner
2. `contextual_framing` — author brief, period, work in oeuvre (200-400 words)
3. `thematic_interpretation` — 3-5 themes as analytical commentary
4. `craft_analysis` — structure, POV, tone, devices, symbolism using
   TYPE-FREQUENCY-EFFECT triples (e.g., "metaphor — high frequency — sustains
   the river-as-mother conceit")
5. `character_interpretation` — function, thematic significance — **NEVER plot
   tracking**
6. `setting_and_atmosphere` — interpretive, no scene reproduction
7. `comparative_analysis` — pair with PD anchors (Tagore, Frost, Wordsworth,
   etc.) that teach the same theme/skill
8. `vocabulary_glosses` — ≤10 entries, dictionary form
9. `exam_preparation` — NCERT-question-tagged + interpretive answers + Reasonify
   originals

Plus mandatory banner at the top of every IN_COPYRIGHT chunk:

> *"Read the original chapter in your NCERT textbook for the full text. This
> page provides interpretation, analysis, and exam preparation."*

**Hard rules in IN_COPYRIGHT mode:**
- ZERO verbatim from NCERT chapter
- ZERO plot summary
- ZERO character arc tracking ("she got angry then forgave" = arc tracking)
- ZERO bhaavarth (English doesn't use bhaavarth, but the equivalent is
  line-by-line poem explication — also forbidden)
- ZERO quotes from in-copyright source
- Max 1 quote per chunk from PD comparator, ≤25 words, attributed
- Max 4 PD comparator quotes total per chunk, ≤100 total quote-words
- Max 1 quote per source (after one quote, source is CLOSED)

**Hard rules in PD mode:**
- Free quotation with attribution
- Full plot outline permitted
- Full thematic + craft + character + comparative analysis permitted

**Word budget ceiling:** 120% × NCERT chapter wordcount, allocated:
- core analysis: 1.00× NCERT
- intuition openers: 0.05×
- comparative pairings: 0.07×
- exam prep: 0.05×
- vocabulary: 0.02×
- banner + metadata: 0.01×

### Agent 6 — Comprehension Passage Generator

Generates fresh practice passages targeting the same themes/difficulty as the
NCERT chapter, with **non-mirroring budget** enforced:
- NEW characters (orchestrator builds `forbidden_character_names` from
  author/oeuvre metadata)
- NEW setting (must differ on ≥2 of {locale, era, social-class, weather,
  indoor/outdoor})
- NEW plot (beat structure not isomorphic to source)

Theme overlap is allowed and pedagogically the point.

Each passage ships with 5–7 questions tagged `{literal, inferential, vocabulary,
appreciation, transfer}` × Bloom's level. Wordcount ±15% of target.

### Agent 7 — Literary Compliance Auditor **(THE gate)**

Runs the 10-check verification protocol. ANY failed check = REJECT.

**C1 — Schema/structure check.** All 9 sections present + banner mandatory for
IN_COPYRIGHT mode.

**C2 — Wordcount budget.** Total ≤ 1.20 × NCERT wordcount. Per-section caps
enforced.

**C3 — N-gram overlap (5/6/7/8/12-gram hash lookup).**
- 5-gram match against in-copyright NCERT corpus = HARD BLOCK
- 8-gram match anywhere (including PD corpus) = HARD BLOCK
- 5-gram chain within 200-character window = SOFT WARN

**C4 — Cosine similarity (paraphrase-multilingual-MiniLM-L12-v2, 384-dim).**
- > 0.85 to NCERT corpus = FLAG
- > 0.92 = HARD BLOCK

**C5 — Plot-similarity LLM judge.** Receives narrative-shape JSON metadata
(5-7 functional beats per chapter — NOT NCERT prose). Verdicts:
- `mirror` (≥80% beats in same functional order with same protagonist-arc) = HARD BLOCK
- `derivative` (50-79% beat overlap or same arc reordered) = FLAG
- `unrelated` (<50%) = PASS

**C6 — Character-similarity LLM judge.** Compares functional profiles
{function, trait_cluster, motivation, narrative_impact, agency_axis,
transformation_arc}.
- `identical-functional-twin` (same function + ≥75% trait overlap + same motivation + same arc) = HARD BLOCK
- `functional_overlap_ok` (similar function, different traits/motivation) = PASS

**C7 — Triple-overlap check.** Theme + plot + setting all matching = derivative
(per idea-expression doctrine). Any single axis matching = OK.

**C8 — Quote cap.**
- IN_COPYRIGHT: in-source quotes = 0 (ANY violation = HARD BLOCK)
- PD: max 1 quote per source, ≤25 words, attributed

**C9 — Bhaavarth eligibility.** N/A for English (Hindi only).

**C10 — Provenance integrity.** Hash of Agent 5's input must match the recorded
spec hash. If Agent 5 received NCERT text (wall breach), this check fires.

Output: `audit_report.json` + `audit_summary.md` with verdict
`PASS | BORDERLINE | FAIL`.

### Agent 8 — NCERT-Book Mapper

Produces a teacher-facing mapping from NCERT chapter sections to Reasonify
chapter sections. Lets schools that prescribe NCERT use Reasonify Books in
parallel without confusion.

Output: bidirectional mapping table with confidence scores and teacher notes.

---

## The 5-stage detection cascade (Agent 7 deep-dive)

Every chunk passes through five INDEPENDENT detection stages. Each stage is
strong enough to catch the "Jahnavi" verbatim leak that the previous Reasonify
content failed on.

| Stage | Method | Latency | What it catches |
|---|---|---|---|
| 1 | N-gram hash lookup (SQLite, indexed) | <1s | Verbatim copying, near-verbatim with light substitution |
| 2 | Embedding cosine (FAISS) | <5s | Heavy paraphrase that defeats n-gram |
| 3 | Plot-shape LLM judge | <8s | Beat-structure mirror that defeats n-gram + embedding |
| 4 | Character-arc LLM judge | <6s | Functional twin characters that defeat n-gram + embedding + plot |
| 5 | Triple-overlap LLM judge | <6s | Theme+plot+setting confluence that defeats stages 1-4 |

**Total latency budget:** <30 seconds per chapter (P95).

**The Jahnavi regression test:** If the previous-Reasonify "The Day the River
Spoke" verbatim chunk is fed back through the cascade, ALL FIVE stages fire
independently:
- Stage 1: 5-gram hits trigger HARD_BLOCK in <1s
- Stage 2: max cosine 0.974 triggers HARD_BLOCK
- Stage 3: plot judge classifies "mirror" (0.97 confidence)
- Stage 4: character judge classifies "identical-functional-twin" (0.94)
- Stage 5: triple-overlap shows theme 0.91 + plot LCS ~1.0 + setting 0.95

Defense in depth: even an adversarial paraphrase that escapes Stage 1 is caught
by Stages 2-5.

---

## Provenance dossier (per chunk)

Every chunk carries a creation file at `runs/<run_id>/provenance.json`:

```json
{
  "run_id": "c07_poorvi_ch01_20260601_140523",
  "chapter": "Cl 7 Poorvi Unit 1",
  "mode": "IN_COPYRIGHT",
  "writer_agent_input_hash": "sha256:...",
  "spec_input_hashes": {
    "literary_spec": "sha256:...",
    "voice_doc": "sha256:...",
    "voice_doc_version": "EN-V1.0"
  },
  "ncert_corpus_version": "AY-2025-26-rev1",
  "pipeline_version": "1.0.0",
  "embedding_model_revision": "paraphrase-multilingual-MiniLM-L12-v2-2023-04",
  "judge_model_revisions": {
    "plot": "claude-opus-4-7-2026-04",
    "character": "claude-opus-4-7-2026-04"
  },
  "verification_run_id": "...",
  "generated_at_utc": "2026-06-01T14:05:23Z",
  "verified_at_utc": "2026-06-01T14:05:48Z",
  "ots_anchor": {
    "calendars": [
      "alice.btc.calendar.opentimestamps.org",
      "bob.btc.calendar.opentimestamps.org",
      "finney.calendar.eternitywall.com"
    ],
    "submitted_at": "2026-06-01T14:06:00Z",
    "ots_proof_path": "provenance.json.ots",
    "bitcoin_block_height": null,
    "bitcoin_confirmation_pending": true
  },
  "auditor_verdict": "PASS",
  "auditor_report": "07_audit_summary.md"
}
```

The dossier itself is hashed and timestamped. This gives **cryptographic
proof-of-existence** prior to publication — court-defensible for the 7-year
retention window matching Indian copyright statute-of-limitations practice.

After ~6 hours, OpenTimestamps upgrade fills `bitcoin_block_height` with the
confirmed block. From that point on, the timestamp is anchored in Bitcoin's
ledger and impossible to forge.

---

## File map

```
english/
├── README.md                       (you are reading the architecture doc)
├── ARCHITECTURE.md                 (this file)
├── EXECUTION_PLAYBOOK.md           how to run end-to-end
├── CLAUDE.md                       working rules for Claude Code
├── .claude/
│   ├── agents/                     8 agent prompts
│   │   ├── 01_literary_ingestion.md
│   │   ├── 02_literary_spec_extractor.md
│   │   ├── 03_pd_source_fetcher.md
│   │   ├── 04_image_concept_mapper.md
│   │   ├── 05_clean_room_literary_author.md
│   │   ├── 06_comprehension_passage_generator.md
│   │   ├── 07_literary_compliance_auditor.md
│   │   └── 08_ncert_book_mapper.md
│   └── commands/
│       ├── run_chapter.md
│       └── run_batch.md
├── spec/
│   ├── playbook/                   pedagogy rules (88 English Literary + 78 English Skills)
│   ├── voice/                      English Voice Doc V1
│   ├── fingerprints/               40 NCERT English fingerprints
│   ├── pd_manifest/                English PD entries (16 authors)
│   ├── chapter_status/             link to _shared
│   ├── prose_chapter_chunk/        9-section schema + JSON Schema
│   ├── industry_comparison/        14-publisher comparison matrix + 12 high-transformation patterns
│   ├── grammar_pedagogy/           E.GRAMMAR strand rules
│   ├── asl_caslt/                  E.LISTENING_SPEAKING strand rules
│   └── literary_specs/             per-chapter spec outputs (populated at run time)
├── tools/                          deterministic Python validators
├── runtime/                        executable orchestrator + agents + clients
├── ncert_corpus/                   NCERT PDFs by class+textbook (you populate)
├── pd_corpus/                      PD source texts (Phase-0 builds)
├── ngram_index/                    n-gram hash index (Phase-0 builds)
├── plans/                          batch run plans
├── runs/                           per-chapter run outputs
└── docs/
    ├── architecture/               ADRs
    ├── research_inputs/            the 388-rule pedagogy brief, fingerprint catalog, PD manifest
    ├── legal/                      legal framework copies
    └── examples/                   exemplar Prose Chapter Chunks
```

See `EXECUTION_PLAYBOOK.md` for the actual command sequence to run a chapter.
