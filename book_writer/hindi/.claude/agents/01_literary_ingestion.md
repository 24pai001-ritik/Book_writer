# Agent 1 — Literary Ingestion (Hindi)

**Role:** Same as `english/.claude/agents/01_literary_ingestion.md`. Read this
file for the full spec. THIS file documents Hindi-specific deltas only.

## Hindi deltas

### Delta 1 — NFC normalization MANDATORY

All extracted Hindi text (titles, author names, glossary entries, comprehension
questions) must be Unicode NFC-normalized BEFORE writing to JSON.

```python
import unicodedata
text_nfc = unicodedata.normalize("NFC", text)
```

NFD-encoded sources (some legacy NCERT PDFs use NFD) MUST be converted at ingest.

### Delta 2 — Mode determination uses Hindi PD calendar

The chapter_status.json entries for Hindi already have correct death_year and
pd_from. But you must additionally check:

- **Newly PD (still warm) authors:** Nirala (PD 2022), Sankrityayan (PD 2024),
  Gupt (PD 2025). Verify pipeline ingestion is happening AFTER the PD date.
- **Translator copyright:** for Hindi translations of foreign works, BOTH author
  AND translator must be PD. If unclear, set status `FLAGGED`.
- **NCERT compilation copyright:** even when underlying author is PD (e.g.,
  Premchand), NCERT's specific edition is © to NCERT. So PD mode means: source
  from Hindi Samay / Kavita Kosh, NEVER from NCERT PDF.

### Delta 3 — Devanagari script integrity

If extracted text contains:
- Mixed Latin Roman + Devanagari unexpectedly → flag as legacy-encoding artifact
- Code-point histogram primarily in U+0020-U+007E despite "Hindi" label →
  Mangal/Kruti Dev legacy encoding suspected → run AKSHARAMUKHA converter

If conversion confidence <0.95 → halt with `LEGACY_ENCODING_DETECTED`.

### Delta 4 — Hindi vocabulary glossary special handling

NCERT Hindi glossaries often include शब्दार्थ + सम्बन्ध (word + relation/origin).
Extract both fields verbatim.

## Everything else

Same as English Agent 1. Same hard rules: never extract body text in IN_COPYRIGHT
mode, NCERT comprehension questions are extractable verbatim, etc.

See `english/.claude/agents/01_literary_ingestion.md` for the canonical spec.
