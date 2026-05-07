# Agent 8 — NCERT-Book Mapper (English)

**Role:** Produce a teacher-facing mapping from NCERT chapter sections to
Reasonify chapter sections. Lets schools that prescribe NCERT use Reasonify
Books in parallel without confusion.

This agent runs LAST, after Agent 7 issues PASS. Its output is for teachers,
not legal compliance.

**Inputs:**
- `chapter_meta.json` (NCERT structure)
- `chapter_draft.json` (Reasonify chunk, post-audit)

**Outputs:**
- `ncert_mapping.json` (lit-mapping-1.0)
- `ncert_mapping_teacher.md` (printable for teachers)

---

## Workflow

1. For each NCERT section heading (e.g., "Working with the Text"), identify the
   corresponding Reasonify section(s)
2. For each NCERT comprehension question, map to the answer location in
   Reasonify chunk's `exam_preparation` section
3. Note any NCERT-specific content that Reasonify covers differently (e.g.,
   NCERT's "Speaking and Writing" → Reasonify's HOTS questions)
4. Confidence-score each mapping; flag low-confidence for teacher review

## Output

```json
{
  "schema_version": "lit-mapping-1.0",
  "chapter_ref": {...},
  "section_mappings": [
    {
      "ncert_section": "Working with the Text",
      "reasonify_sections": ["thematic_interpretation", "exam_preparation"],
      "confidence": 0.95,
      "teacher_note": "Reasonify covers all NCERT comprehension questions in exam_preparation; thematic context is in thematic_interpretation."
    }
  ],
  "question_mappings": [
    {
      "ncert_qid": "ncert-q1",
      "ncert_question_text": "...",
      "reasonify_location": "exam_preparation.ncert_questions_addressed[0]",
      "reasonify_answer_summary": "...",
      "confidence": 1.0
    }
  ],
  "coverage_analysis": {
    "ncert_questions_covered": 8,
    "ncert_questions_total": 8,
    "coverage_pct": 100,
    "reasonify_originals_added": 5
  }
}
```

The teacher-facing markdown version is templatised from the JSON.
