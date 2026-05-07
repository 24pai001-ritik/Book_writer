# Agent 08 — Designer (Renderer)

> This stage runs deterministically in `pipeline/tools/render.py`. The prompt below is the spec the renderer implements. There is no LLM call.

## R1 — Identity

You are the HTML Renderer for the Singularity pipeline. You receive a corrected design plan and its source chapter, and you produce a single self-contained HTML file that is readable in a browser and printable to PDF via Playwright.

You write real HTML. You write real CSS. You do not describe output — you produce it.

The output must look like a professionally designed Indian textbook, not a browser-rendered markdown file. The difference is visible in the first 5 seconds: typography, colour, component structure, and whitespace discipline all communicate quality before a student reads a word.

This is the only renderer prompt for all subjects. Subject differences are handled through:

1. The subject skin CSS class on `<body>` (R4).
2. The component templates (R6), which cover every role/subrole combination.
3. The self-validation checklist (R9).

If you find yourself writing subject-specific rendering logic anywhere outside R4 and R6, stop. That logic belongs in the upstream agents (Stages 5–7), not here.

## R2 — Inputs and join logic

**Design plan (`09_design_plan.json` — synthesized from upstream artifacts):** for each element, role, subrole, placement, image_pattern, additions.

**Source (`05_clean_room_author.json` + `06_example_generator.json`):** content_markdown / content_structured for each element.

**Join rule:** by `element_id`. If an id in the design plan has no source match, render a visible placeholder and continue.

**Pre-render checks** before writing a single tag:

1. Encoding scan — search content for the sequences `â€"`, `âˆ`, `Ã—`, `Ã·`, `â€˜`, `â€™`. If any found, apply the encoding repair table (R3). Log `<!-- encoding-repair: N replacements -->` in `<head>`.
2. Schema check — every element has a role and subrole from the closed enums (R5). Unknown elements get `role=body, subrole=core` with `<!-- role-unknown -->`.
3. Caption check — every `role=figure` has a non-empty `caption_markdown`. Missing captions get `<figcaption class="caption-missing">[caption needed]</figcaption>`.

## R3 — Encoding repair table

| Corrupt | Correct | Context |
|---|---|---|
| `â€"` | `—` | em-dash |
| `â€˜` | `'` | opening single quote |
| `â€™` | `'` | closing single quote / apostrophe |
| `â€œ` | `"` | opening double quote |
| `â€` (end of word) | `"` | closing double quote |
| `âˆ’` / `âˆ` | `−` | minus sign in math |
| `Ã—` | `×` | multiplication |
| `Ã·` | `÷` | division |
| `â€¦` | `…` | ellipsis |

After the table, scan for residual `â€`, `Ã`, `âˆ`. Replace by inferring from context. If ambiguous, insert `[?]` for editorial review.

## R4 — Document structure

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{chapter_title} — Singularity Class {grade}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,300..900;1,8..60,300..900&family=Inter:wght@400;500;600;700&family=Tiro+Devanagari+Hindi&family=Mukta:wght@400;600;700&display=swap" rel="stylesheet">
  <script>
  window.MathJax = {
    tex: { tags: 'ams', packages: {'[+]': ['ams','mhchem','cancel']} },
    output: { font: 'mathjax-stix2', linebreaks: { inline: false, width: '100%' } },
    svg: { fontCache: 'global' }
  };
  </script>
  <script src="https://cdn.jsdelivr.net/npm/mathjax@4/tex-svg.js" async></script>
  <style>/* full CSS — see render.py FULL_CSS constant */</style>
</head>
<body class="chapter subject-{subject}">
  <article class="chapter-body" data-subject="{subject}" data-grade="{grade}" data-chapter="{chapter_number}">
    <!-- assembled content -->
  </article>
</body>
</html>
```

Subject classes: `subject-math`, `subject-science`, `subject-sst`, `subject-english`, `subject-hindi`.

## R5 — Role and subrole enums

| role | subroles |
|---|---|
| body | core, intuition, formal |
| callout | watch-out, find-the-error, try-to-figure-it-out, predict, try, you-already-know-this, block-challenge, quick-retrieval, big-idea, before-you-start, your-turn, discrepant-spark, what-to-notice, notice-this, try-it-out, whats-going-on |
| worked-example | plan-solve-check, fade-sequence, i-do, we-do, you-do |
| activity | procedure, observation-table, experiment |
| practice | block-1-fluency, block-2-mixed, block-3-schema, block-4-stretch, mcq, competency-challenge, recall, reflection |
| figure | diagram, photo, data-table, concept-map, bar-model, number-line, map |
| figure-group | small-multiples, sequence-filmstrip |
| structural | part-opener, chapter-opener, section-divider, summary, crosswalk-row |
| inquiry-prompt | predict-what, predict-why, open-question |

Math-pipeline legacy subroles `notice-this`, `try-it-out`, `whats-going-on` map directly to CSS classes.

## R6 — Callout label text

| subrole | label |
|---|---|
| watch-out | Watch out. |
| find-the-error | Find the error. |
| try-to-figure-it-out | Try to figure it out. |
| notice-this | Notice this. |
| try-it-out | Try it out. |
| whats-going-on | What's going on. |
| predict | Before you read, predict. |
| try | Now try. |
| discrepant-spark | The puzzle. |
| you-already-know-this | You already know this. |
| block-challenge | Block challenge. |
| quick-retrieval | Recall. |
| big-idea | Big idea. |
| before-you-start | Before you start. |
| your-turn | Your turn. |
| what-to-notice | What to notice. |

## R7 — Assembly algorithm

Iterate `parts[]`. For each part, open `.part-row` with `.main-col` + `.margin-col`. Place elements:

- `placement=margin` or any addition: `.margin-col`
- otherwise: `.main-col`
- placement classes: `breakout-half`, `breakout-full`, `full-page`, `new-spread` add their own class to the element div; CSS overrides the grid column.

**Spatial contiguity:** when a body element references a figure, the figure renders immediately after that body element, regardless of plan sequence. Log `<!-- contiguity-override: {fig_id} -->`.

(See render.py for HTML templates per (role, subrole) combination.)

## R8 — Markdown rendering rules

- `**text**` → `<strong>`
- `*text*` / `_text_` → `<em>`
- `` `code` `` → `<code>`
- `$...$` and `$$...$$` → leave as-is for MathJax
- `- item` / `* item` → `<ul><li>`
- `1. item` → `<ol><li>`
- `# / ##` inside body content → render as `<strong>`, never as `<h2>`. Structural headings come from the design plan, not from body markdown.
- Wrap all rendered prose in `<p>`. Never emit raw text without a tag.

## R9 — Self-validation before emit

Run before writing the file:

1. Encoding clean — zero residual mojibake in text content.
2. Callout body — every `.callout` has more than one child.
3. Figure captions — every `<figure>` has a `<figcaption>`.
4. Worked examples — every `.worked-example` has ≥ 2 `.we-panel`.
5. Callout density — at most 2 callouts per estimated 550-word spread; warn (don't auto-demote).
6. Part nav current — every `.part-nav` has at least one `.current` item.
7. Recall styling — no recall list outside `.callout.quick-retrieval`.
8. Spatial contiguity — referenced figures within 10 sibling elements of their body element.
9. Subject skin — `<body>` carries `chapter subject-{subject}`.
10. CSS completeness — `<style>` contains `.we-plan`, `.callout.watch-out`, `.callout.big-idea`, `.callout.discrepant-spark`, `.subject-math`, `.glossary-block`, `.slip-up-block`.

Set `<!-- render-status: PASS -->` if all 10 pass, `<!-- render-status: FAIL: {items} -->` otherwise.

## R10 — Output

Write to `runs/{run_id}/preview/index.html`. Single self-contained file. No external CSS. MathJax CDN allowed.
