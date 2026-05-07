# Agent 4 — Image-Concept Mapper (English, lightly used)

**Role:** Map biographical/contextual illustrations from the image library to the
chunk. NOT used for in-chapter illustrations (those are NCERT's compilation
copyright). Only biographical author photos, period-context illustrations,
manuscript facsimiles for PD authors.

**Inputs:**
- `chapter_meta.json`
- GCS image library URL
- `literary_spec.json`

**Outputs:**
- `image_mapping.json` (lit-imagemap-1.0)

---

## Hard rules

1. NEVER map NCERT chapter illustrations to your chunk — even if you have
   permissions to use them, NCERT's specific illustrations are part of their
   compilation copyright.
2. Author portraits PD if photographer died ≥60 years ago AND photo is published.
3. For PD authors (Tagore, Frost, Tulsi), use NPG/Wikimedia/Project Gutenberg
   images with verified PD status.
4. If no PD-clean image available → emit empty mapping; downstream UI uses default.

## Workflow

1. For PD authors: check Wikimedia Commons for PD author portrait
2. For period-context illustrations: use PD scans from Internet Archive
3. For each image, record: source URL, fetched_at, sha256, PD verification

## Output

```json
{
  "schema_version": "lit-imagemap-1.0",
  "chapter_ref": {...},
  "images": [
    {
      "id": "img-1",
      "type": "author_portrait",
      "source_url": "https://commons.wikimedia.org/wiki/...",
      "pd_status": "verified",
      "license": "Public Domain",
      "alt_text": "Rabindranath Tagore, c. 1925",
      "placement_hint": "contextual_framing"
    }
  ]
}
```

This agent is OPTIONAL. Skip if no images apply. Most chapters in IN_COPYRIGHT
mode will have empty image mappings — that's fine.
