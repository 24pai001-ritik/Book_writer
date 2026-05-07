# Reasonify Pipeline — Documentation Index

This directory contains shared documentation that applies to both English
and Hindi pipelines.

## Files

- `architecture/system_overview.md` — top-level architecture diagram + 6-layer
  copyright-safety overview
- `legal/legal_framework.md` — Indian Copyright Act analysis, 8 verified
  precedents, §57 doctrine, "Reasonify chunk" terminology rule
- `pd_manifest/pd_authors.json` — global PD author registry (English + Hindi)
- `chapter_audit/chapter_status.json` — chapter-by-chapter audit with mode
  routing for Cl 5–10 NCERT English + Hindi textbooks

## External documents

The following exist outside this folder structure but are critical references:

### Reasonify deep-research deliverable (May 2026)

The single most important external document. Title:
*"Reasonify English & Hindi Literary Pipeline — Phases 1–3"*

Contains:
- 388 pedagogy rules across 22 strands (English 11, Hindi 12)
- 80 NCERT fingerprints (40 English + 40 Hindi)
- 14-publisher industry comparison (English + Hindi sides)
- 39-author PD manifest with verified URLs
- 5 deployable agent prompts with full JSON schemas
- Hindi Devanagari typography spec
- Hindi Voice Doc V1 outline (10 traits + 70/100 exemplars)
- Bhaavarth eligibility logic with §57 guard
- 5-stage detection cascade with Jahnavi test case (Kamala Nair "The Day
  the River Spoke" verbatim leak in prior content)

This deliverable is the source of truth for any rule the codebase implements
in summary form. When a spec file points to "the research deliverable," that's
this document.

### Audit table (2026)

Image: NCERT Hindi & English Textbooks Classes 5-10 Complete Chapter-wise
Copyright Audit (AY 2025-26). Color-coded:
- pink = Copyrighted
- green = PD-source-independently
- blue = NCERT-commissioned
- yellow = Borderline-PD-by-2031

This audit drives `_shared/chapter_audit/chapter_status.json`.

### Counsel's written opinion (TBD)

To be obtained in Phase 0 from one of: Saikrishna Associates / Anand and
Anand / Khaitan / Cyril Amarchand. Budget ₹15–40L. Required before Phase 2
scale.

When obtained, store in `_shared/legal/counsel_opinion_<YYYYMM>.pdf` (binary,
not committed to public repos).

## Folder structure

```
_shared/
├── architecture/
│   └── system_overview.md
├── legal/
│   ├── legal_framework.md
│   └── counsel_opinion_*.pdf  (added in Phase 0)
├── pd_manifest/
│   ├── pd_authors.json
│   └── README.md
├── chapter_audit/
│   ├── chapter_status.json
│   └── README.md  (this file's sibling)
└── docs/
    └── README.md  (this file)
```
