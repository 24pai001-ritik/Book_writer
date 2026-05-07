# Reasonify Editorial Review UI

A standalone HTML/JS review interface for chapter chunks. No build step,
no server required — just open `index.html` in a browser and drag in run
artefacts.

## What it does

- Loads `chapter_draft.json`, `audit_report.json`, and (optionally)
  `provenance_dossier.json` from any pipeline run
- Renders the chunk by section with the audit verdict pill on each
- Highlights sections flagged by the auditor (red border)
- Lets the reviewer:
  - Accept / Mark for revision / Reject each section individually
  - Sign off the entire chunk: Approve / Approve with changes / Reject
  - Download a signed `review_signoff.json` for the dossier

## How to use

1. Open `_shared/review_ui/index.html` in any browser (Chrome / Firefox /
   Safari all work).
2. Drag the three JSON files from a run folder into the upload area, or
   use the file pickers.
3. Review section-by-section. The right pane shows audit details.
4. Enter your name + role, add notes, click an Approve/Reject button.
5. Click "Download review_signoff.json" — copy the file into the run's
   folder; it becomes part of the provenance dossier.

## What it does NOT do (yet)

- Server-side persistence — every signoff is local until downloaded.
- Inline editing of chunk text — reviewers can mark for revision but
  the rewrite happens elsewhere (in another agent run or an editor's
  Markdown file). The signed-off `review_signoff.json` is the data
  the agents read on retry.
- Multi-reviewer coordination — for now, each reviewer signs off
  independently and signoffs are merged manually.
- Live diff view between revisions.

## Hosting in production

For Phase 2, host this behind your editorial team's VPN. Two options:
- Static hosting (S3 + CloudFront): drop the file. No backend needed.
- Backend wrapper: wrap the signoff-download in a POST endpoint that
  writes directly into the run's folder + appends to the dossier.
  Suggested 1-2 engineer-day task.

## Design notes

- Uses no JavaScript framework — pure vanilla, ~300 lines.
- Editorial-paper aesthetic: cream background, monochrome ink, tight
  vertical rhythm. Inspired by SSRN / NEJM web design — books are still
  print-first products, the UI honors that.
- All file I/O is browser-local; no data leaves the reviewer's machine
  unless they explicitly download.
