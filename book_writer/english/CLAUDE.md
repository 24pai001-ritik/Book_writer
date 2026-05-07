# Reasonify English Pipeline — Operator Briefing

> **You are operating the Reasonify English literary pipeline.** Read this file
> first, every run. It is the operator briefing — the standing orders that
> apply to every chapter, every agent, every commit.

## What this pipeline produces

A **Prose Chapter Chunk** for each chapter of NCERT English textbooks
(Classes 5–10 — Santoor, Poorvi 2025, Beehive/Moments legacy, First Flight
2026, Footprints 2026). The chunk is Reasonify's owned IP; it teaches the
NCERT chapter without reproducing its expression.

The chunk renders three ways:
1. AI tutor context (Singularity)
2. Printed textbook page (Reasonify Books)
3. Workbook / question bank

## The non-negotiables (read first, every run)

### N1 — The Chinese wall

Agent 2 (Spec Extractor) reads NCERT. Agent 5 (Author) NEVER does.
- Agent 2 emits **JSON spec only** — no NCERT prose, no quoted sentences.
- Agent 5 receives **JSON spec only** — no NCERT pages, no NCERT URLs, no
  NCERT-derived paraphrase. The wall ends here.
- Agents 2 and 5 must run as **two separate LLM calls with no shared
  message history**. The spec is serialized to disk between them.

If you find yourself "feeding NCERT to Agent 5 just for context this once," **STOP**.
That's the failure mode that defeats the entire architecture. The wall is the legal defense.

### N2 — The mode determines everything

Every chapter is one of:
- **PD** — author dead before 1965 OR work otherwise public-domain.
  Full text may be sourced from approved PD repositories.
  Agent 5 may quote ≤25 words per quote with attribution.
- **IN_COPYRIGHT** — author living, recently dead, or NCERT-commissioned.
  **NO source text in any agent's context, ever.** Banner mandatory.
  Reasonify produces interpretation, analysis, exam preparation only.
- **HUMAN_REVIEW** — flagged. Halt automation. Counsel + senior editor.

The mode is determined by Agent 1 from `_shared/chapter_audit/chapter_status.json`.
Do NOT override the mode. Do NOT auto-promote IN_COPYRIGHT to PD because
"the author seems old." Verification rules in
`spec/pd_manifest/` (defaults to `_shared/pd_manifest/pd_authors.json`).

### N3 — The banner is part of the legal defense

In IN_COPYRIGHT mode, every chunk MUST open with this string verbatim:

> *"Read the original chapter in your NCERT textbook for the full text.
> This page provides interpretation, analysis, and exam preparation."*

This is the *Cambridge v. B.D. Bhandari* + *Civic Chandran* shelter:
**guidebook with original commentary, not paraphrased retelling**. The banner
makes the relationship explicit to a court and to the student.

### N4 — Forbidden expression patterns

Independent of the wall, Agent 5 may NEVER:
- Reproduce a plot summary that mirrors NCERT chapter sequence
- Track a character arc ("she starts scared, becomes brave, triumphs")
- Reproduce a scene
- Use any specific dialogue
- Use any quoted sentence longer than 25 words
- Use more than ONE quote per source per chunk
- Use named example pattern matching NCERT (same character names, same
  setting details, same plot beats)

Allowed:
- Themes drawn from author's *oeuvre*, period, movement
- Craft analysis using genre conventions (POV, structure, tone, devices)
- Character interpretation as **function** (the antagonist serves to test
  the protagonist's moral resolve), NOT as plot tracking
- Comparative analysis with PD comparators
- Vocabulary glosses (each gloss in your own words)

### N5 — Provenance everywhere

Every chunk produced through this pipeline MUST emit a `provenance.json`:

```json
{
  "chunk_id": "uuid",
  "ncert_chapter_ref": {"class": 7, "textbook": "Poorvi", "chapter": 1},
  "mode": "IN_COPYRIGHT",
  "agents": {
    "agent_1": {"model": "...", "params": {...}, "input_hash": "sha256:...",
                "output_hash": "sha256:...", "timestamp": "..."},
    "agent_2": {...},
    "agent_5": {"context_hash": "sha256:...",
                "context_contains_ncert_text": false,  // MUST be false
                ...}
  },
  "audit_report": "audit_report_id",
  "weekly_ots_anchor": "ots_proof_id",  // OpenTimestamps Bitcoin anchor
  "human_reviewers": ["editor_id_1", "subject_expert_id_2"]
}
```

Without a complete provenance dossier, the chunk does NOT ship. The dossier
IS the legal moat — it's the evidence of independent creation that *R.G. Anand*
requires.

### N6 — The terminology rule

Never write "modified chunk", "modified NCERT", "NCERT paraphrase" anywhere —
not in code comments, not in commit messages, not in Slack, not in commit
diffs. Use:
- **"Reasonify chunk"** or
- **"Prose Chapter Chunk"** or
- **"syllabus-aligned chunk"**

(*Mannu Bhandari v. Kala Vikas* used the defendant's own internal documents.
Discoverable language is a litigation gift to the plaintiff.)

## How to run a chapter

```bash
cd /path/to/book_writer/english
python runtime/orchestrator/run_chapter.py \
  --class 7 \
  --textbook Poorvi \
  --chapter 1 \
  --ncert-pdf /path/to/NCERT_Poorvi_Cl7_Ch1.pdf \
  --image-folder /path/to/poorvi_cl7_ch1_images/ \
  --voice-doc spec/voice/english_voice_v1.md \
  --output runs/poorvi_cl7_ch1_$(date +%Y%m%d_%H%M%S)/
```

The orchestrator runs Agents 1 → 2 → 3 (skip if IN_COPYRIGHT) → 4 → 5 → 6 →
7 → 8 sequentially. Agent 7 verdict gates publication:
- **PASS** → write to `runs/<id>/published/`
- **BORDERLINE** → flag for editor review; do NOT auto-publish
- **FAIL** → write rejection report; orchestrator returns Agent 5 with
  trim instructions; max 2 retry rounds, then HUMAN_REVIEW

## Where things live

```
english/
├── CLAUDE.md                          ← you are here (operator briefing)
├── ARCHITECTURE.md                    ← agent-by-agent design
├── EXECUTION_PLAYBOOK.md              ← how to run, how to ship, sequencing
├── .claude/
│   └── agents/                        ← 8 agent prompts (full text)
├── spec/
│   ├── voice/english_voice_v1.md      ← THE house voice (used by Agents 5, 6)
│   ├── prose_chapter_chunk/           ← JSON-Schema for the chunk
│   ├── fingerprints/                  ← NCERT English fingerprint catalogue
│   ├── pd_manifest/                   ← English PD authors (refs _shared/)
│   ├── chapter_status/                ← English chapter audit (refs _shared/)
│   ├── industry_comparison/           ← 14-publisher matrix
│   ├── playbook/                      ← pedagogy rule indices
│   ├── literary_specs/                ← past Agent-2 outputs (for reuse)
│   ├── grammar_pedagogy/              ← grammar/writing chunk rules
│   └── asl_caslt/                     ← ASL & CASLT speaking-listening rules
├── tools/
│   ├── ngram/                         ← n-gram scanner
│   ├── similarity/                    ← SBERT/BGE cosine
│   ├── plot_judge/                    ← Stage 3 detector (LLM-as-judge)
│   ├── character_judge/               ← Stage 4 detector
│   ├── triple_overlap/                ← Stage 5 detector
│   ├── chinese_wall/                  ← verifier — proves Agent 5 had no NCERT
│   ├── pd_sourcer/                    ← Agent 3 implementation
│   ├── provenance/                    ← OTS anchoring, hashing
│   └── _common/                       ← shared utilities
├── ncert_corpus/                      ← air-gapped NCERT (hashes only at scale)
├── pd_corpus/                         ← Public-domain source texts
├── ngram_index/                       ← built once per NCERT edition
├── runs/                              ← per-chapter execution dirs
├── plans/                             ← chapter plans, sequencing docs
├── runtime/                           ← orchestrator + clients
└── docs/                              ← architecture, examples, research
```

## When in doubt

1. **Read** `_shared/legal/legal_framework.md`. The legal reasoning IS the
   architecture; the architecture is downstream of the law.
2. **Apply** the test: *"If NCERT disappeared tomorrow, does this chunk
   stand alone?"* If no → reject and rebuild.
3. **Halt** and tag HUMAN_REVIEW. The lawyer's review of three borderline
   chapters is cheaper than re-doing 200 chapters after litigation.

## Versioning

- Voice doc: V1.0 (May 2026). V1.1 due after first 10 chapters ship.
- Schemas: `prose-chunk-1.0`, `lit-spec-1.0`, `lit-ingest-1.0`,
  `lit-qbank-1.0`, `audit-report-1.0`. Bump minor for additive,
  major for breaking. Old chunks reference their schema version for
  re-validation.
- NCERT edition: tag every chunk, n-gram entry, mapping row with
  `ncert_edition` field (e.g., `"NCF-SE-2023-rev1"`,
  `"Poorvi-2025"`, `"First-Flight-2026"`).

## When to escalate

- Agent 7 emits `HUMAN_REVIEW` verdict
- Agent 1 cannot determine mode (chapter not in audit)
- Agent 3 cannot find PD source (PD chapter blocked)
- Two consecutive rebuilds fail Agent 7 — pipeline-level voice drift
- Any commit that proposes changing the wall
