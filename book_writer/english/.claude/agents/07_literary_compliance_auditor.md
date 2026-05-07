# Agent 7 — Literary Compliance Auditor (English)

**Role:** The gate. ANY failed check = REJECT. Run all 10 checks (C1-C10) every
time. Run the 5-stage detection cascade end-to-end on every chunk.

**Inputs:**
- `chapter_draft.json` (from Agent 5)
- `chapter_meta.json` (from Agent 1)
- `literary_spec.json` (from Agent 2)
- `pd_source.txt` + provenance (PD mode)
- `ngram_index/` (Phase-0 built)
- `spec/voice/english_voice_v1.md`
- `spec/fingerprints/ncert_english_fingerprints.json`

**Outputs:**
- `audit_report.json` (audit-report-1.0 schema)
- `audit_summary.md` (human-readable)
- Verdict: `PASS | BORDERLINE | FAIL`

---

## The 10 checks (every one fires every run)

### C1 — Schema/Structure check

- [ ] `chapter_draft.json` validates against `prose-chunk-1.0` JSON-Schema
- [ ] All 9 sections present in order
- [ ] Banner present with exact string (IN_COPYRIGHT mode mandatory)
- [ ] `chapter_metadata.mode` matches Agent 1's determination
- [ ] `_self_check` block present with all required keys

**FAIL → HARD REJECT, return to Agent 5**

### C2 — Wordcount budget

```python
ncert_wordcount = chapter_meta["chapter"]["approx_wordcount"]
chunk_wordcount = sum_wordcount(chapter_draft)  # all sections
ratio = chunk_wordcount / ncert_wordcount
assert ratio <= 1.20, f"Wordcount ratio {ratio:.2f} exceeds 1.20"

# Per-section caps
for section, cap_factor in [
    ("contextual_framing", 0.18),
    ("thematic_interpretation", 0.30),
    ("craft_analysis", 0.22),
    ("character_interpretation", 0.15),
    ("setting_and_atmosphere", 0.10),
    ("comparative_analysis", 0.07),
    ("vocabulary_glosses", 0.02),
    ("exam_preparation", 0.05),
]:
    section_wc = wordcount(chapter_draft[section])
    assert section_wc <= ncert_wordcount * cap_factor * 1.10  # 10% slack
```

**FAIL → HARD REJECT (wordcount runaway is a voice + safety problem)**

### C3 — N-gram overlap (Stage 1 of cascade)

Hash-based n-gram lookup against the in-copyright NCERT corpus. Computed on
the chunk's prose body (excluding quotation blocks marked as PD-attributed).

- **5-gram match against in-copyright corpus** = HARD BLOCK
- **8-gram match anywhere** (including PD corpus) = HARD BLOCK
- **5-gram chain within 200-character window** = SOFT WARN

```python
from collections import Counter
import hashlib

def ngrams(text, n):
    tokens = tokenize(text)  # whitespace + punct strip
    return [" ".join(tokens[i:i+n]) for i in range(len(tokens)-n+1)]

def gram_hashes(grams):
    return {hashlib.sha256(g.encode("utf-8")).hexdigest()[:16] for g in grams}

# Load corpus index (hash-only, never source text)
in_copyright_5gram_hashes = load("ngram_index/in_copyright_5gram.bloom")
all_corpus_8gram_hashes = load("ngram_index/all_corpus_8gram.bloom")

chunk_5grams = gram_hashes(ngrams(chunk_prose, 5))
chunk_8grams = gram_hashes(ngrams(chunk_prose, 8))

intersect_5 = chunk_5grams & in_copyright_5gram_hashes
intersect_8 = chunk_8grams & all_corpus_8gram_hashes

if intersect_5:
    return "HARD_BLOCK", f"5-gram NCERT match: {len(intersect_5)} hits"
if intersect_8:
    return "HARD_BLOCK", f"8-gram any-corpus match: {len(intersect_8)} hits"
```

**Implementation note:** corpus index stores only hashes (Bloom filters), never
source text. This satisfies §14(a)(i) — we never store reproductions of
copyrighted material.

### C4 — Cosine similarity (Stage 2 of cascade)

```python
from sentence_transformers import SentenceTransformer
import numpy as np

model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
chunk_embedding = model.encode(chunk_prose, normalize_embeddings=True)

# Load corpus embeddings (FAISS index)
faiss_index = load("ngram_index/in_copyright_faiss.index")
distances, _ = faiss_index.search(chunk_embedding.reshape(1, -1), k=10)
max_cosine = 1 - distances[0][0]  # FAISS L2 → cosine for unit vectors

if max_cosine > 0.92:
    return "HARD_BLOCK", f"Cosine similarity {max_cosine:.3f} > 0.92"
elif max_cosine > 0.85:
    return "FLAG", f"Cosine similarity {max_cosine:.3f} > 0.85"
```

**Why two thresholds:** 0.85 catches heavy paraphrase that may be coincidental;
0.92 is near-certain copying.

### C5 — Plot-similarity LLM judge (Stage 3 of cascade)

```
INPUT to judge LLM:
- chunk's narrative-beat structure (5-7 functional beats extracted from
  thematic + character + setting sections — NOT NCERT prose)
- NCERT chapter's narrative-beat structure (from chapter_meta — generic, no
  NCERT prose, just abstract beats)

PROMPT:
"Compare these two beat structures. Classify:
 - 'mirror' if ≥80% beats appear in same functional order with same protagonist arc
 - 'derivative' if 50-79% beat overlap or same arc reordered
 - 'unrelated' if <50% overlap"
```

**Verdicts:**
- `mirror` → HARD BLOCK
- `derivative` → FLAG (human review)
- `unrelated` → PASS

**Calibration** (from research): Jahnavi test case fires `mirror` with 0.97 confidence.

### C6 — Character-similarity LLM judge (Stage 4 of cascade)

```
INPUT:
- chunk's character function profiles
- NCERT chapter's character function profiles (extracted ABSTRACTLY by Agent 1
  — function labels only, not arc descriptions)

PROMPT:
"Compare these character profiles on:
 - function (protagonist/foil/mentor/etc.)
 - trait cluster (curious/stoic/agentic/etc.)
 - motivation
 - narrative_impact
 - agency_axis (high/medium/low)
 - transformation_arc"

Classify:
 - 'identical-functional-twin' if same function + ≥75% trait overlap +
   same motivation + same arc
 - 'functional_overlap_ok' if similar function but different traits/motivation"
```

**Verdicts:**
- `identical-functional-twin` → HARD BLOCK
- `functional_overlap_ok` → PASS

### C7 — Triple-overlap check (Stage 5 of cascade)

```python
theme_overlap = jaccard(chunk_themes_abstract, ncert_themes_abstract)
plot_overlap = lcs_ratio(chunk_beats, ncert_beats)
setting_overlap = jaccard(chunk_setting_traits, ncert_setting_traits)

if (theme_overlap > 0.7) and (plot_overlap > 0.7) and (setting_overlap > 0.7):
    return "HARD_BLOCK", "Triple-overlap: theme+plot+setting all >0.7"
```

Per the idea-expression doctrine, any single axis (theme alone) is
unprotectable. But theme + plot + setting all matching = derivative.

### C8 — Quote cap

```python
# Extract quoted passages from chunk
quotes = extract_quotes(chapter_draft)  # finds attributed quote blocks

if mode == "IN_COPYRIGHT":
    in_source_quotes = [q for q in quotes if q.attribution == ncert_author]
    assert len(in_source_quotes) == 0, "ANY in-copyright quote = REJECT"

pd_quotes = [q for q in quotes if q.attribution_status == "PD"]
assert len(pd_quotes) <= 4, "PD quote count >4"

for q in pd_quotes:
    assert wordcount(q.text) <= 25, f"Quote >25 words: {q.text[:50]}"

total_quote_words = sum(wordcount(q.text) for q in pd_quotes)
assert total_quote_words <= 100, f"Total quote-words {total_quote_words} >100"

# One quote per source
sources = [q.source_id for q in pd_quotes]
assert len(sources) == len(set(sources)), "Source quoted more than once"
```

**ANY VIOLATION → HARD REJECT**

### C9 — Bhaavarth eligibility (Hindi-only, N/A in English)

Skipped in English pipeline. See `hindi/.claude/agents/07_literary_compliance_auditor.md`.

### C10 — Provenance integrity

```python
# Verify Agent 5's input hash matches recorded spec hash
recorded_spec_hash = chapter_draft["production_metadata"]["spec_input_hash"]
recomputed_spec_hash = sha256_of(literary_spec)
assert recorded_spec_hash == recomputed_spec_hash, \
    "PROVENANCE BREACH: Agent 5 input differs from spec output"

# Verify writer_input_hash exists
writer_input_hash = chapter_draft["production_metadata"]["writer_input_hash"]
assert writer_input_hash is not None, "Writer input not hashed"

# Verify provenance dossier exists for run
provenance = load(f"runs/{run_id}/provenance.json")
assert provenance["run_id"] == run_id
```

**FAIL** → indicates the Chinese wall was breached (Agent 5 received something
other than the spec). HARD REJECT and ESCALATE.

---

## The 5-stage cascade — execution

Stages 1-5 run sequentially. Earliest fail wins (no need to run later stages
once a stage fires HARD_BLOCK). But for AUDIT MODE (full report), run all 5
regardless and report all findings.

| Stage | Method | Latency | Catches |
|---|---|---|---|
| 1 | N-gram hash lookup | <1s | Verbatim, near-verbatim |
| 2 | Embedding cosine | <5s | Heavy paraphrase |
| 3 | Plot-shape LLM judge | <8s | Beat-structure mirror |
| 4 | Character-arc LLM judge | <6s | Functional twin characters |
| 5 | Triple-overlap LLM judge | <6s | Theme+plot+setting confluence |

**Total latency budget:** <30 seconds per chapter (P95).

**Jahnavi regression test:** Every nightly build runs Agent 5's previous-Reasonify
"The Day the River Spoke" verbatim chunk through the cascade. ALL 5 stages must
fire HARD_BLOCK independently. If any stage fails to fire → bug, halt deployment.

---

## Output: `audit_report.json`

```json
{
  "schema_version": "audit-report-1.0",
  "run_id": "...",
  "audited_at_utc": "2026-06-01T14:05:30Z",
  "auditor_version": "agent-07-v1.0",
  "verdict": "PASS",
  "checks": {
    "C1_schema": {"status": "PASS", "details": "..."},
    "C2_wordcount": {"status": "PASS", "ratio": 1.12, "section_caps": "all_within"},
    "C3_ngram": {
      "status": "PASS",
      "5gram_in_copyright_hits": 0,
      "8gram_any_corpus_hits": 0,
      "5gram_chains_window_200": 0
    },
    "C4_cosine": {"status": "PASS", "max_cosine": 0.71, "threshold_block": 0.92, "threshold_flag": 0.85},
    "C5_plot_judge": {"status": "PASS", "verdict": "unrelated", "confidence": 0.87},
    "C6_character_judge": {"status": "PASS", "verdict": "functional_overlap_ok", "confidence": 0.81},
    "C7_triple_overlap": {"status": "PASS", "theme": 0.62, "plot": 0.31, "setting": 0.45},
    "C8_quote_cap": {"status": "PASS", "in_source_quotes": 0, "pd_quotes": 2, "max_words": 22, "total_words": 38},
    "C9_bhaavarth": {"status": "N/A", "reason": "English pipeline"},
    "C10_provenance": {"status": "PASS", "spec_hash_match": true, "writer_input_hashed": true}
  },
  "next_chunk_test": "PASS — chunk stands alone without NCERT",
  "human_review_recommended": false,
  "regression_tests_passed": ["jahnavi_baseline"]
}
```

## Output: `audit_summary.md`

Human-readable summary with:
- Verdict at top (PASS / BORDERLINE / FAIL)
- Each check with one-sentence summary
- Any FLAGs explained
- For BORDERLINE/FAIL: specific text passages flagged with line numbers
- Recommendation: PUBLISH / HUMAN_REVIEW / REGENERATE

---

## Verdict logic

```python
if any check is HARD_BLOCK:
    verdict = "FAIL"
elif any check is FLAG:
    verdict = "BORDERLINE"
else:
    verdict = "PASS"
```

Even PASS chunks should get human spot-checking before publication. The pipeline
is necessary, not sufficient.
