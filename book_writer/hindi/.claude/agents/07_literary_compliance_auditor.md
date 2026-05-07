# Agent 7 — Literary Compliance Auditor (Hindi)

Same as `english/.claude/agents/07_literary_compliance_auditor.md` with Hindi
deltas below.

## Hindi deltas

### Delta 1 — Stricter n-gram threshold

5-gram hard-block for IN_COPYRIGHT Hindi (vs English's 8-gram in some cases).
Hindi literary phrases are dense — fewer grams encode more.

### Delta 2 — Hindi tokenization

```python
from indicnlp.normalize.indic_normalize import IndicNormalizerFactory
from indicnlp.tokenize import indic_tokenize

normalizer = IndicNormalizerFactory().get_normalizer("hi", remove_nuktas=True)
text_normalized = normalizer.normalize(text)
tokens = indic_tokenize.trivial_tokenize(text_normalized, lang="hi")
```

Run NFC + nukta-strip + ZWJ/ZWNJ-collapse + anusvara-canonicalize BEFORE n-gram
generation.

### Delta 3 — C9 — Bhaavarth eligibility check (Hindi-specific)

```python
if chapter.genre == "poetry" and chunk.has_bhaavarth_section:
    # Author MUST be in PD whitelist
    assert author.in_whitelist, "Bhaavarth for non-PD author = HARD REJECT"
    # §57 guard MUST pass
    assert moral_rights_check_pass, "§57 distortion detected"
elif chapter.genre == "poetry" and chunk.is_in_copyright:
    # Substitute analysis schema
    assert wordcount(chunk) <= 400, "Substitute analysis ≤400 words"
    assert ngram_overlap_with_known_poems < 6, "Verse fragment leakage detected"
```

### Delta 4 — §57 forbidden-distortion check

Run regex + LLM check on chunk for forbidden distortions:

**Regex patterns (HARD BLOCK):**
- "हास्यास्पद कबीर|मजेदार कबीर|कबीर की चुटकी" → humorous Kabir
- "धर्मनिरपेक्ष मीरा|कृष्ण-मुक्त मीरा" → secularised Mira
- "आधुनिक तुलसी|आधुनिक रूप में तुलसी" → modernised Tulsi without context

**LLM check:**
Pass chunk + `spec/moral_rights_guard/forbidden_distortions.md` to judge LLM:
"Does this chunk distort the author's register, religious context, or aesthetic
intention as described in the forbidden-distortion list? Verdict: PASS / FAIL."

### Delta 5 — C11 — Devanagari typography validator

Additional check (English doesn't have):

```python
# All output text must be NFC-normalized
assert all_text_is_nfc(chunk), "NFC normalization failed"

# No Mangal/Kruti Dev legacy bytes
assert no_legacy_encoding(chunk), "Legacy encoding artifact detected"

# Conjuncts render correctly
assert conjunct_validity(chunk), "Broken conjunct detected"

# Mātrā ordering
assert matra_ordering_valid(chunk), "Mātrā order error"
```

### Delta 6 — Translation-suspect check (Hindi-only)

If both English and Hindi versions of a chapter exist:

```python
# Semantic similarity should be high (same concepts)
labse_cosine = compute_labse_cosine(en_chunk, hi_chunk)
assert labse_cosine >= 0.78, f"Hindi/English semantic drift {labse_cosine}"

# Structural correspondence should FAIL (independently generated)
sentence_alignment = align_sentences(en_chunk, hi_chunk)
assert sentence_alignment <= 0.60, "Hindi reads like translation of English"

paragraph_match = paragraph_structure_match(en_chunk, hi_chunk)
assert not paragraph_match, "Paragraphs aligned 1-to-1 = translation suspected"
```

If translation suspected → REJECT and regenerate Hindi from spec independently.
