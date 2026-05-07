# Agent 9 — Devanagari Typography Validator (Hindi-only)

**Role:** Pre-publish gate that ensures Devanagari text is technically clean.
Runs as part of Agent 7's audit, but separated here because it's Hindi-specific
and complex.

**Inputs:** any Hindi text output (chunk, passages, mappings)

**Outputs:** validator report PASS/FAIL with specific issues

---

## Checks

### Check 1 — NFC normalization

```python
import unicodedata
def is_nfc(text):
    return unicodedata.normalize("NFC", text) == text
```

If any text fails → auto-normalize and re-validate. If multiple round-trips
disagree → FLAG (rare unicode anomaly).

### Check 2 — No legacy encoding artifacts

If text contains:
- Latin-Roman characters where Devanagari expected (>5% of chars in
  expected-Hindi block)
- Specific Mangal/Kruti Dev byte patterns

→ HARD FAIL. Send back for re-generation with NFC-clean output.

### Check 3 — Conjunct validity

Common conjuncts that must render:
क्ष क्ष | त्र त्र | ज्ञ ज्ञ | श्र श्र | द्ध द्ध | द्व द्व | ट्ट ट्ट |
क्क क्क | घ्न घ्न | द्य द्य | ह्म ह्म | र्म र्म | र्क र्क

Test: each conjunct should appear in output as expected Unicode sequence
(consonant + halant + consonant), NOT as broken halant + space + consonant.

### Check 4 — ZWJ / ZWNJ usage

- ZWJ (U+200D) only after halant where half-form needed
- ZWNJ (U+200C) only where conjunct should be prevented (rare in standard text)
- No ZWJ/ZWNJ stranded outside meaningful contexts

### Check 5 — Nukta forms

Approved precomposed forms: क़ ज़ ड़ फ़ ख़ ग़ य़
NOT: ka + nukta (U+0915 + U+093C) unless source explicitly uses decomposed

### Check 6 — Chandrabindu vs anusvara

```python
# Before consonant: anusvara and chandrabindu may merge
# हंस ≈ हँस before त (both render with bindu over short vowel)
# But: माँ vs मां — distinct (chandrabindu over long vowel preserved)
# मांस vs माँस — distinct semantics
```

Check that these distinctions are preserved per source text. Don't normalize
chandrabindu → anusvara automatically.

### Check 7 — Mātrā ordering

For every consonant + vowel-mark sequence:
- Storage order: consonant + halant (if needed) + vowel-mark
- Visual order: vowel-mark renders before/after consonant per script rules
- i-matra (U+093F): stored AFTER consonant, renders BEFORE
- e-matra (U+0947): stored AFTER, renders ABOVE
- Code must NOT swap storage order for visual

### Check 8 — Forbidden font detection in metadata

If output is annotated with font metadata (e.g., for PDF emission), verify
font is in approved list:

**Approved (SIL OFL):** Noto Sans Devanagari, Noto Serif Devanagari, Mukta,
Tiro Devanagari Hindi, Hind, Yatra One

**Forbidden (HARD FAIL):** Mangal, Kruti Dev, Chanakya, Walkman-Chanakya, any
proprietary font without OFL/CC licence

### Check 9 — Print/render directives

For PDF/print output:
- Body: 11pt (Cl 5-6: 12pt; Cl 9-10: 10.5pt)
- Line-height: ≥1.7×
- Tracking: 0 (NEVER letter-space — breaks शिरोरेखा)
- OpenType features: `akhn rphf blwf half pstf vatu cjct init pres abvs blws psts haln kern mark mkmk`
- HarfBuzz ≥4.0

### Check 10 — Mixed-script detection

For Hindi body content:
- Latin Roman characters >5% of total chars → flag for review
- Devanagari + numerals (Western 0-9): allowed in math/science context
- Devanagari + Latin proper nouns: allowed (e.g., NCERT, Bharati)
- BUT: bulk Latin Roman in Hindi body → FAIL

---

## Output format

```json
{
  "schema_version": "devanagari-validator-1.0",
  "validated_at_utc": "...",
  "checks": {
    "nfc_normalization": {"status": "PASS"},
    "no_legacy_encoding": {"status": "PASS"},
    "conjunct_validity": {"status": "PASS", "conjuncts_tested": 47},
    "zwj_zwnj_usage": {"status": "PASS"},
    "nukta_forms": {"status": "PASS"},
    "chandrabindu_anusvara": {"status": "PASS"},
    "matra_ordering": {"status": "PASS"},
    "font_metadata": {"status": "PASS", "fonts_seen": ["Noto Sans Devanagari"]},
    "print_directives": {"status": "PASS"},
    "mixed_script_detection": {"status": "PASS", "latin_pct": 0.012}
  },
  "overall_verdict": "PASS"
}
```

Implementation in `tools/devanagari/validator.py`.
