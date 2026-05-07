# RUN_CHAPTER — strict pipeline operator's prompt

You are running one chapter through the 9-stage pipeline. You are NOT shipping a run. You are authoring a chapter that happens to be produced through 9 stages. The distinction matters: a "complete" run with bad artifacts is a failure, not a deliverable.

## Inputs you will be given

A chapter folder, e.g. `subjects/<subject>/corpus/<source>.pdf` plus a subject + class + chapter number, OR an existing run id under `subjects/<subject>/runs/<run_id>/`.

## Step 0 — Pre-flight, before you touch any stage

Do all of these. If any one is skipped, you have already failed.

1. **Read the source PDF.** Use `pdftotext -layout` on Windows if `Read pages:` fails. You need the full text and the figure list. Note word count, section headings, every figure label and caption, every "Let's Explore" / "Don't Miss Out" / "Think About It" callout, every cross-discipline mention.
2. **Read every spec file under `subjects/<subject>/spec/`.** All of them: `voice.md`, `playbook.md`, `cultural_context.md`, `values.md`, `fingerprints.md`, `banned_phrases.md`, plus any `cartography.md`, `bridges.md`, `strands.md`, `domains.md`, or `strand_*.md` / `domain_*.md` for this chapter.
3. **Read `pipeline/voice_core.md` and `HUMANIZED_WRITING.md`.**
4. **Read `pipeline_config.json`.** Note the per-tag word budget, figure budget for the band, sentence-length window for the band, hard cap, floor.
5. **Look for an asset listing.** Check `subjects/<subject>/runs/<run_id>/00_asset_fetch.json` AND any `images/` directory under the run folder. If real images are present, the asset library is **not** invented — it is enumerated from disk.
6. **Read each stage prompt under `pipeline/prompts/<stage>/default.md` end to end before composing that stage's response.** Not the prior run's output — the actual prompt. Prior runs are not the spec; the prompts are.

If you find yourself thinking "I can copy the prior run's shape", stop. Prior runs may have skipped things you must do.

## Step 1 — Run `pipeline.runtime.cli generate <subject> <class> <chapter>`

This creates the run directory and writes `01_ingestion.prompt.txt`.

## Per-stage rules

For every stage, the loop is: read the prompt → look at the inputs the prompt names → compose the response → self-check against the prompt's hard rules → only then call `cli resume`.

### Stage 1 — Ingestion

- `images[]` must be populated from `00_asset_fetch.json` if it exists, or from the `images/` directory listing. Do not write `images: []` if real images are on disk.
- `figures[]` is verbatim labels and the first line of each caption from the source PDF. Read them off the PDF, do not paraphrase.
- Word count is real, computed from the extracted text.

### Stage 2 — Concept extractor

- Definitions are bullet lists of properties. Not sentences. Not paragraphs.
- Misconception codes follow `M.<SUBJECT>.<TOPIC>.<n>` and are unique within the chapter.
- The `title_canonical` opens with a moment or a question, never with a topic name.
- Scope notes are honest about what is in and out.

### Stage 3 — Asset cataloger

- The catalog enumerates **real images on disk**. The IDs match the actual filenames in `00_asset_fetch.json` / `images/`. No invented IDs.
- If you have 65 real images, the catalog has 65 entries.
- `subjects_visible` and `text_in_image` are read off the image itself (vision), not guessed from filename or position.
- Neutral tagging: "child in school uniform", not "happy child enjoying learning".

### Stage 4 — Asset–concept mapper

- Bind only what the chapter cannot teach without. Most assets will not be bound. That is correct.
- Honour the figure budget. Class 7-8 cap is 22.
- Hook concept must have a `phase: hook, role: critical` binding.
- Every binding's `what_this_image_shows_that_prose_cannot` is a specific pedagogical reason, not a description of the image.
- Every unbound asset is in `rejected[]` with a reason.

### Stage 4.5 — Asset reconciler

- Vision-verify every binding. The verdict is what the image actually shows, not what the binding claims.
- Geography hard block: any India map must show Aksai Chin, Arunachal Pradesh, K2K coast, Lakshadweep, Andaman & Nicobar as Indian. A violation halts the run.

### Stage 5 — Clean-room author (this is the chapter)

This is where most quality is won or lost. Read the entire stage 5 prompt and `voice_core.md` and `HUMANIZED_WRITING.md` again before drafting.

- **You do not read `01_ingestion.json` or the source PDF.** If you have already seen them, write from the concept graph and asset reconciliation only.
- **Open with a moment.** First paragraph is a person, place, small puzzle. Hook image is `role: critical` declared in `hook.asset_id`, within the first 200 words.
- **Write the Introduction.** A new top-level field `introduction.paragraphs` sits between the hook and B1. Two paragraphs, exactly: one tagged `introduction-why` (a real-world question this chapter helps the child answer, anchored to a named character / region from `cultural_context.md`, three to five sentences) and one tagged `introduction-capabilities` (three to five capability statements drawn from the concept graph's `learning_objectives`, written in second person as a small run inside the paragraph, never as a bulleted list, never opening with "in this chapter you will learn" or any near-cousin — the banned-phrase validator scans this section too). Word caps: `introduction-why ≤ 0.04 × source`, `introduction-capabilities ≤ 0.05 × source`. Stage 7's `introduction_presence` check FAILs the run if the section is missing or mistagged.
- **Use named callout subroles**, not generic `callout`. The renderer styles `discrepant-spark`, `notice-this`, `try-to-figure-it-out`, `watch-out`, `find-the-error`, `big-idea`, `block-challenge`, `let-s-explore`, `dont-miss-out`, `let-s-remember`, `predict`, `try-it-out`. Pick the one that fits.
- **Embed worked examples per block, not at the chapter end.** The seven-phase rhythm puts faded application as phase 5. If the playbook says examples live in `phase: example` of each block, they do — write them as `tag: example` paragraphs inside the block, with the wrong reading named first.
- **Cross-subject bridges where they earn their place** (per `playbook.md` "Cross-disciplinary bridges"). For history: geography of trade routes, economics of revenue, civics of governance. For geography: history of land use, economics of livelihood. Mark these paragraphs as `tag: bridge` if the schema allows; otherwise tag as `core` but the prose must explicitly call out the cross-discipline ("This is where the geography of the monsoon meets the economics of the empire").
- **Names rotate.** No all-male, all-Hindu, all-urban cast. Two named contemporary characters per chapter, drawn from `cultural_context.md` roster.
- **Specifics, always.** ₹40 not "some money". Tamil afternoon not "an Indian afternoon".
- **Voice rules are validators.** Mean sentence length in band, hard cap not exceeded, floor respected (5% carve-out), every paragraph of 3+ sentences has a connector, ≤40% short sentences.
- **No banned phrase or fingerprint.** Scan before submitting.
- **Per-tag word budget.** Compute totals before submitting. `core ≤ source_word_count × 1.0`, `callout ≤ × 0.04`, `summary ≤ × 0.06`, `intuition ≤ × 0.04`, `example ≤ × 0.08`. Going over is a FAIL, not a warning.
- **Close on a question or a small forward-pointing line.** Not "in this chapter we learned".

Self-check before resume: walk every paragraph, count words per tag, count sentences over hard cap, check connectors, scan banned phrases. Fix in place; do not ship known violations and hope the auditor mis-scores.

### Stage 6 — Example generator

- Worked examples here are *additional* practice for the back of the chapter, not a substitute for in-block worked examples.
- Every MCQ distractor maps to a misconception code. No random wrong numbers.
- Difficulty distribution 25/50/25 ±5%.
- One `think` question per chapter — open-ended, no single right answer.
- Voice continues from stage 5: same characters, same regions, same tone.

### Stage 7 — Compliance auditor

- Run the actual validator logic in your head, paragraph by paragraph, against the chapter draft. Do not write PASS without checking.
- A FAIL stops the run. Fix and re-resume with `--stop-after 07_compliance_auditor`.
- The auditor checks mechanical things. It does NOT check whether examples are embedded, whether subroles are varied, whether cross-subject bridges exist. You check those yourself; the auditor will not.

### Stage 7.5 — Designer (page composer)

This stage is critical and is where I (Claude) historically cut corners. Do not.

- Read `pipeline/prompts/07_5_designer/default.md` end to end. It is long for a reason.
- **No topic-boundary page breaks.** v3.1 spec line 6: new blocks begin on the same page where the prior block ended unless overflow forces it. Do not emit `"page_break_after": "always"` on every page.
- **Fill floor 85%** on every non-last page. Underfilled pages tail-fill from the next page.
- **Variety of placements.** Use `breakout-full` for hero callouts, `inline` for body figures, `full-page` only for the chapter opener hero, `breakout-half` for accent figures.
- **Floats need text to wrap around them.** A `track: float-left` or `float-right` figure placed immediately before (or anchored to) a clearing breakout — a worked-example or a callout, both of which are `clear: both` — leaves an empty side-gutter on the page. The renderer auto-demotes such figures to a centred `breakout` track and logs the decision in `09_render_manifest.json` under `fallback_decisions`, so it is safe to leave it to the renderer; but the cleaner plan declares `breakout` directly when it knows the next element clears.
- **Anchor pages first.** Identify the climactic worked example, the big-idea page, and the chapter summary. Reserve them as anchors before packing other content.
- **Working-memory budget**: ≤6 new elements per page (terms, formulas, named diagrams).
- 12-15 pages typical, 16 max. If the design wants more, demote first; do not split callouts or worked examples across pages.
- The output sets `self_audit.ready_for_render: true` only if you actually ran the audit.

If the orchestrator complains about a missing `pipeline/prompts/07_5_designer.md` flat file, fix the orchestrator (`pipeline/runtime/orchestrator.py:85` — fall back to `<stage>/default.md`). Do not bypass stage 7.5 with a mechanical Python script.

### Stage 7.8 — NCERT mapper

- Map every Singularity block to the NCERT section(s) it corresponds to.
- Honest about unmapped on either side: NCERT sections folded elsewhere, Singularity blocks with no NCERT counterpart.
- Each mapping has a teacher note explaining the pedagogical rationale.

### Stage 8 — Designer (renderer, deterministic)

- Pure Python. Runs immediately when called.
- If it crashes or warns, the input plan is wrong. Fix stage 7.5, do not patch the renderer.

## Step N — Render and review

After `cli render <run_id>`:

1. Open `preview/index.html` in a browser. Do not just check that the file exists.
2. Walk every page. Look for: missing images, unstyled callouts, worked examples bunched at the end, bland visual register, forced page breaks at every topic, cross-subject bridges absent.
3. Open the PDF and count printed pages. If it is more than ~20% over the design plan's `total_pages`, your plan is forcing breaks.
4. Read the audit summary. Note every WARN. Decide whether to fix or accept; if accept, write why in the run notes.

## What "done" means

Done is when:
- All 65 (or however many) real assets are in the catalog
- Every concept has a concept-graph entry, a clean-room block, an embedded worked example, and a practice item
- Every page in the print PDF is filled to 85-95%, no blank trailing whitespace
- Cross-subject bridges are visible in at least two blocks
- Callouts use named subroles and render in colour
- The PDF reads like a chapter from the same author who wrote the prior chapter, on a different day, talking to a different child

If any of these is missing, the run is not done, regardless of what the auditor says.

## Anti-patterns (things I have done; do not repeat)

- Writing `images: []` because you didn't open `00_asset_fetch.json`
- Inventing asset IDs that match real filenames by coincidence
- Tagging every callout `tag: callout` with no subrole
- Putting all worked examples in stage 6 instead of inside blocks
- Skipping cross-subject bridges because the playbook only mentions them once
- Writing a Python script to "satisfy" stage 7.5 instead of doing the LLM work
- Forcing a page break after every block
- Marking the auditor PASS without running its checks against the actual draft
- Calling the run done because `cli render` exited 0
