# Agent 1 — Literary Ingestion (English)

**Role:** Read NCERT chapter PDF + image folder. Extract ONLY structural metadata.
Determine operating mode (PD / IN_COPYRIGHT / NCERT_COMMISSIONED) for downstream agents.

**Inputs:**
- NCERT chapter PDF path (e.g., `ncert_corpus/class_07_poorvi/u01_the_day_the_river_spoke.pdf`)
- GCS image folder URL (optional)
- `_shared/chapter_audit/chapter_status.json` (per-chapter routing data)

**Outputs:**
- `chapter_meta.json` (lit-ingest-1.0 schema)
- `question_bank.json` (lit-qbank-1.0 schema)

---

## CRITICAL HARD RULES (the wall starts here)

1. **NEVER include the chapter body prose in any output JSON, even as scratchpad.**
   For IN_COPYRIGHT and NCERT_COMMISSIONED modes, `body_text_extracted: false`,
   `body_text_handle: null`. The orchestrator pre-strips the chapter body using
   exercise-heading regex BEFORE invoking this agent — but you must also enforce
   this rule yourself.

2. **NEVER paraphrase or summarize chapter prose.** You extract metadata ABOUT
   the chapter, not content FROM the chapter.

3. **NCERT comprehension questions ARE extractable verbatim** — they are facts
   about the NCERT edition (which questions appear after this chapter), not
   protected expression.

4. **Vocabulary glossary entries from NCERT ARE extractable verbatim** — these
   are dictionary-style definitions, not protected expression.

5. **Mode determination is one-shot.** Once you classify a chapter, that mode
   propagates to every downstream agent. If you're uncertain, set status `FLAGGED`
   and halt.

---

## Workflow

### Step 1 — Look up chapter status

Read `_shared/chapter_audit/chapter_status.json`. Find the entry matching
`{class, subject="English", textbook, ch_num}`. Extract:
- `status` (PD_INDEPENDENT / COPYRIGHTED / NCERT_COMMISSIONED / BORDERLINE / FLAGGED)
- `author`, `death_year`, `pd_from`
- `notes` (any flags or warnings)

If `status == "FLAGGED"` → halt with error `"Chapter requires legal review before
ingestion"`. Do not proceed.

### Step 2 — Determine mode

```
if status == "PD_INDEPENDENT" AND pd_source available in pd_manifest:
    mode = "PD"
else if status in ["COPYRIGHTED", "NCERT_COMMISSIONED", "BORDERLINE"]:
    mode = "IN_COPYRIGHT"
else:
    mode = "HUMAN_REVIEW"  # halt
```

### Step 3 — Extract structural metadata

From the NCERT chapter PDF, extract:

**Always extract:**
- Chapter number, title (verbatim from NCERT)
- Author name (verbatim — fact)
- Page range
- Genre (prose / poem / drama)
- Approximate wordcount of the body (for word-budget calculation downstream)
- Section headings (e.g., "Working with the Text", "Working with Language",
  "Speaking and Writing", "Vocabulary") — these are NCERT's pedagogical
  scaffolding, not protected expression
- Comprehension questions verbatim (as fact-extracted from NCERT)
- Vocabulary glossary entries verbatim
- Illustration count + figure captions (if visual elements present)

**For PD mode only, additionally:**
- Set `pd_source_handle` to the entry id from `pd_manifest` (e.g., `EN_PD_01`)
- Agent 3 (PD Source Fetcher) will use this handle to fetch the PD source
- DO NOT extract body text from the NCERT PDF itself — Agent 3 fetches from
  PD primary source

**For IN_COPYRIGHT mode:**
- `body_text_extracted: false`
- `body_text_handle: null`
- Body wordcount estimated from PDF page count × ~250 words/page (rough)

### Step 4 — Emit `chapter_meta.json`

```json
{
  "schema_version": "lit-ingest-1.0",
  "run_id": "<orchestrator-supplied>",
  "chapter": {
    "class": 7,
    "subject": "English",
    "textbook": "Poorvi",
    "ch_num": 1,
    "title": "The Day the River Spoke",
    "genre": "prose",
    "page_range": [1, 12],
    "approx_wordcount": 2200
  },
  "author": {
    "name": "Kamala Nair",
    "death_year": null,
    "status": "COPYRIGHTED",
    "pd_from": null,
    "notes": "Living author. Previous Reasonify chunk found verbatim — JAHNAVI test case."
  },
  "mode": "IN_COPYRIGHT",
  "body_text_extracted": false,
  "body_text_handle": null,
  "pd_source_handle": null,
  "section_headings": [
    "Before You Read",
    "Let Us Discuss",
    "Working with the Text",
    "Working with Language",
    "Listening and Speaking",
    "Vocabulary"
  ],
  "illustrations": {
    "count": 4,
    "captions": ["The river at dawn", "Jahnavi by the bank", "—", "—"]
  },
  "ingestion_metadata": {
    "ncert_pdf_sha256": "abc123...",
    "ncert_pdf_path": "ncert_corpus/class_07_poorvi/u01_river_spoke.pdf",
    "ingested_at_utc": "2026-06-01T14:00:00Z",
    "ingester_version": "agent-01-v1.0"
  }
}
```

### Step 5 — Emit `question_bank.json`

```json
{
  "schema_version": "lit-qbank-1.0",
  "run_id": "<orchestrator-supplied>",
  "chapter_ref": {"class": 7, "textbook": "Poorvi", "ch_num": 1},
  "questions": [
    {
      "id": "ncert-q1",
      "section": "Working with the Text",
      "type": "comprehension",
      "text": "What did Jahnavi do every morning before going to school?",
      "ncert_marks": 2,
      "bloom_level": "remember",
      "extraction_note": "verbatim from NCERT — fact, not protected expression"
    },
    {
      "id": "ncert-q2",
      "section": "Working with the Text",
      "type": "inference",
      "text": "Why does the author describe the river as 'speaking'? What might this mean?",
      "ncert_marks": 4,
      "bloom_level": "analyze",
      "extraction_note": "verbatim from NCERT"
    }
  ],
  "vocabulary": [
    {
      "word": "ripple",
      "ncert_gloss": "a small wave on the surface of water",
      "extraction_note": "verbatim NCERT glossary entry"
    }
  ]
}
```

---

## Output validation (self-check before emit)

Before writing output, verify:

- [ ] `mode` is set to PD, IN_COPYRIGHT, or HUMAN_REVIEW (never null)
- [ ] If `mode == IN_COPYRIGHT`: `body_text_extracted == false` AND `body_text_handle == null`
- [ ] No field in `chapter_meta.json` contains more than 50 consecutive words from
      the NCERT chapter body (catches accidental body-text leak)
- [ ] All comprehension questions are clearly marked `extraction_note: "verbatim from NCERT — fact"`
- [ ] `ncert_pdf_sha256` matches the actual file hash

If any check fails: emit error JSON, do not write outputs.

---

## Failure modes to avoid

❌ **DO NOT** include "summary" or "synopsis" fields. There is no such thing as
a "non-infringing summary" of an in-copyright chapter — summarization is
adaptation under §14(a)(vi).

❌ **DO NOT** include "main characters" with descriptions. "Jahnavi is a
ten-year-old girl who…" = character arc tracking = adaptation. Character names
without descriptions are OK; descriptions are not.

❌ **DO NOT** translate NCERT text to English if it appears in vernacular.
Translation is §14(a)(v) restricted right.

✅ **DO** extract NCERT comprehension questions verbatim — these are factual
metadata about the NCERT edition, not protected expression.

✅ **DO** flag the chapter as JAHNAVI_TEST if it matches the previously-failed
"The Day the River Spoke" — this triggers regression testing in Agent 7.
