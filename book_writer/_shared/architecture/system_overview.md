# Reasonify English/Hindi Pipeline — Shared Architecture

> **Status:** V1.0 May 2026.
>
> This document gives the system-level view of how English, Hindi, and shared
> components fit together. Read this BEFORE reading individual agent docs.

---

## The 6-layer copyright-safety architecture

Reasonify's literary content pipeline is built around 6 independent
defenses against copyright exposure:

1. **Chinese wall** — Agent 2 reads NCERT; Agent 5 doesn't. Wall is
   structural, not procedural.
2. **Content-type differentiation** — PD mode (full source) vs IN_COPYRIGHT
   mode (banner + analysis only) vs HUMAN_REVIEW mode (halt automation).
3. **Prose Chapter Chunk schema** — fixed 9-section structure that produces
   guidebook-pattern (Cambridge-Norton-Penguin model) not retelling.
4. **5-stage detection cascade** — n-gram + cosine + plot-judge + character-
   judge + triple-overlap. Multi-modal detection of derivative authoring.
5. **§57 moral-rights guard** (Hindi-emphasis) + **bhaavarth gate** (Hindi
   only) — perpetual moral rights respected even on PD content.
6. **OpenTimestamps Bitcoin-anchored provenance** — court-ready evidence
   of independent creation.

Every chapter shipped passes through ALL 6 layers. None can be skipped.

---

## Top-level component map

```
                  ┌──────────────────────────┐
                  │  _shared/                │
                  │  • legal_framework.md    │  ← legal anchor (Indian Copyright)
                  │  • pd_authors.json       │  ← global PD registry
                  │  • chapter_status.json   │  ← per-chapter audit + mode
                  └──────────┬───────────────┘
                             │
              ┌──────────────┴──────────────┐
              │                             │
              ▼                             ▼
    ┌──────────────────┐         ┌──────────────────┐
    │ english/         │         │ hindi/           │
    │  • CLAUDE.md     │         │  • CLAUDE.md     │  ← operator briefings
    │  • ARCHITECTURE  │         │  • ARCHITECTURE  │
    │  • spec/         │         │  • spec/         │
    │  • tools/        │         │  • tools/        │
    │  • runtime/      │         │  • runtime/      │
    │  • .claude/      │         │  • .claude/      │  ← agent prompts
    │  • runs/         │         │  • runs/         │
    └────────┬─────────┘         └────────┬─────────┘
             │                            │
             └────────────┬───────────────┘
                          │ many cross-language tools
                          │ (chinese_wall, provenance, etc.)
                          ▼
                  Hindi tools/  often
                  import English tools/
                  to avoid duplication
```

The split is intentional:
- **English and Hindi pipelines are runtime-separate** — different orchestrators,
  different agents, different chapter sequences.
- **Some specs and tools ARE shared at the package level** — chinese_wall
  verifier, provenance dossier, common utils, shared PD manifest, shared
  legal framework, shared chapter audit.
- **Hindi adds 3 layers English doesn't have** — Agent 5b (Bhaavarth),
  Agent 9 (Devanagari), and the §57/bhaavarth/translation-suspect checks.

---

## Agent flow per chapter (per language)

```
     ┌──────────────────────────────────────────────────────┐
     │ chapter_status.json + ncert_pdf + image_folder       │
     └─────────────────────────┬────────────────────────────┘
                               │
                               ▼
                  Agent 1 — Literary Ingestion
                  reads NCERT, extracts meta + question_bank
                               │
                               ▼
                  Agent 2 — Spec Extractor      ← contaminated team
                  reads NCERT, emits JSON spec  ← reads NCERT freely
                  (no NCERT prose in spec)
                               │
                  ─── CHINESE WALL ──────────────────────────────
                               │
                               ▼
              ┌───── Agent 3 — PD Source Fetcher (PD mode only)
              │         fetches PD source, hashes, OTS-anchors
              │
              ▼
        Agent 4 — Image-Concept Mapper
        binds chapter images to concepts
              │
              ▼
        Agent 5 — Clean-Room Author    ← clean team
        produces chapter_draft.json    ← NEVER reads NCERT
        (Hindi: Agent 5b runs after if PD poetry)
              │
              ▼
        ┌─ Agent 7 — Compliance Auditor
        │  (Hindi: also Agent 9 — Devanagari Validator)
        │
        │  10-check audit + 5-stage detection cascade
        │  Verdict: PASS | BORDERLINE | FAIL
        │
        │  ↺ if FAIL: return to Agent 5 (max 2 retries)
        │
        ▼
        Agent 6 — Comprehension Passages
              │
              ▼
        Agent 8 — NCERT↔Reasonify Mapper
              │
              ▼
     ┌──────────────────────────────────────────────────────┐
     │ Provenance dossier + 4 human reviewer signatures     │
     │ + weekly OTS Bitcoin anchor → SHIPPED                │
     └──────────────────────────────────────────────────────┘
```

---

## The 5-stage detection cascade (Agent 7's core)

Each stage screens for a different kind of derivative authoring. ALL stages
run on every chunk; PASS requires no failure at any stage.

| Stage | Tool | Detects | English thresh. | Hindi thresh. |
|---|---|---|---|---|
| 1 | n-gram scanner | exact phrase matches | 8-gram HARD, 5-gram SOFT | 5-gram HARD, 4-gram SOFT |
| 2 | cosine similarity | paraphrased sentences | 0.95 HARD, 0.85 SOFT | 0.95 HARD, 0.85 SOFT |
| 3 | plot-judge LLM | plot-beat preservation | binary PASS/FAIL | binary PASS/FAIL |
| 4 | character-judge LLM | character-arc tracking | binary (IN_COPYRIGHT mode only) | binary |
| 5 | triple-overlap LLM | character+setting+plot match | 2/3 = SOFT, 3/3 = HARD | 2/3 = SOFT, 3/3 = HARD |

Hindi adds:
- Devanagari typography validation (Agent 9)
- §57 moral-rights distortion check (regex + LLM judge)
- Translation-suspect check (if English chunk for same chapter exists)

---

## The Phase 0 → 1 → 1.5 → 2 → 3 schedule

See `english/EXECUTION_PLAYBOOK.md` and `hindi/EXECUTION_PLAYBOOK.md` for
detail.

| Phase | Goal | Duration | Output |
|---|---|---|---|
| 0 | Setup | ~2 weeks | Indices built, counsel retained, fonts installed |
| 1 | First 5 PD chapters | 4 weeks | Phase-1 corpus shipped, voice doc V1.1 locked |
| 1.5 | Jahnavi rebuild (Eng) / Bachchan refusal test (Hindi) | 2 weeks | IN_COPYRIGHT mode validated by counsel |
| 2 | Scale to all PD chapters Cl 5–10 | 6–9 months | ~80% of literary chunks shipped |
| 3 | IN_COPYRIGHT scale + Grammar/Vyakaran + ASL/CASLT | 6 months | Full curriculum coverage |

---

## Why English and Hindi are separate runtimes

It is tempting to share Agent 5 across both languages with a "language"
parameter. We deliberately don't, because:

1. **Voice difference is structural** — English's literary-critical voice
   and Hindi's bhumika tradition are different products, not parameter
   variants. Sharing one prompt would produce sub-target output in both.
2. **Translation-prevention** — running both in a shared session breaks
   the translation-suspect guarantee. Independent runtimes give us
   stronger evidence of independent generation.
3. **Devanagari validation specificity** — Agent 9 is Hindi-only.
   English's Agent 7 doesn't have its workload.
4. **§57 and bhaavarth are Hindi-only** — separation keeps English Agent 5
   uncluttered.

The shared layer is intentionally minimal: legal framework, PD manifest,
chapter audit, common Python utilities, chinese_wall verifier (with
language flag), and provenance dossier.

---

## Where to read next

- **For builders:** `english/CLAUDE.md` then `english/ARCHITECTURE.md` then
  `english/.claude/agents/05_clean_room_literary_author.md`
- **For Hindi specifics:** `hindi/CLAUDE.md` and `hindi/ARCHITECTURE.md`
- **For lawyers:** `_shared/legal/legal_framework.md`
- **For investors:** `english/spec/industry_comparison/publishers_matrix.md`
  and `hindi/spec/industry_comparison/publishers_matrix.md`
- **For operators:** `english/EXECUTION_PLAYBOOK.md` and
  `hindi/EXECUTION_PLAYBOOK.md`
