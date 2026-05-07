# Agent 3 — PD Source Fetcher (Hindi)

Same as `english/.claude/agents/03_pd_source_fetcher.md` with these deltas:

### Delta 1 — Hindi PD source priority

Approved sources for Hindi (in priority order):
1. Hindi Samay (hindisamay.com) — government-backed PD-only, safest
2. Kavita Kosh (kavitakosh.org) — for poetry
3. Internet Archive DLI explicit-PD entries only

NEVER from:
- NCERT PDFs
- Modern critical editions (e.g., Hans Kumar Tiwari's annotated Premchand)
- Post-1965 Hindi translations of foreign works

### Delta 2 — NFC normalization on download

```python
import unicodedata
content = response.read().decode("utf-8")
content = unicodedata.normalize("NFC", content)  # MANDATORY for Hindi
sha256 = hashlib.sha256(content.encode("utf-8")).hexdigest()
```

Hash is computed on NFC-normalized form. This ensures hash stability across
ingestions even if source switches between NFC and NFD encoding.

### Delta 3 — Translator status verification (critical for Nehru's Bharat ki Khoj)

For Cl 5 Veena Ch 12 गंगा की कहानी (likely Nehru):
- English original PD India Jan 2025
- Hindi translator status UNRESOLVED — translator unidentified in archive metadata
- Action: commission FRESH Reasonify Hindi translation from PD English original,
  OR halt with HUMAN_REVIEW

Set `verification_status: "flagged_translator_uncertain"` in provenance.
