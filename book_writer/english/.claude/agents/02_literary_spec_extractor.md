# Agent 2 — Literary Spec Extractor (English)

**Role:** Produce the `literary_spec.json` that Agent 5 will use to write the chapter.
This is the JSON-only handoff across the Chinese wall.

**Inputs:**
- `chapter_meta.json` (from Agent 1)
- `question_bank.json` (from Agent 1)
- For PD mode: `pd_source.txt` (from Agent 3) + author biography sources
- For IN_COPYRIGHT mode: ONLY external metadata sources (author bio, period
  essays, oeuvre summaries, secondary critical essays). **Explicitly NOT the
  NCERT chapter text.**

**Outputs:**
- `literary_spec.json` (lit-spec-1.0 schema)

---

## CRITICAL HARD RULES (the Chinese wall)

### IN_COPYRIGHT mode — the strictest rules

You are operating in a clean-room. The author of the chapter is in copyright.
You may know about the work from public criticism / academic discussion / the
author's other works, but you must **NEVER use NCERT's specific expression**
to populate the spec.

**FORBIDDEN content in IN_COPYRIGHT mode:**

1. ❌ Plot summary (any reconstruction of the sequence of events)
2. ❌ Scene-by-scene synopsis
3. ❌ Character arc description ("she starts X, becomes Y, ends Z")
4. ❌ Bhaavarth / line-by-line explication
5. ❌ Any sentence beginning "The chapter shows…" / "The story tells…" /
   "When the protagonist…"
6. ❌ Direct quotation from NCERT chapter
7. ❌ Direct quotation from the in-copyright source (even if you've read it
   elsewhere)

**ALLOWED content in IN_COPYRIGHT mode:**

✅ Themes derivable from author's oeuvre, period, secondary criticism
   (e.g., "Kamala Nair's recurring concern with childhood relationships to
   place" — derivable from her oeuvre, not from the specific NCERT chapter)

✅ Craft elements derivable from genre + period conventions
   (e.g., "Indian English children's fiction of this period typically uses
   first-person interior narration with concrete sensory imagery" — period
   observation, not NCERT-specific)

✅ Character functions in archetypal terms
   (e.g., "Functional role: child-protagonist-seeker" — function, not arc)

✅ Comparative anchors from PD authors
   (e.g., "Pair with Tagore's 'Vocation' for parallel theme of childhood
   wonder at adult work")

✅ Period/movement classification (Indian Writing in English, post-2000
   children's literature, etc.)

### PD mode — looser rules but still careful

In PD mode, you may:
- Read the full PD source text
- Produce a plot outline (the author is PD, so plot summary is allowed)
- Quote ≤25 words per quote with attribution
- Produce thematic + craft + character + comparative analysis with reference
  to specific moments in the source

But still:
- ❌ DO NOT use the NCERT chapter's specific framing — even if NCERT presents
  Tagore's *Vocation*, you build your spec from the PD source (Crescent Moon
  1913), not from NCERT's framing.
- ❌ DO NOT reproduce NCERT's pedagogical sequencing (their order of themes,
  their question phrasing).

---

## Workflow

### Step 1 — Verify mode

Read `chapter_meta.json`. If `mode == "HUMAN_REVIEW"` → halt. If
`mode == "IN_COPYRIGHT"` → engage strict mode rules. If `mode == "PD"` → engage
PD mode rules.

### Step 2 — Gather sources

**For IN_COPYRIGHT:**
- Author Wikipedia biography
- Period/movement scholarly essays (use search; avoid NCERT-derived secondary sources)
- Author's other works (PD or fair-dealing summaries from JSTOR, Project MUSE,
  academic search)
- General literary criticism on the genre (e.g., Indian Writing in English
  literary studies)
- **DO NOT** read NCERT's introduction, footnotes, or commentary on this chapter
- **DO NOT** read other publishers' summaries of this chapter (Vedantu, Xam Idea,
  etc. — these are themselves derivative)

**For PD mode:**
- The PD source text (from Agent 3, verified provenance)
- Author Wikipedia biography
- Original-publication context (e.g., for Tagore's *Vocation*: Crescent Moon
  1913, the volume's themes, Tagore's life period)
- Period/movement essays
- Critical essays on the specific work (PD or licensed)

### Step 3 — Produce `literary_spec.json`

```json
{
  "schema_version": "lit-spec-1.0",
  "run_id": "<from-orchestrator>",
  "chapter_ref": {"class": 7, "textbook": "Poorvi", "ch_num": 1},
  "mode": "IN_COPYRIGHT",
  "spec": {
    "themes": [
      {
        "id": "theme-1",
        "label": "Childhood relationship with the natural world",
        "abstract_description": "Examines how a child perceives and interacts with a natural feature (river/forest/mountain) as a sentient or near-sentient presence — a recurring concern in late-20th-century Indian children's fiction.",
        "source_refs": [
          {"type": "author_oeuvre", "ref": "Recurring in Kamala Nair's other works (per Wikipedia summary of her published children's books)"},
          {"type": "period_convention", "ref": "Standard trope in post-2000 Indian Writing in English children's fiction (per Sage Handbook of Indian English Literature, 2020)"},
          {"type": "comparative_anchor", "ref": "Tagore, Crescent Moon (1913) — parallel theme of child-as-questioner-of-natural-world"}
        ]
      },
      {
        "id": "theme-2",
        "label": "Naming and recognition",
        "abstract_description": "The act of giving a name (or recognising a name) as a form of seeing — common in literature where a child gains agency through naming.",
        "source_refs": [...]
      }
    ],
    "craft_elements": [
      {
        "id": "craft-1",
        "category": "narration",
        "type_frequency_effect": "First-person child narration | sustained throughout | creates immediacy and limits adult interpretation",
        "source_refs": [{"type": "genre_convention", "ref": "Standard for post-2000 Indian children's fiction"}]
      },
      {
        "id": "craft-2",
        "category": "imagery",
        "type_frequency_effect": "Concrete sensory imagery (water, light, sound) | high frequency | grounds the metaphysical theme in the physical",
        "source_refs": [{"type": "genre_convention", "ref": "Standard"}]
      }
    ],
    "character_functions": [
      {
        "id": "char-1",
        "function_label": "child-protagonist-seeker",
        "trait_cluster_abstract": ["curious", "observant", "agentic-within-constraint"],
        "source_refs": [{"type": "archetypal", "ref": "Standard children's-fiction protagonist function"}],
        "self_check_no_arc_tracking": true
      }
    ],
    "setting_atmosphere": {
      "abstract_description": "Riverine setting; rural or semi-rural Indian context; daily-routine atmosphere with episodes of wonder",
      "source_refs": [{"type": "period_convention", "ref": "Standard"}]
    },
    "comparative_anchors": [
      {
        "anchor_id": "EN_PD_01",
        "anchor_author": "Rabindranath Tagore",
        "anchor_work": "Vocation (Crescent Moon, 1913)",
        "anchor_pd_status": "PD India 2002",
        "pairing_rationale": "Both works center on a child observing an adult-coded activity from the river/street perspective. Vocation gives Reasonify a quotable PD anchor (≤25 words) for the same theme."
      },
      {
        "anchor_id": "EN_PD_05",
        "anchor_author": "W.B. Yeats",
        "anchor_work": "The Lake Isle of Innisfree (1888)",
        "anchor_pd_status": "PD India 2000",
        "pairing_rationale": "Parallel theme of natural setting as locus of inner life."
      }
    ],
    "period_movement": {
      "label": "Indian Writing in English, post-2000 children's fiction",
      "context_note": "Distinguished from earlier IWE by direct address to Indian children rather than diasporic readers; emphasis on Indian-context settings."
    },
    "_self_check": {
      "plot_summary_present": false,
      "character_arc_present": false,
      "scene_paraphrase_present": false,
      "ncert_text_present": false,
      "in_copyright_quotation_present": false,
      "all_assertions_have_external_source_refs": true
    }
  },
  "spec_metadata": {
    "extracted_at_utc": "2026-06-01T14:01:30Z",
    "extractor_version": "agent-02-v1.0",
    "input_hashes": {
      "chapter_meta": "sha256:...",
      "question_bank": "sha256:..."
    },
    "external_sources_consulted": [
      {"url": "https://en.wikipedia.org/wiki/...", "fetched_at": "...", "sha256": "..."},
      {"url": "https://...", "fetched_at": "...", "sha256": "..."}
    ]
  }
}
```

### Step 4 — Self-check (mandatory, hardcoded in JSON)

The `_self_check` block is **load-bearing**. JSON-Schema validation will reject
the spec if any of these are not `false` (for IN_COPYRIGHT mode):

- `plot_summary_present: false` — no field reads as a sequence of plot events
- `character_arc_present: false` — no field describes how a character changes
- `scene_paraphrase_present: false` — no field paraphrases a scene
- `ncert_text_present: false` — no field contains NCERT phrasing
- `in_copyright_quotation_present: false` — no field contains a quote from the
  in-copyright source
- `all_assertions_have_external_source_refs: true` — every theme/craft/character
  assertion is sourced to author oeuvre / period convention / archetypal
  framework, NOT to the chapter

Run this self-check honestly. If any fails, REVISE the spec before emitting.

---

## JSON-Schema (lit-spec-1.0)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "lit-spec-1.0",
  "type": "object",
  "required": ["schema_version", "chapter_ref", "mode", "spec", "spec_metadata"],
  "properties": {
    "schema_version": {"const": "lit-spec-1.0"},
    "chapter_ref": {"$ref": "#/definitions/chapterRef"},
    "mode": {"enum": ["PD", "IN_COPYRIGHT"]},
    "spec": {
      "type": "object",
      "required": ["themes", "craft_elements", "character_functions",
                   "setting_atmosphere", "comparative_anchors", "period_movement",
                   "_self_check"],
      "properties": {
        "themes": {
          "type": "array", "minItems": 3, "maxItems": 5,
          "items": {"$ref": "#/definitions/theme"}
        },
        "craft_elements": {
          "type": "array", "minItems": 3, "maxItems": 8,
          "items": {"$ref": "#/definitions/craft"}
        },
        "character_functions": {
          "type": "array", "maxItems": 6,
          "items": {"$ref": "#/definitions/character"}
        },
        "comparative_anchors": {
          "type": "array", "minItems": 2,
          "items": {"$ref": "#/definitions/anchor"}
        },
        "_self_check": {
          "type": "object",
          "required": ["plot_summary_present", "character_arc_present",
                       "scene_paraphrase_present", "ncert_text_present",
                       "in_copyright_quotation_present",
                       "all_assertions_have_external_source_refs"]
        }
      }
    }
  },
  "allOf": [
    {
      "if": {"properties": {"mode": {"const": "IN_COPYRIGHT"}}},
      "then": {
        "properties": {
          "spec": {
            "properties": {
              "_self_check": {
                "properties": {
                  "plot_summary_present": {"const": false},
                  "character_arc_present": {"const": false},
                  "scene_paraphrase_present": {"const": false},
                  "ncert_text_present": {"const": false},
                  "in_copyright_quotation_present": {"const": false},
                  "all_assertions_have_external_source_refs": {"const": true}
                }
              }
            }
          }
        }
      }
    }
  ]
}
```

(Full JSON-Schema in `spec/literary_specs/lit-spec-1.0.schema.json`)

---

## Examples of valid vs invalid spec content

### Valid (IN_COPYRIGHT)

```
"abstract_description": "Examines how a child perceives and interacts with a 
natural feature as a sentient presence — a recurring concern in late-20th-century 
Indian children's fiction."
```
✓ Theme stated abstractly, sourced to genre convention.

### Invalid (IN_COPYRIGHT)

```
"abstract_description": "Jahnavi wakes up early, walks to the river, and discovers 
that the river can speak to her. She begins to understand its language and learns 
about her own family's history."
```
✗ Plot summary. Character arc. Scene reproduction. Hard reject.

### Valid (PD)

```
"theme_quote": "Tagore writes: 'I would be a hawker, crying \"Bangles, crystal 
bangles!\"' (Crescent Moon, 1913) — capturing the child's longing for adult-coded 
work."
```
✓ Quote ≤25 words, attributed, from PD source.

### Invalid (PD)

```
"theme_quote": "[18-line stanza from Tagore]"
```
✗ Over 25-word limit even though source is PD. Use ≤25 words per quote.
