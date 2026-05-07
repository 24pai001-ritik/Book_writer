# Reasonify English/Hindi Pipeline — V4 Delivery Notes

> **Build:** V4 — Integration-Complete
> **Date:** 6 May 2026
> **Done-criterion:** A demo run produces every promised output, schema-valid, referenced from a single `index.json`. **Met.**
> **Predecessors:** V1 (skeleton) → V2 (executable) → V3 (architecturally complete on paper) → **V4 (architecturally complete in execution)**

---

## What changed from V3 to V4

After V3 delivery, you asked for an honest audit. The audit revealed that V3 closed eight gaps at the **artifact level** (schemas exist, modules exist, files in zip) but the **integration depth varied sharply**. Specifically:

- Three V3 agents (6b, Delta, Light) were built but never invoked from the orchestrator
- Singularity Chunk 2.0 schema existed but no code produced it
- Audit retry was pure randomness — failures weren't fed back to Agent 5 as steering
- Spec audit didn't exist; contaminated specs from Agent 2 could pass through the wall
- N-gram scanner used a `_BloomLite` placeholder masquerading as a real Bloom filter
- Cosine embedder reloaded the corpus index per chapter (~30s idle per call in batch)
- OTS integration was single-chunk only; the weekly Merkle-root anchoring referenced in `install_ots.sh` did not exist
- Edition diff produced reports but had no regeneration trigger
- Agent prompts were inline string constants with no version control or rollback path
- `determine_mode()` looked up wrong fields in `chapter_status.json` — the demo couldn't actually route to PD mode for a real fixture
- Mock client returned `{schema: "mock-1.0"}` for every agent — the demo couldn't run end-to-end without real API keys

V4 closes all of these. The demo now runs end-to-end in MOCK mode (zero API calls, zero credentials) and produces every promised output.

---

## V4 done-criterion (the test)

After running `bash scripts/demo_run.sh`, the run directory must contain all of:

| File | Schema | Status |
|---|---|---|
| `chapter_draft.json` | `prose-chunk-1.0` | ✓ |
| `singularity_chunk.json` | `singularity-chunk-2.0` | ✓ |
| `question_bank.json` | `question-instances-1.0` | ✓ |
| `light_chunk.json` | `light-chunk-1.0` | ✓ |
| `audit_report.json` | `audit-report-1.0` | ✓ |
| `review_signoff_template.json` | `review-signoff-template-1.0` | ✓ |
| `index.json` | `run-index-1.0` | ✓ |
| `delta_chunks/delta_struggling.json` | `delta-chunk-1.0` | ✓ |
| `delta_chunks/delta_advanced.json` | `delta-chunk-1.0` | ✓ |
| `delta_chunks/delta_esl.json` | `delta-chunk-1.0` | ✓ |
| `comprehension_passages.json` | `comprehension-passages-1.0` | ✓ |
| `ncert_book_mapping.json` | `ncert-mapping-1.0` | ✓ |
| `literary_spec.json` | `lit-spec-1.0` | ✓ |
| `spec_audit.json` | (no schema field — internal) | ✓ |
| `provenance_<chunk_id>.json` | provenance-dossier | ✓ |
| `chapter_meta.json` | (extracted) | ✓ |
| `pipeline_status.json` | (status track) | ✓ |
| `pd_source/pd_source_<chunk>.txt` | (full PD text in PD mode) | ✓ |

Run on **2026-05-06**. Exit code **0**. **DEMO PASSED.**

---

## What V4 added

### A. Orchestrator integration (the headline gap)

**Agent 5c — Singularity Chunk 2.0 Transformer.** New agent. Takes the prose chunk + literary spec and emits a `singularity-chunk-2.0` JSON with:

- `knowledge_graph`: prerequisite_chunks, successor_chunks, concepts_introduced/reinforced/assumed
- `tutor_metadata`: 5 session modes (lecture/explore/supportive/revise/testing) with per-mode tutor_prompts
- `tutor_metadata.adaptive_difficulty`: struggling/advanced/esl signals for live tutor switching
- `tutor_metadata.delta_overlays_available`: roster of available learner-profile overlays
- `cultural_context_used`: which CCL scenarios appear in the prose chunk
- `transformer_metadata`: hash-linked to the source prose chunk for tamper evidence

Files: `english/runtime/agents/agent_05c_singularity_transformer.py`

**Wired into orchestrator stages**: Agent 5c, Agent 6b (question instance generator), Delta×3 (struggling/advanced/esl), Light Chunk Extractor (deterministic), Review Signoff Template Builder (deterministic), Run-Index Builder (deterministic).

Files modified: `english/runtime/orchestrator/run_chapter_production.py`, `hindi/runtime/orchestrator/run_chapter_production.py`

**Run-index builder.** Single source of truth listing every artifact in the run directory with SHA-256 hash, schema, size, and presence flag. Editors and downstream consumers read `index.json` to understand what's in the run; counsel reviews can verify hashes match dossier.

Files: `_shared/run_index/builder.py`

**Review signoff template builder.** Deterministic, no LLM call. Pre-flags sections the auditor marked BORDERLINE, gives editors a per-section accept/revise/reject form, captures reviewer signature with role + notes + timestamp.

Files: `_shared/review_ui/template_builder.py`

### B. Audit feedback loop

**Steering retry.** Agent 5 now accepts a `remediation_hints` parameter. When Agent 7 returns FAIL, the orchestrator extracts check-specific hints and feeds them into the next attempt:

- C3 ngram → "rephrase ALL examples; vary sentence structure"
- C4 cosine → "restructure explanation order; switch to fresh examples"
- C5 plot → "replace narrative summary with thematic analysis"
- C6 character → "switch to character function, not arc tracking"
- C7 triple → "rename or omit specific character/place names"
- C8 voice → "re-read In-Voice exemplars; avoid academic register"
- C9 fingerprints → specific NCERT-fingerprint patterns to avoid
- C10 banner/quotes → IN_COPYRIGHT-mode requirements

Files modified: `english/runtime/agents/agent_05_author.py`, `english/runtime/orchestrator/run_chapter_production.py`

**Spec-stage audit.** Closes the "contaminated spec" gap. Agent 2 reads NCERT and emits the literary spec; before Agent 5 fires, V4 runs the same n-gram + cosine checks against the spec itself. HARD_BLOCK exits with new code 9.

Files: `_shared/spec_audit/audit.py`, orchestrator wired

### C. Infrastructure

**Real Bloom filter.** Replaces V3's `_BloomLite` placeholder with `pybloom-live` ScalableBloomFilter (0.001 error rate, scalable to 50M+ entries). Dict fallback retained for environments without pybloom-live. `build_index.py` now writes both `<n>gram.bloom` (binary) and `<n>gram.json` (sidecar with edition tags).

Files modified: `english/tools/ngram/scanner.py`, `english/tools/ngram/build_index.py`

**Empty-corpus refusal.** N-gram scanner returns `INDEX_MISSING` verdict when neither `manifest.json` nor a populated edition_map exists. C3 maps INDEX_MISSING → BORDERLINE (not silent PASS). The pipeline cannot accidentally claim "no NCERT overlap" when no corpus has been built yet.

Files modified: `english/tools/ngram/scanner.py`, `english/runtime/agents/agent_07_auditor.py`

**Embedder warm-cache.** `_NCERT_INDEX_CACHE` keeps the loaded corpus index in process memory across all chapters in a batch run. Eliminates ~30s of per-chapter model + index reloading.

Files modified: `english/tools/similarity/cosine_check_real.py`

**OTS weekly anchor.** Walks `runs/` for all dossiers in a week, computes Merkle root, submits to OpenTimestamps for Bitcoin anchoring. Single anchor proves existence-and-state of every dossier in the week. Cron-friendly.

Files: `_shared/orchestrator/anchor_dossiers.py`

### D. Operational tooling

**Edition-diff regeneration trigger.** Consumes the diff report from `_shared/edition_diff/diff.py` and dispatches the orchestrator with the right action per chunk: UNAFFECTED → tag, REMAP → re-run Agent 8 only, REGENERATE → full pipeline, HUMAN_REVIEW → flag. Async dispatcher with parallelism, dry-run mode.

Files: `_shared/edition_diff/regenerate.py`

**Prompt-template registry.** Version-tagged prompts with rollback support, env-var override, unified diff between versions. Dossier records which prompt version produced each chunk. Seeded with Agent 5 v1.0.0.

Files: `_shared/prompt_registry/registry.py`, `_shared/prompt_registry/05_clean_room_literary_author/v1.0.0.md`

**Agent-aware mock client.** Returns schema-correct JSON per agent_id so the demo runs end-to-end without API keys. Includes the actual prose-chunk-1.0 shape for `Vocation` so Agent 7 audits real-looking output.

Files modified: `english/runtime/clients/llm_client.py`

### E. Pre-existing bugs uncovered and fixed

These weren't in the V3 audit but surfaced during V4 end-to-end testing:

- **`determine_mode()` mismatch.** Looked up `entry["grade"]` and `entry["chapter_id"]`; the chapter_status schema uses `class` and `ch_num`. V4 parses `ch9_*` from chapter_id, falls back to title hint. Demo can now route to PD mode for the Tagore fixture.
- **Wall verifier filename matching.** Allow-list checked `pd_source.txt in fname` but actual files are named `pd_source_<chunk_id>.txt`. V4 does basename-or-stem-prefix match.
- **Wall verifier pattern check** flagged the voice doc itself for mentioning "Xam Idea" — even though the voice doc legitimately discusses competitor names to teach what to avoid. V4 exempts known voice-doc/playbook/fingerprint files via `WALL_PATTERN_EXEMPT_FILES`.
- **Long-quote post-check** scanned `json.dumps(section_content)` and matched the JSON wrapper quotes — every prose section looked like one giant 60+ word "quote." V4 walks string leaves only and looks for nested `"…"` runs.
- **PD fetcher schema mismatch.** Looked for `manifest[language]["authors"]` with `name`/`approved_sources` fields; the actual manifest uses `<language>_authors` with `author`/`primary_source`. V4 supports both shapes.
- **MOCK-mode HTTP fetch.** Agent 3 had no mock fallback — required `requests` + real network. V4 returns synthetic Tagore "Vocation" PD text when `REASONIFY_USE_MOCK=1`.

---

## File inventory — what's new in V4

```
_shared/
├── run_index/
│   ├── __init__.py                       NEW
│   └── builder.py                        NEW — single source of truth listing
├── review_ui/
│   └── template_builder.py               NEW — deterministic review form
├── spec_audit/
│   ├── __init__.py                       NEW
│   └── audit.py                          NEW — C3+C4 on Agent 2's spec
├── orchestrator/
│   ├── __init__.py                       NEW
│   └── anchor_dossiers.py                NEW — OTS weekly Merkle-root
├── edition_diff/
│   ├── __init__.py                       NEW
│   └── regenerate.py                     NEW — async regen dispatcher
└── prompt_registry/
    ├── __init__.py                       NEW
    ├── registry.py                       NEW — versioned prompts
    └── 05_clean_room_literary_author/
        ├── manifest.json                 NEW — versions + active
        └── v1.0.0.md                     NEW — seeded from Agent 5 inline

english/
└── runtime/agents/
    └── agent_05c_singularity_transformer.py   NEW — Singularity Chunk 2.0

```

V4-modified files (V3 → V4 patches):

```
english/runtime/clients/llm_client.py             MockClient → agent-aware
english/runtime/orchestrator/run_chapter_production.py
                                                  determine_mode fix +
                                                  spec audit + steering retry +
                                                  Agent 5c/6b/Delta/Light/template/index
english/runtime/agents/agent_05_author.py         remediation_hints param
english/runtime/agents/agent_03_pd_fetcher.py     manifest schema adapt + mock fallback
english/runtime/agents/agent_07_auditor.py        INDEX_MISSING handling
english/tools/chinese_wall/verifier.py            tolerant filenames + exempt list +
                                                  fixed long-quote walker
english/tools/ngram/scanner.py                    real Bloom + INDEX_MISSING
english/tools/ngram/build_index.py                writes .bloom + .json sidecar
english/tools/similarity/cosine_check_real.py     warm-cache singleton
hindi/runtime/orchestrator/run_chapter_production.py
                                                  V4 stages mirrored
```

---

## How to use V4

### Run the demo (no API key needed)

```bash
cd reasonify-pipeline-en-hi-v4/book_writer
bash scripts/demo_run.sh
```

Expected output: **DEMO PASSED**, exit code 0, all artifacts in `runs/demo_<timestamp>/`.

### Run a real Hindi PD chapter (requires API key)

```bash
export ANTHROPIC_API_KEY=sk-ant-...
unset REASONIFY_USE_MOCK
PYTHONPATH=. python3 hindi/runtime/orchestrator/run_chapter_production.py \
    --grade 6 --textbook Malhar --chapter-id ch3_premchand_idgah \
    --ncert-pdf /path/to/malhar_cl6_ch3.pdf \
    --image-folder /path/to/images/ \
    --output runs/idgah_$(date +%Y%m%d) \
    --ncert-edition "Malhar-2024" --language hindi
```

Hindi orchestrator produces the same V4 artifacts as the English orchestrator.

### Run a batch (Phase 1 pilot)

```bash
PYTHONPATH=. python3 _shared/batch/run_batch.py \
    --manifest _shared/batch/manifests/phase_1_hindi_pd_pilot.json \
    --output-root runs/phase1_pilot \
    --max-parallel 4 --max-retries 1
```

### Anchor a week of dossiers (cron)

```bash
0 6 * * 1 cd /opt/reasonify && python -m _shared.orchestrator.anchor_dossiers \
    --runs-root runs/ --output anchors/
```

### Regenerate after a new NCERT edition

```bash
PYTHONPATH=. python3 _shared/edition_diff/diff.py \
    --old-corpus /corpora/ncf-se-2024 --new-corpus /corpora/ncf-se-2026 \
    --old-edition "NCF-SE-2024" --new-edition "NCF-SE-2026" \
    --runs-root runs/ --output edition_diff_2026.json

PYTHONPATH=. python3 -m _shared.edition_diff.regenerate \
    --diff-report edition_diff_2026.json \
    --runs-root runs/ \
    --new-pdf-root /corpora/ncf-se-2026/ \
    --output-root runs/regen_2026/ \
    --new-edition "NCF-SE-2026" --max-parallel 4
```

### Use the prompt registry

```bash
# List versions
python -m _shared.prompt_registry.registry list \
    --agent-id 05_clean_room_literary_author

# Diff two versions
python -m _shared.prompt_registry.registry diff \
    --agent-id 05_clean_room_literary_author \
    --version-a v1.0.0 --version-b v1.1.0

# Set active
python -m _shared.prompt_registry.registry set-active \
    --agent-id 05_clean_room_literary_author --version v1.1.0

# Override at runtime (for A/B in batch)
REASONIFY_PROMPT_VERSION_05_CLEAN_ROOM_LITERARY_AUTHOR=v1.2.0-experiment-tighter-voice \
    python english/runtime/orchestrator/run_chapter_production.py ...
```

---

## What V4 still doesn't do

These remain as Phase 2 deferred items, unchanged from V3:

1. **Image-commissioning workflow automation** — Agent 4 outputs commission briefs; humans still run the vendor process. Needs a vendor portal + asset-management system.

2. **Multi-reviewer backend with auth** — V4's review template handles single-reviewer signoff. Multi-reviewer queues, role gating (subject expert → pedagogue → voice editor → senior editor), conflict resolution all need a backend with auth (~3 engineer-months).

3. **Real PD corpus + voice doc + NCERT n-gram corpus** — these are content/curatorial deliverables. The infrastructure consumes them; nothing's pre-populated.

4. **Counsel review** — no commercial launch should occur without Saikrishna / Anand and Anand / Khaitan / Cyril Amarchand reviewing the architecture itself, not just chunks.

5. **Live telemetry / monitoring** — batch runs produce `batch_report.json` post-hoc. No live dashboards.

---

## Architectural completeness — V1 → V2 → V3 → V4

| Layer | V1 | V2 | V3 | V4 |
|---|:---:|:---:|:---:|:---:|
| Legal architecture (wall, audit, §57, mode routing) | ✓ | ✓ | ✓ | ✓ |
| Real LLM integration | ✗ | ✓ | ✓ | ✓ |
| End-to-end orchestrator that runs | ✗ | ✓ | ✓ | ✓ |
| AI-tutor schema (knowledge graph, distractor diagnostics) | ✗ | ✗ | ✓ schema only | **✓ produced** |
| Quantitative voice drift detection | ✗ | ✗ | ✓ | ✓ |
| Cultural Context Library | ✗ | ✗ | ✓ | ✓ |
| Question instance generator | ✗ | ✗ | ✓ built | **✓ wired** |
| Delta + Light chunk variations | ✗ | ✗ | ✓ built | **✓ wired** |
| Editorial review UI | ✗ | ✗ | ✓ | ✓ + auto template |
| Batch orchestration with cost tracking | ✗ | ✗ | ✓ | ✓ |
| NCERT edition diff | ✗ | ✗ | ✓ report only | **✓ regen trigger** |
| Audit retry with steering | ✗ | ✗ | ✗ random | **✓ failure-fed** |
| Spec-stage contamination audit | ✗ | ✗ | ✗ | **✓** |
| Empty-corpus refusal | ✗ | ✗ | ✗ silent PASS | **✓ INDEX_MISSING** |
| Real Bloom filter (pybloom-live) | ✗ | ✗ | ✗ placeholder | **✓** |
| Embedder warm-cache across batch | ✗ | ✗ | ✗ reload/chunk | **✓ singleton** |
| OTS weekly Merkle anchoring | ✗ | ✗ | ✗ single-chunk only | **✓ batch** |
| Prompt-template versioning | ✗ | ✗ | ✗ inline constants | **✓ registry** |
| Demo runs end-to-end without API keys | ✗ | ✗ | ✗ | **✓ agent-aware mock** |
| Image-commission automation | ✗ | ✗ | deferred | deferred |
| Multi-reviewer backend | ✗ | ✗ | deferred | deferred |

V4 is the **integration-complete** version. Every gap from the V3 audit is closed at the execution level. Every promised output lands in the run directory. The done-criterion is met.

---

## Recommended next moves (unchanged from V3)

1. **This week:** Retain Indian IP counsel.
2. **Week 2:** Author Voice Doc V1 (the single largest remaining content deliverable).
3. **Week 3:** Build NCERT n-gram corpus index for Class 6 Hindi (Malhar) — the pilot.
4. **Week 4:** Run Phase 1 pilot — `phase_1_hindi_pd_pilot.json` against real Anthropic API. ~$30–50 for 5 chapters.
5. **Weeks 5-7:** Editorial review → counsel signoff → greenlight Phase 1 broader run.

---

*End of V4 delivery notes. The architecture is complete in code. What ships next is content + counsel + ops.*
