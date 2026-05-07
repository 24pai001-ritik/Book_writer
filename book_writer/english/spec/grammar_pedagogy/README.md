# English Grammar & Writing Pedagogy

> **Status:** V0.1 May 2026. Skeleton only. Phase 3 deliverable per
> `EXECUTION_PLAYBOOK.md`.

This is a **separate sub-pipeline** from the literary chapter pipeline.

Grammar/writing chunks differ from literary chunks in:
- No "author" — the topic IS the chunk (subject-verb agreement, tense
  consistency, paragraph structure)
- No "period/movement" — these are language-mechanics concerns
- No "thematic interpretation" — exposition + worked-example + practice
- Lower copyright risk — grammar examples are factual; no expression to
  protect

## Sub-pipeline architecture

The grammar sub-pipeline reuses:
- Voice Doc V1.0 (same English voice for instructional prose)
- Schema validation harness
- Provenance dossier
- N-gram screening (against NCERT grammar exercise text)

Distinct components needed:
- Grammar topic taxonomy (CBSE Cl 5–10 grammar curriculum)
- Worked-example template
- Practice-set generation rules

## Phase 3 sequencing

After literary Phase 2 ships ~80% of literary chapters, activate this
sub-pipeline. The literary team's voice doc + style discipline transfers
directly; the additional work is topic-by-topic exposition design.

## CBSE grammar curriculum reference

CBSE English Cl 5–10 grammar topics (per syllabus):
- Cl 5–6: parts of speech, sentence types, simple/compound/complex,
  active/passive, direct/indirect speech (introductory)
- Cl 7–8: tenses, modals, conjunctions, subordinate clauses,
  reported speech, voice
- Cl 9–10: error correction, transformation of sentences, gap filling,
  editing, integrated grammar in writing tasks (CBSE 2025 sample papers
  format)

## Literary specs interface

Even though grammar is a separate sub-pipeline, the literary pipeline
emits `vocabulary_glosses` and `exam_preparation` sections that
intersect grammar concerns. The grammar sub-pipeline reads these as
"used vocabulary" so it doesn't redundantly explain words already
covered.
