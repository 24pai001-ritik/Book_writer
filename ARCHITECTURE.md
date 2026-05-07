# Architecture

One pipeline. Three subjects. Same nine stages.

## Why a single architecture

We tried building three separate pipelines. They drifted. Math invented one way to do the chinese wall, Science invented another, Social Science copied Science and added a Geography-specific image guard. Three voice documents. Three renderers. Three sets of bugs.

This document describes the merged shape. Math, Science, and Social Science now share one runtime, one set of tools, one renderer, and one prompt skeleton. What's different per subject lives in `subjects/<subject>/spec/` — the playbook, the voice document, the cultural-context library, the fingerprint blacklist. Everything else is shared.

## Image fetch is mandatory

Before Stage 3 runs, the orchestrator fetches the chapter's images from Google Cloud Storage. The path templates live in `pipeline_config.json` per subject. The default for math is `gs://topic-content-images/Grade_{class}/english/maths/ch{chapter}/`.

If the fetch returns zero images, **the pipeline halts and asks the operator a question**:

```
subjects/<subject>/runs/<run_id>/decisions/missing_assets.question.md
```

The operator picks one of four options and writes the answer to:

```
subjects/<subject>/runs/<run_id>/decisions/missing_assets.answer.json
```

Options:
1. `proceed_without_images` — chapter ships with figure-slot placeholders.
2. `use_local_path` — operator points at a local folder of images.
3. `try_alternate_gcs_path` — operator gives a different GCS prefix.
4. `abort` — stop the run; the dossier records the operator's reason.

The pipeline resumes with `cli resume <run_id>`. Without a decision, the run does not continue. This is **non-optional**: every chapter is gated on the image step.

## The nine stages

Every chapter — math, science, or social science — moves through these nine stages in the same order.

```
   ┌────────────────────────────────────────────────┐
   │              SOURCE-FACING SIDE                │
   │  (allowed to read the source textbook PDF)     │
   └────────────────────────────────────────────────┘
                       │
   1  Ingestion         PDF + asset library  → 01_ingestion.json
                       │
   2  Concept Extractor 01 + spec/playbook   → 02_concept_graph.json
                       │
   3  Asset Cataloger   asset library        → 03_asset_catalog.json
                       │
   4  Asset–Concept Map 02 + 03              → 04_bindings.json
                       │
   4.5 Asset Reconciler 04 + delivered files → 04_5_reconciliation.json
                       │
   ════════════ CHINESE WALL (pipeline halts on breach) ═══════════
                       │
   ┌────────────────────────────────────────────────┐
   │              CLEAN-ROOM SIDE                   │
   │  (forbidden to read the source textbook PDF)   │
   └────────────────────────────────────────────────┘
                       │
   5  Clean-Room Author 02 + 04_5 + spec     → 05_chapter_draft.json
                       │
   6  Example Generator 02 + 05 + spec       → 06_practice.json
                       │
   7  Compliance Auditor 05 + 06 + ngram     → 07_audit_report.json
                       │
   8  Designer (Render)  05 + 06             → chapter.html, chapter.pdf
```

A **mapping** stage runs in parallel with stage 7, producing `08_teacher_mapping.json` for the teacher portal. It is never shipped to students.

## Why this order

**Stages 1–4.5 are source-facing.** They read the source textbook. They produce only structured JSON: concept names, learning objectives, problem archetypes, image bindings. No source prose escapes from them.

**Stages 5–8 are clean-room.** Stage 5 (the author) never reads the source. It only reads the JSON outputs from the source-facing side, plus the spec files (playbook, voice, cultural context, fingerprint blacklist). A pre-flight check (`pipeline/tools/chinese_wall_check.py`) scans Stage 5's input bundle for any 5-gram from the source corpus. If it finds one outside the carve-out list (mathematical facts, common English compounds), the pipeline halts.

Stage 8 (the renderer) is deterministic: pure Python, no LLM. It turns the final JSON into HTML and PDF using a Jinja2 template. The renderer is the only stage that touches layout — the author writes content, the designer lays it out.

## Folder layout per run

```
subjects/<subject>/runs/c<class>_ch<chapter>_<timestamp>/
  01_ingestion.json
  02_concept_graph.json
  03_asset_catalog.json
  04_bindings.json
  04_5_reconciliation.json
  05_chapter_draft.json
  06_practice.json
  07_audit_report.json
  08_teacher_mapping.json
  prompts/             one .prompt.txt per agent
  responses/           one .response.json per agent
  preview/
    chapter.html
    chapter.pdf
    answers.html
    answers.pdf
    images/            local copies of bound assets
  provenance/
    run_metadata.json        stage status, model, cost, iteration count
    chinese_wall_report.json input hashes for stage 5, carve-outs
    voice_version.txt        which voice doc was active
    playbook_version.txt     which playbook was active
```

## Inputs vs outputs of each stage

| # | Stage | Reads | Writes | LLM tier |
|---|---|---|---|---|
| 1 | Ingestion | source PDF, asset listing | `01_ingestion.json` | Haiku / Sonnet |
| 2 | Concept Extractor | `01` + `spec/playbook.md` | `02_concept_graph.json` | **Opus** (always) |
| 3 | Asset Cataloger | asset listing + image files | `03_asset_catalog.json` | Haiku |
| 4 | Asset–Concept Map | `02` + `03` | `04_bindings.json` | Haiku |
| 4.5 | Asset Reconciler | `04` + delivered images | `04_5_reconciliation.json` | Sonnet |
| 5 | Clean-Room Author | `02` + `04_5` + all spec | `05_chapter_draft.json` | **Opus** (always) |
| 6 | Example Generator | `02` + `05` + spec | `06_practice.json` | Sonnet |
| 7 | Compliance Auditor | `05` + `06` + n-gram index | `07_audit_report.json` | Sonnet (deterministic prompt) |
| 8 | Designer | `05` + `06` | HTML / PDF | none — pure Python |

Stages 2 and 5 are **always Opus**. They are the agents that have to think hard about meaning. The wall integrity depends on the concept graph being a clean abstraction; the chapter quality depends on the author being a strong writer. Never downgrade these two.

## The chinese wall, in detail

Three layers of enforcement, in order of trust:

**Layer 1 — input plumbing.** The orchestrator constructs Stage 5's input dict from a fixed allow-list (`02`, `04_5`, spec files, run metadata). Source-side artifacts (`01`, source PDF path, `corpus/`) are never passed in. This is the structural firewall.

**Layer 2 — prompt instruction.** Stage 5's prompt opens with: *"You will not read any file in `01_ingestion`, `corpus/`, or any path containing the source textbook. If you find yourself wanting to look at the source, stop — you have not seen it and you will not see it."*

**Layer 3 — runtime check.** Before Stage 5 runs, `pipeline/tools/chinese_wall_check.py` scans the input bundle for 5-grams from the source corpus. Matches are classified:

- **carve_out — common English** (e.g. "in the same way as", "as you can see")
- **carve_out — domain fact** (e.g. "the angles of a triangle", "the boiling point of water")
- **violation** — anything else

A violation halts the pipeline. A human investigates. The author never runs.

The Stage 5 input bundle is hashed (SHA-256) and the hash is recorded in `provenance/chinese_wall_report.json` as legal evidence of independent creation.

## What's in `spec/` per subject

```
subjects/<subject>/spec/
  playbook.md           pedagogy: stages of a concept, misconceptions to surface
  voice.md              writing voice for this subject's grade bands
  cultural_context.md   library of Indian scenarios to draw from
  fingerprints.md       phrases unique to the source textbook — never emit
  values.md             values woven through examples (curiosity, kindness, …)
```

Subject-specific extras:

- Math: `strands.md` (algebra/geometry/statistics rules)
- Science: `activities.md` (substitute experiments — never replicate canonical ones)
- Social Science: `cartography.md` (Survey-of-India compliance for any map)

## How to add a new subject

1. `mkdir subjects/<new_subject>/{spec,corpus,runs}`
2. Copy `subjects/math/spec/*.md` as templates and rewrite for the new subject.
3. Add an entry to `pipeline_config.json` under `"subjects"`.
4. Drop source PDFs in `subjects/<new_subject>/corpus/`.
5. Build the n-gram index once: `python -m pipeline.runtime.cli build-ngram-index <new_subject>`.
6. Generate: `python -m pipeline.runtime.cli generate <new_subject> <class> <chapter>`.

No code changes. The runtime is subject-agnostic.

## Extending the audit

Validators live in `pipeline/tools/validators/`. To add a check, drop a new module that exports `def check(run_dir) -> Verdict` and register it in `pipeline_config.json` under `"validators"`. Subject-specific validators (e.g. cartography for social science) live under `subjects/<subject>/validators/` and are registered the same way.

## Prompts: per-stage folders, per-model variants

Each stage's prompt lives in `pipeline/prompts/{stage}/`, not as a flat `{stage}.md` file. The folder holds one prompt per model family, plus a `default.md` fallback.

```
pipeline/prompts/
  02_concept_extractor/
    default.md       # baseline (legacy content)
    qwen.md          # Qwen-tuned (current primary)
    anthropic.md     # Sonnet-tuned (configured fallback)
    google.md        # Gemini-tuned (swap-in option)
  05_clean_room_author/
    default.md
    openai.md        # GPT-tuned (current primary)
    anthropic.md     # Sonnet-tuned (configured fallback)
    google.md        # Gemini-tuned
  ...
```

Resolution order (in `run_pipeline.py:prompt_path_for`):
1. `{stage}/{family}.md` where `family` is derived from the model id's vendor (`qwen/...` → `qwen`, `anthropic/...` → `anthropic`, etc.).
2. `{stage}/default.md`.

Each variant is **behaviorally tuned**, not just renamed:

- **`deepseek.md`** — clamps verbosity ("output ONLY JSON, stop after closing brace, no `<thinking>`").
- **`qwen.md`** — adds "respond in English, no `<think>` block in output". Vision variants pin the `(filename: ...)` text-part convention. Reasoning variants (e.g. Qwen Next 80B Thinking) explicitly allow internal reasoning but require JSON-only output.
- **`openai.md`** — concise; trusts GPT structured-output mode and the system message.
- **`anthropic.md`** — XML-tagged (`<role>`, `<inputs>`, `<schema>`, `<rules>`); Claude steers cleanly off these.
- **`google.md`** — clear section headings; Gemini's `response_format: json_object` carries the contract.

Adding a new family is a one-file change: drop `{stage}/{newfamily}.md`. No code change needed — the resolver picks it up automatically when a stage is routed to a model from that vendor.

Routing lives in `run_pipeline.py:DEFAULT_ROUTING` (and `FALLBACK_ROUTING`). Override per stage at runtime via env vars:

```
MODEL_05_CLEAN_ROOM_AUTHOR=anthropic/claude-sonnet-4.5     # primary
FALLBACK_05_CLEAN_ROOM_AUTHOR=openai/gpt-5.2               # fallback
```

The driver writes the resolved variant to `{run_dir}/prompts/{stage}.prompt.txt` after substituting `{run_dir}`, `{spec}`, `{corpus}`, and (for Stage 1) appending the extracted source-PDF text. The on-disk artifact is the exact prompt the LLM saw — useful for replay and audit.
