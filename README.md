# Book Writer — Unified Chapter Pipeline

One pipeline. Three subjects. Math, Science, Social Science.

A chapter that comes out of this pipeline is original prose, written from a clean-room concept spec, illustrated with our own assets, and audited for legal safety, voice, structure, and child-readability before it ships.

## What this gives you

- A single architecture across **Math**, **Science**, **Social Science** — same stages, same artifacts, same commands.
- A **Chinese-wall** boundary so the author agent never sees source-textbook prose.
- A **humanized voice** so the chapter reads like a thoughtful teacher, not a chatbot.
- A **hooking opening** for every chapter so children want to keep reading.
- A **values layer** woven into examples (kindness, fairness, curiosity, care for the planet, respect for diverse Indian communities).
- A **deterministic renderer** that turns the JSON draft into a beautiful, A4-printable HTML/PDF.

## Run a chapter (any subject)

```
python -m pipeline.runtime.cli generate <subject> <class> <chapter>
```

Examples:

```
python -m pipeline.runtime.cli generate math 7 5
python -m pipeline.runtime.cli generate science 7 2
python -m pipeline.runtime.cli generate social_science 7 1
```

The pipeline writes to `subjects/<subject>/runs/c<class>_ch<chapter>_<timestamp>/`.

Resume a partial run:

```
python -m pipeline.runtime.cli resume <run_id>
```

Render only (after the JSON is final):

```
python -m pipeline.runtime.cli render <run_id>
```

## Repository layout

```
pipeline/                    Shared core — used by every subject
  runtime/                     Orchestrator, CLI, agents, state, chinese-wall
  tools/                       chinese_wall_check, ngram, word_budget,
                               pdf_extract, humanize_check, render, templates
  prompts/                     Nine subject-agnostic agent prompts (01..08)
  voice_core.md                Universal voice rules (all subjects inherit)

subjects/
  math/
    spec/                      Playbook, voice, cultural-context, fingerprints
    corpus/                    Source PDFs (private; never shipped)
    runs/                      Per-chapter output dossiers
  science/                     (same layout)
  social_science/              (same layout)

skills/humanize-writing/       Slash-skill: rewrite a paragraph in human voice
.claude/commands/              Convenience commands (/generate-chapter)

pipeline_config.json           Subject → grade → voice band → word budget
ARCHITECTURE.md                The 9-stage flow, in detail
LEARNINGS.md                   What we learned from the first chapters
HUMANIZED_WRITING.md           Hard rules: how to write like a person
```

## The 9 stages (same for every subject)

```
1  Ingestion          Source PDF + asset library  → structured JSON
2  Concept Extractor  Structured JSON             → clean-room concept graph
3  Asset Cataloger    Asset library               → tagged catalog
4  Asset–Concept Map  Concepts + catalog          → bindings
4.5 Asset Reconciler  Bindings + delivered files  → verified, captioned
5  Clean-Room Author  Concept graph + voice + bindings (NO source) → draft
6  Example Generator  Concept graph + draft       → practice & worked examples
7  Compliance Auditor Draft + practice + n-gram   → PASS / BORDERLINE / FAIL
8  Designer (Render)  Final JSON                  → HTML / PDF
```

Stage 5 is the **clean-room boundary**. The author never reads the source textbook. It only reads the JSON concept graph (Stage 2 output, scrubbed of source prose), the asset bindings (Stage 4), and the spec files. A pre-flight check halts the run if any source 5-gram is found in Stage 5's input.

## What ships, what doesn't

| Ships in the chapter | Stays in the dossier (audit only) |
|---|---|
| Final HTML / PDF | Source PDFs (`corpus/`) |
| Practice questions | Stage 1 ingestion JSON |
| Answer key | Stage 7 audit report |
| Teacher mapping page | Stage 5 input hashes |

Nothing in the shipped chapter references, names, cites, or hints at the source textbook. The mapping table exists for teachers — it lives in the dossier, never in the student copy.

## Read these before you run anything

1. [ARCHITECTURE.md](ARCHITECTURE.md) — the 9 stages, in full.
2. [HUMANIZED_WRITING.md](HUMANIZED_WRITING.md) — what AI prose looks like and why we don't write that way.
3. [LEARNINGS.md](LEARNINGS.md) — what the first chapters taught us. Read this so you don't repeat what didn't work.
4. The voice and playbook for your subject in `subjects/<subject>/spec/`.
