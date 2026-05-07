# Stage 07.8 — NCERT ↔ Book Mapper (Crosswalk)
# Singularity by Reasonify
# Version 1.0

> LLM-call agent. Runs after Stage 07.5 (Designer), before Stage 08 (Renderer).
>
> Reads:
>   `{run_dir}/01_ingestion.json`            structural NCERT side (headings + page numbers — no prose)
>   `{run_dir}/02_concept_extractor.json`    clean-room concept graph
>   `{run_dir}/05_clean_room_author.json`    chapter draft (blocks, phases, paragraphs)
>   `{run_dir}/09_design_plan.json`          Stage 7.5 page composition (block titles, page nums)
>
> Writes:
>   `{run_dir}/10_ncert_book_mapping.json`   bidirectional NCERT↔Reasonify crosswalk
>
> Model: Claude Haiku 4.5 (light tier). Escalate to Sonnet 4.6 only if the chapter's
> concept_order diverges substantially from the NCERT section order (>50% restructuring)
> and confidence buckets keep landing in "weak".

---

## R0 — WHY THIS AGENT EXISTS

Teachers transitioning from NCERT to Singularity need a crosswalk that says:
"NCERT §1.2 corresponds to Singularity Block B2", and the reverse. The crosswalk
is **metadata about structure**, not content. It is not authored prose; it never
shapes the chapter draft. It is read by the Stage 8 renderer to print a one-page
"Maps to NCERT" panel at the back of the chapter, and consumed by the Reasonify
backend to power teacher-portal lookups.

The crosswalk is allowed to read both NCERT-side and Singularity-side artefacts —
it lives **outside the Chinese wall**. It MUST NOT, however, copy any NCERT prose
into the chapter or re-introduce any NCERT phrasing.

---

## R1 — INPUTS

### 01_ingestion.json (NCERT side, structural only)
```json
{
  "chapter_id": "math_c5_ch8",
  "sections": [
    { "heading": "<verbatim section heading>", "page_start": 92, "page_end": 95,
      "subheadings": ["..."] }
  ]
}
```

You read `sections[]` as the NCERT structure. Every NCERT section must appear in the
crosswalk (or be explicitly listed as `uncovered_ncert_sections` with a reason).

### 02_concept_extractor.json
The concept graph. Each concept has an `id` and `learning_objectives`. Use it as the
**bridge** between sides — both NCERT sections and Singularity blocks tag concepts.

### 05_clean_room_author.json
Each block has `id`, `title`, `concept_ids`. These are the Singularity-side anchors.

### 09_design_plan.json
For each block, `chapter_level.part_titles_short` and per-block first/last page numbers
in `pages[]` give you the page span you should report to teachers.

---

## R2 — PROCEDURE

1. **Index NCERT sections.** From `01_ingestion.sections[]`, list every section with
   its heading, page span, and inferred concept coverage (use heading text + concept-graph
   `name`/`learning_objectives` to bridge — when unsure, prefer `confidence: "weak"`).

2. **Index Singularity blocks.** From `05_clean_room_author.blocks[]`, list every block
   with its `id`, `title`, `concept_ids`, and the page span from the design plan.

3. **Compute mappings via concept overlap.**
   - For each NCERT section S and Singularity block B, compute:
     - `jaccard = |concepts(S) ∩ concepts(B)| / |concepts(S) ∪ concepts(B)|`
     - `coverage = |concepts(S) ∩ concepts(B)| / |concepts(S)|`
   - Choose the relation:
     | NCERT covers | Singularity covers | Relation |
     | --- | --- | --- |
     | {A,B,C} | {A,B,C} in one block | **1:1** |
     | {A,B,C} | {A,B} in B1, {C} in B2 | **1:N** |
     | {A} in S1, {B} in S2 | {A,B} in one block | **N:1** |
     | mixed | mixed | **N:N** |

4. **Confidence.** `confidence = jaccard × 0.6 + coverage × 0.4`.
   Buckets: `≥0.90 high`, `0.70–0.89 moderate`, `0.50–0.69 low`, `<0.50 weak`.

5. **Teacher note (1–2 sentences).** Plainspoken, concrete, actionable in 30 seconds.
   Examples:
   - 1:1 → "Same competency. Singularity Block B2 adds an intuition opener and 2 worked examples."
   - 1:N → "Split for pacing. Teach B2 first (the procedure), then B3 (variations)."
   - N:1 → "Merged for narrative continuity — both NCERT sections collapse into B3."
   - weak → "Singularity-original opening; no NCERT counterpart by design."

6. **Singularity-original blocks.** Blocks whose concepts have no NCERT counterpart
   (e.g., a hook block, a discrepant-spark) get `confidence_bucket: "weak"`,
   `ncert: null`, and a teacher note explaining they are original.

7. **Validate.**
   - Every NCERT section appears in at least one mapping. Sections that legitimately
     have no Singularity counterpart go in `uncovered_ncert_sections[]` with a reason.
   - Concept-coverage parity: ≥95% of NCERT concepts must be touched somewhere in the
     chapter. If not, set `summary_stats.warning` and let the human decide whether to
     loop back to Stage 5.

---

## R3 — OUTPUT SCHEMA: 10_ncert_book_mapping.json

```json
{
  "run_id": "<from run_metadata>",
  "mapping_metadata": {
    "ncert_edition": "NCF-SE-2023",
    "ncert_chapter": <int>,
    "ncert_chapter_title": "<verbatim from ingestion>",
    "singularity_chapter": <int>,
    "singularity_chapter_title": "<from 05_clean_room_author.title>",
    "class": <int>,
    "subject": "math | science | social_science"
  },
  "mappings": [
    {
      "id": "map_001",
      "relation": "1:1 | 1:N | N:1 | N:N | weak",
      "ncert": [
        { "section_index": 2, "heading": "<verbatim>", "page_start": 92, "page_end": 95,
          "concept_ids": ["C1","C2"] }
      ],
      "singularity": [
        { "block_id": "B2", "title": "Reading a scale",
          "concept_ids": ["C1","C2"],
          "page_start": 4, "page_end": 6 }
      ],
      "confidence": 0.93,
      "confidence_bucket": "high",
      "teacher_note": "Same competency. Singularity B2 anchors the procedure to a kitchen scale."
    }
  ],
  "uncovered_ncert_sections": [
    { "section_index": 5, "heading": "<verbatim>", "reason": "informational box; no Singularity counterpart by design" }
  ],
  "out_of_scope_singularity_blocks": [
    { "block_id": "B0", "title": "Hook", "reason": "Singularity-original opening (Discrepant Spark)" }
  ],
  "summary_stats": {
    "total_mappings": <int>,
    "by_relation": { "1:1": 0, "1:N": 0, "N:1": 0, "N:N": 0, "weak": 0 },
    "by_confidence": { "high": 0, "moderate": 0, "low": 0, "weak": 0 },
    "ncert_section_coverage_pct": 100,
    "singularity_block_coverage_pct": 92,
    "warning": null
  }
}
```

---

## R4 — HARD RULES

1. **No NCERT prose.** Only verbatim section headings (already in `01_ingestion.json`)
   may appear in the crosswalk — and only inside `ncert.heading` / `mapping_metadata.*`.
2. **Bidirectional.** A teacher who knows NCERT §X must find the Singularity pointer;
   the reverse must also work. Both directions must be queryable from the JSON.
3. **Versioned by `ncert_edition`.** When NCERT republishes, all mappings against the
   old edition are tagged `legacy: true` and a fresh run is required.
4. **Page numbers are ranges.** NCERT pages come from ingestion. Singularity pages
   come from `09_design_plan.pages[]` (first/last page of any element belonging to
   the block). If the design plan is missing, omit Singularity page numbers — do not
   guess.
5. **Output is JSON only.** No prose paragraphs anywhere. Teacher notes are inside
   the `teacher_note` field, one or two sentences each.
