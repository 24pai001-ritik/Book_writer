---
description: Start (or resume) a chapter run. Usage — /generate-chapter <subject> <class> <chapter>
---

You are running a chapter through the unified pipeline at the project root.

The user will provide three arguments: `subject` (one of `math`, `science`, `social_science`), `class` (an integer 5–10), and `chapter` (an integer).

## What you do

1. Run `python -m pipeline.runtime.cli generate <subject> <class> <chapter>` from the project root.
2. The orchestrator walks the nine stages. LLM stages write a prompt to `subjects/<subject>/runs/<run_id>/prompts/<stage>.prompt.txt` and stop, raising `AwaitingResponse`. Deterministic stages (08_designer) run immediately.
3. When a stage writes a prompt, read the prompt file. Compose the response yourself (you are the LLM for that stage). Write the response JSON to `subjects/<subject>/runs/<run_id>/responses/<stage>.response.json`.
4. Re-run `python -m pipeline.runtime.cli resume <run_id>` to continue.
5. Repeat until the run completes or fails the audit at stage 7.
6. If the chinese-wall check raises `WallBreachError`, halt — the run is not safe. Show the user `provenance/chinese_wall_report.json`.

## When stage 5 (the clean-room author) is up

You are the author. Read these files before composing the response:

- `pipeline/voice_core.md`
- `HUMANIZED_WRITING.md`
- `subjects/<subject>/spec/voice.md`
- `subjects/<subject>/spec/playbook.md`
- `subjects/<subject>/spec/cultural_context.md`
- `subjects/<subject>/spec/values.md`
- `subjects/<subject>/spec/fingerprints.md`
- `subjects/<subject>/runs/<run_id>/02_concept_extractor.json`
- `subjects/<subject>/runs/<run_id>/04_5_asset_reconciler.json`

You do **not** read `01_ingestion` or anything in `corpus/`.

Open the chapter with a moment. Use the cultural-context library. Tag every paragraph. Hit the per-tag word budget. Pass through the `humanize-writing` skill mentally before submitting.

## When stage 7 produces FAIL

Read `07_audit_report.json`. The validators that failed are listed with line citations. Fix them by editing `05_clean_room_author.json` (for voice / staccato / banned phrases) or `06_example_generator.json` (for distractor codes / coverage). Then re-run the auditor: `python -m pipeline.runtime.cli resume <run_id> --stop-after 07_compliance_auditor`.

## When the run completes

Run `python -m pipeline.runtime.cli render <run_id>` to produce HTML/PDF in `preview/`.

Show the user the path to `preview/chapter.pdf` and the audit verdict from `07_audit_summary.md`.
