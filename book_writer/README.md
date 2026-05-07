# Reasonify Singularity — English & Hindi Literary Content Pipeline

> **Status:** Implementation skeleton, AY 2026-27 launch target
> **Companion to:** `book_writer/math/` and `book_writer/science/`
> **Architecture inheritance:** 8-agent clean-room pipeline, adapted for literature
> **Date of this skeleton:** 4 May 2026

This directory is the production pipeline for generating Reasonify's English (Classes 5-10)
and Hindi (Classes 5-10) chapter content for the Singularity AI tutor and the printed
Reasonify Books — *legally, defensibly, without ever paraphrasing in-copyright NCERT prose*.

---

## What this pipeline produces

For every NCERT chapter in Classes 5-10 across:

**English textbooks:** Santoor (Cl 5), Poorvi (Cl 6/7/8), Kaveri (Cl 9 — new for 2026-27),
First Flight + Footprints (Cl 10).

**Hindi textbooks:** Veena (Cl 5), Malhar (Cl 6/7/8), Ganga (Cl 9 — new for 2026-27),
Kshitij 2 + Kritika 2 + Sparsh 2 + Sanchayan 2 (Cl 10).

…the pipeline produces a **Prose Chapter Chunk** — a JSON-structured, voice-consistent,
legally-defensible Reasonify chapter that consumes:

- **Public Domain works** with full quotation rights and attribution
  (Premchand, Tagore, Kabir, Tulsi, Nirala-2022, Gupt-2025, Frost-2024, etc.)
- **In-copyright works** with ZERO source text — only interpretation, craft analysis,
  comparative pairing with PD anchors, and exam preparation
  (Bond, Sudha Murty, Bachchan, Mahadevi Verma, Kamala Nair, etc.)
- **NCERT-commissioned works** treated as fully copyrighted to NCERT under §17(dd)

Every chunk passes a five-stage detection cascade before publication: n-gram → embedding →
plot-shape judge → character-arc judge → triple-overlap judge. Any single failure = REJECT.

---

## Why this exists (the legal physics in one paragraph)

Indian Copyright Act 1957 §14(a)(i) makes "storing in any medium by electronic means" a
restricted act, and §14(a)(vi) + §2(a)(v) make paraphrase an *adaptation* — a separate
restricted right. So the obvious shortcut ("modify NCERT chapters and store paraphrases")
infringes twice over. The only durable defense is **independent creation** under
*R.G. Anand v. Deluxe Films* (SC 1978), which requires breaking the access link between
the source and the writer. This pipeline is the operationalization of that defense:
the writer LLM (Agent 5) literally never sees NCERT prose. It sees only structured
metadata extracted by a separate agent (Agent 2) behind a Chinese wall enforced by hash
verification. When NCERT eventually challenges, the provenance dossier — anchored hourly
to Bitcoin via OpenTimestamps — proves the writer had no access. That's the moat.

---

## Directory map

```
book_writer/
├── _shared/                          ← global data both pipelines consume
│   ├── chapter_audit/                  AY 2025-26 chapter-by-chapter copyright status
│   ├── pd_manifest/                    39 verified PD authors with sourcing URLs
│   ├── legal/                          legal framework, precedent set
│   ├── architecture/                   ADRs and design rationale
│   └── docs/
│
├── english/                          ← English pipeline (AY 2025-26 + 2026-27)
│   ├── README.md                       English-specific orientation
│   ├── ARCHITECTURE.md                 8-agent design (literature variant)
│   ├── EXECUTION_PLAYBOOK.md           how to run a chapter end-to-end
│   ├── CLAUDE.md                       working rules for Claude Code
│   ├── .claude/agents/                 8 agent prompts (deployable as-is)
│   ├── spec/                           the canonical pedagogy + voice + fingerprint specs
│   ├── tools/                          deterministic Python validators
│   ├── runtime/                        executable Python (LLM clients, agents, orchestrator)
│   ├── ncert_corpus/                   ← you populate with NCERT PDFs
│   ├── pd_corpus/                      ← Phase-0 builds this from the manifest
│   ├── ngram_index/                    ← Phase-0 builds n-gram + hash index
│   ├── plans/                          batch plan JSONs
│   ├── runs/                           per-chapter outputs (timestamped)
│   └── docs/                           research inputs + ADRs + examples
│
└── hindi/                            ← Hindi pipeline (mirrors english/, plus extras)
    ├── … (same as english)
    └── spec/
        ├── bhaavarth_eligibility/      hard PD-gate logic
        ├── moral_rights_guard/         §57 perpetual-protection guard
        ├── typography/                 Devanagari font + NFC + edge cases
        ├── vyakaran/                   Hindi grammar pedagogy
        └── translation_discipline/     never-translate-from-English rules
```

---

## How to use this pipeline (the 60-second version)

```bash
# Phase 0 — one-time setup (~2 weeks)
cd english/                     # or hindi/
pip install -r requirements.txt
./tools/ngram/build_index.py    # builds n-gram corpus from NCERT PDFs (hashes only)
./tools/pd_sourcer/fetch_all.py # downloads + hashes PD corpus from manifest
./tools/provenance/init_ots.sh  # initialise OpenTimestamps anchoring

# Phase 1 — run one chapter end-to-end
./runtime/orchestrator/run_chapter.py \
  --class 6 \
  --textbook poorvi \
  --chapter 1 \
  --mode auto                   # auto-detects PD / IN_COPYRIGHT from chapter_status
                                # outputs to runs/c06_poorvi_ch01_<timestamp>/
```

The orchestrator dispatches Agents 1 → 2 → 5 → 6 → 7 in sequence, with Agent 7
(Compliance Auditor) gating publication. Output is a Prose Chapter Chunk JSON
(`05_chapter_draft.json`) plus a full audit summary (`07_audit_summary.md`) plus a
provenance dossier (`provenance.json` + `.ots`).

---

## Sequencing rules (do NOT break these)

1. **Phase 0 → Phase 1 (PD pilot) → Phase 1.5 (Jahnavi rebuild) → Phase 2 (scale).**
   Don't open Class 9 (Kaveri / Ganga) until Class 5 + 6 + 7 are shipping clean.
2. **No translation between languages.** English and Hindi run as parallel independent
   tracks from Layer-1 specs. Translation-detection thresholds enforce this at audit time.
3. **One pilot at a time.** Don't run Hindi PD pilot + English PD pilot + Jahnavi rebuild
   simultaneously. The first chapter of each mode (PD vs IN_COPYRIGHT) is what exposes
   spec gaps.
4. **Voice document V1.1 must complete before scale.** Hindi voice doc is at 70/100
   exemplars on first build. Finish to 100 during Phase 1, or scale will produce
   off-voice chunks.
5. **Annual January 1 PD review.** Maithili Sharan Gupt → PD Jan 2025; Frost → PD Jan
   2024; the manifest is alive. Recurring calendar event for the legal/content lead.

---

## What this pipeline does NOT do

1. **It does not validate scientific or factual accuracy.** Agent 7 catches plagiarism,
   structure violations, voice drift. It doesn't know that a Premchand chapter was
   published in 1936 vs 1932. Subject-matter expert review is still required.
2. **It does not produce final-typeset output.** JSON in, JSON out. Typesetting pipeline
   is downstream (will use the existing math/science typesetting).
3. **It does not generate illustrations.** Uses pre-existing assets from your image
   library; doesn't create new ones. Hindi typography pipeline rejects Mangal/Kruti Dev
   on ingest.
4. **It does not replace human editorial judgment.** PASS verdicts are necessary, not
   sufficient. Read the chapters before publishing.
5. **It does not license in-copyright works.** When commercial licensing is the right
   answer (e.g., Sudha Murty for Kaveri), legal team handles separately.

---

## File pointers (start here when implementing)

| Question | File |
|---|---|
| What is the architecture? | `english/ARCHITECTURE.md` (Hindi mirrors with deltas) |
| How do I run a chapter? | `english/EXECUTION_PLAYBOOK.md` |
| What does each agent do? | `english/.claude/agents/01_…md` through `08_…md` |
| What is a Prose Chapter Chunk? | `english/spec/prose_chapter_chunk/SCHEMA.md` |
| Which chapters are PD / in-copyright? | `_shared/chapter_audit/chapter_status.json` |
| Where do I source PD texts from? | `_shared/pd_manifest/pd_authors.json` |
| What's the legal framework? | `_shared/legal/legal_framework.md` |
| Hindi typography rules | `hindi/spec/typography/devanagari_pipeline.md` |
| Bhaavarth gate logic | `hindi/spec/bhaavarth_eligibility/gate_logic.md` |
| §57 distortion guard | `hindi/spec/moral_rights_guard/forbidden_distortions.md` |

---

## What's missing (open work — flagged in playbook)

- Hindi Voice Document V1.0 → V1.1 (70/100 exemplars complete)
- Full pedagogy playbook is sketched here; the 388-rule corpus is in `docs/research_inputs/`
- Class 9 Kaveri & Ganga fingerprint validation against printed first editions (pending Sep 2026 reprints)
- The actual code in `tools/` and `runtime/` — these are stubs with clear interfaces
- Industry comparison matrix (research deliverable in `docs/research_inputs/`)
- Editorial review tooling (markdown renderer for `runs/<id>/05_chapter_draft.json`)
