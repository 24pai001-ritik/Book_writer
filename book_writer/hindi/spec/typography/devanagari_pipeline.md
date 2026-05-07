# Devanagari Typography Pipeline

> **Status:** V1.0 May 2026.
>
> **Audience:** Agent 5, Agent 5b, Agent 9 (Devanagari Validator), the
> typesetting team, the editor toolchain.
>
> **Why this matters:** broken Devanagari typography causes (a) student-facing
> rendering failures, (b) font-file copyright exposure (Mangal/Kruti Dev),
> and (c) n-gram scanner evasion if encoding inconsistency masks a leak.

---

## The encoding rule

**All Reasonify Hindi text is Unicode NFC-normalised.** No exceptions.

```python
import unicodedata

def normalize_hindi_text(text: str) -> str:
    return unicodedata.normalize("NFC", text)
```

Why NFC over NFD/NFKC/NFKD:
- NFC keeps composed forms (क़ as U+0958), which is what most fonts and
  rendering engines expect.
- NFD decomposes (क + U+093C nukta) — readable by humans, but breaks
  some shaping engines and inflates n-gram counts.
- NFKC/NFKD apply compatibility decompositions (½ → 1⁄2) which can
  alter Hindi numerals and is unwanted.

**Storage rule:** the canonical form is NFC. Any non-NFC bytes in
output = Agent 9 FAIL.

---

## Approved fonts

| Font | License | Use | Source |
|---|---|---|---|
| **Noto Sans Devanagari** | SIL OFL 1.1 | Body text, UI, screen | Google Fonts, GitHub |
| **Noto Serif Devanagari** | SIL OFL 1.1 | Print body, formal | Google Fonts |
| **Mukta** | SIL OFL 1.1 | Display, headings | Ek Type, Google Fonts |
| **Tiro Devanagari Hindi** | SIL OFL 1.1 | Long-form reading, print | David Březina, Google Fonts |
| **Hind** | SIL OFL 1.1 | Body, multiple weights | Indian Type Foundry, Google Fonts |
| **Yatra One** | SIL OFL 1.1 | Display only | Catharsis Fonts, Google Fonts |
| **Karma** | SIL OFL 1.1 | Body, sans, ITF | Indian Type Foundry, Google Fonts |

**Rationale:** SIL OFL 1.1 is permissive for commercial use including
embedded distribution. No licensing review needed per chunk.

---

## Banned fonts

| Font | Reason |
|---|---|
| **Mangal** | Microsoft proprietary; license-restricted; ships with Windows but Reasonify production cannot redistribute |
| **Kruti Dev** | Modular InfoTech proprietary; legacy ASCII glyph encoding (NOT Unicode) |
| **Chanakya** | Legacy ASCII glyph encoding |
| **Devlys** | Legacy ASCII glyph encoding |
| **Aakar** | Legacy encoding |
| **Sanskrit2003** | Use only for Sanskrit; not approved for Hindi |
| Any "free" font from a non-OFL source | License unverifiable |

**Critical:** Kruti Dev / Chanakya / Devlys are NOT Unicode fonts. They
hijack ASCII codepoints and rely on the font itself to map "a" → "अ"
etc. Text typed in these fonts:
- Cannot be searched (search engines see "a", not "अ")
- Cannot be n-gram-scanned (the scanner sees ASCII)
- Cannot be re-rendered in any other font
- Is not actually Devanagari at the data layer

**If any input file contains Kruti Dev / Chanakya bytes**, run through
a Unicode converter (`indic-trans` or `Aksharantar`) BEFORE ingestion.

---

## Conjunct rules

Devanagari conjuncts (ligatures of consonants without intervening vowels)
are formed by:

```
consonant + virama (U+094D) + consonant
```

Examples:
- क्ष = क + ् + ष (U+0915 U+094D U+0937)
- त्र = त + ् + र (U+0924 U+094D U+0930)
- ज्ञ = ज + ् + ञ (U+091C U+094D U+091E)
- श्र = श + ् + र (U+0936 U+094D U+0930)

**Half-form rendering**:
- Most consonants take a half-form when followed by virama + another
  consonant (rendered with the right vertical stroke removed).
- Some consonants don't have half-forms and use a stacked-conjunct
  form instead (क्ष is a special-case ligature, not a half-form
  composition).

**ZWJ / ZWNJ usage**:

```
ZWJ  = U+200D (zero-width joiner) — force half-form
ZWNJ = U+200C (zero-width non-joiner) — prevent conjunct
```

- ZWJ after virama = force half-form even if next character would
  otherwise produce a stacked or special conjunct.
- ZWNJ after virama = prevent conjunct, render the virama explicitly
  (the "khanda ta" form, e.g.).

Example use-cases:
- Spelling pedagogy where each consonant must show its half-form:
  use ZWJ.
- Spelling pedagogy showing the explicit virama: use ZWNJ.
- Most prose: neither needed; default conjunct shaping applies.

---

## Mātrā (vowel-mark) rules

Mātrās attach to a consonant. Storage order:

```
consonant + mātrā
```

Storage example for "कि":
```
U+0915 (KA) + U+093F (vowel sign I)
```

This stores as `KA-I` but renders as `ि-KA` (the i-mātrā visually
precedes the consonant, but storage is consonant-first).

**Common storage error:** ASCII-typed text with the i-mātrā placed
before the consonant in storage. This breaks shaping. Agent 9 must
flag.

**Mātrā types and their storage codepoints:**

| Vowel | Mātrā | Codepoint | Renders |
|---|---|---|---|
| आ | ा | U+093E | after consonant |
| इ | ि | U+093F | before consonant (visually), after in storage |
| ई | ी | U+0940 | after |
| उ | ु | U+0941 | below |
| ऊ | ू | U+0942 | below |
| ऋ | ृ | U+0943 | below |
| ए | े | U+0947 | above |
| ऐ | ै | U+0948 | above |
| ओ | ो | U+094B | after |
| औ | ौ | U+094C | after |

---

## Nukta rules

The nukta (U+093C) is a dot below indicating loanword phonemes:

| Composed | Decomposed | Note |
|---|---|---|
| क़ U+0958 | क + U+093C | qa (Arabic q) |
| ख़ U+0959 | ख + U+093C | khaa |
| ग़ U+095A | ग + U+093C | gha |
| ज़ U+095B | ज + U+093C | za |
| ड़ U+095C | ड + U+093C | rra (alveolar) |
| ढ़ U+095D | ढ + U+093C | rha |
| फ़ U+095E | फ + U+093C | fa |
| य़ U+095F | य + U+093C | ya (rare) |

**Canonicalisation rule:** for n-gram and similarity comparison,
canonicalise both forms to the precomposed form. For storage,
prefer the decomposed form (consonant + U+093C) — this is what NFC
produces and what most modern fonts handle reliably.

```python
def canonicalize_nukta(text: str) -> str:
    """Normalize nukta forms for comparison."""
    text = unicodedata.normalize("NFD", text)  # explode to consonant + nukta
    text = unicodedata.normalize("NFC", text)  # recompose to precomposed where defined
    return text
```

NFD-then-NFC may seem redundant; it forces a canonical round-trip that
catches malformed inputs.

---

## Anusvara / candrabindu rules

| Mark | Codepoint | Use |
|---|---|---|
| ं anusvara | U+0902 | nasalisation in many contexts |
| ँ candrabindu | U+0901 | nasalisation in Eastern Hindi, some traditional use |
| ः visarga | U+0903 | Sanskrit-tatsama |

**Anusvara canonicalisation:** "वंदना" (with anusvara U+0902) and "वन्दना"
(with explicit ्न + द) represent the same word. For n-gram comparison,
canonicalise:

```python
def canonicalize_anusvara(text: str) -> str:
    """Convert all explicit nasal-conjunct sequences to anusvara form."""
    # ंक → ङ्क (or vice versa); standardise the convention
    # Standard chosen: prefer anusvara form for non-Sanskrit Hindi
    return text.replace("न्द", "ंद").replace("म्ब", "ंब")  # simplified
    # full implementation in tools/devanagari/normalizer.py
```

**Authoring rule for Reasonify:** prefer anusvara form (वंदना) in modern
Hindi prose. Use explicit conjuncts (वन्दना) only in Sanskrit-tatsama
quotations.

---

## Punctuation rules

| Mark | Use | Codepoint |
|---|---|---|
| । | Hindi full stop (purna virama) | U+0964 |
| ॥ | Verse double-purna-virama | U+0965 |
| , | Hindi comma — yes, ASCII | U+002C |
| ? | Hindi question mark — yes, ASCII | U+003F |
| ! | Hindi exclamation — yes, ASCII | U+0021 |
| - | Hindi hyphen — yes, ASCII | U+002D |
| – | en-dash for ranges | U+2013 |
| — | em-dash | U+2014 |
| "..." | Hindi quotation marks (left, right) | U+201C, U+201D |

**Reasonify convention:**
- Use । (purna virama) for sentence end. NEVER `.` (full stop).
- Use ASCII `,` `?` `!` (Hindi has no separate codepoints for these).
- Use proper curly quotes "..." not "..."
- Use em-dash — for breaks. Two hyphens -- is forbidden.

---

## Numerals

| Form | Use |
|---|---|
| १२३४५६७८९० | Devanagari digits (U+0966–U+096F) — use only when quoting traditional sources or when grade-level requires |
| 1234567890 | Latin digits — Reasonify default |

**Convention:** Reasonify uses Latin digits in body text and exam
questions. Devanagari digits appear only when (a) quoting a verse in
which the source uses them, or (b) Cl 5–6 number-recognition pedagogy
explicitly teaches them.

---

## Validation pipeline (Agent 9)

```python
def validate_devanagari(text: str) -> ValidationResult:
    checks = []

    # 1. NFC check
    if unicodedata.normalize("NFC", text) != text:
        checks.append(Fail("NFC normalization required"))

    # 2. Legacy encoding check
    if has_legacy_glyph_artifacts(text):
        checks.append(Fail("Legacy ASCII glyph encoding detected"))

    # 3. Conjunct validity
    for conjunct in extract_conjuncts(text):
        if not is_well_formed_conjunct(conjunct):
            checks.append(Fail(f"Malformed conjunct: {conjunct}"))

    # 4. Mātrā ordering
    for matra_seq in extract_matra_sequences(text):
        if not is_valid_matra_order(matra_seq):
            checks.append(Fail(f"Mātrā order error: {matra_seq}"))

    # 5. Bad punctuation
    if uses_dot_as_purna_virama(text):
        checks.append(Fail("Use । not . for sentence end"))
    if has_double_hyphen(text):
        checks.append(Fail("Use em-dash —, not double hyphen"))

    # 6. Banned chars
    for ch in text:
        if is_in_legacy_kruti_dev_range(ch):
            checks.append(Fail(f"Kruti Dev codepoint detected: {hex(ord(ch))}"))

    return ValidationResult(checks)
```

Implementation lives in `tools/devanagari/validator.py`.

---

## Tooling

| Tool | Purpose |
|---|---|
| `indic-nlp-library` | Hindi tokeniser + normaliser |
| `Aksharantar` | Transliteration (when needed for ASR / TTS) |
| `harfbuzz` (via uharfbuzz) | Shaping engine for validation |
| `fonttools` | Font inspection (verify OFL fonts only) |
| `freetype-py` | Render-test fixtures |

---

## Annual font review

Every January, verify:
- All OFL fonts in `assets/fonts/` still under OFL (license file present
  and unmodified)
- Google Fonts versions match local versions (re-download to confirm)
- New approved fonts considered (the Hindi font ecosystem grows yearly)
- Banned-font detection regex updated (new shareware fonts surface)
