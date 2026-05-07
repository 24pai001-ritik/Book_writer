# Agent 2 — Literary Spec Extractor (Hindi)

**Role:** Same as `english/.claude/agents/02_literary_spec_extractor.md`.
This file documents Hindi-specific deltas only.

## Hindi deltas

### Delta 1 — Bhaavarth eligibility flag

For poetry chapters, additionally compute:

```python
def bhaavarth_eligible(author):
    if author.death_year is None:
        return False, "FORBID_FLAG_FOR_REVIEW"
    if author.death_year + 60 < CURRENT_YEAR:
        return True, "PERMIT_FULL"  # paired with §57 guard
    return False, "FORBID_USE_THEMATIC"
```

Set `spec.bhaavarth_eligibility` field accordingly. Agent 5 reads this; if
ineligible, Agent 5 produces abstract analysis only — no bhaavarth.

### Delta 2 — §57 moral-rights flags

For PD-mode authors with §57 sensitivity (Kabir, Tulsi, Mira, Sur, Nirala, Gupt,
Premchand, Subhadra Kumari Chauhan, etc.), set `spec.moral_rights_critical = true`.

This propagates to Agent 5's prompt and Agent 7's audit. Agent 5 must NOT distort
register, religious context, or aesthetic intention. Agent 7 runs the
forbidden-distortion regex/LLM check.

### Delta 3 — Period/movement classification

Hindi periods are different from English. Use:
- आदिकाल (8th-14th c. — Apabhramsha, early)
- भक्तिकाल (14th-17th c. — Kabir, Tulsi, Sur, Mira, Raidas)
- रीतिकाल (17th-19th c. — Bihari, Bhushan, Keshavdas)
- आधुनिक काल भारतेंदु युग (1850-1900)
- आधुनिक काल द्विवेदी युग (1900-1918)
- छायावाद (1918-1936 — Prasad, Nirala, Pant, Mahadevi)
- प्रगतिवाद (1936-1943)
- प्रयोगवाद (1943-1953)
- नई कविता (1953-1965)
- समकालीन (1965-current)

### Delta 4 — Hindi craft elements vocabulary

Use Hindi-specific craft terms:
- छंद (meter): दोहा, चौपाई, सोरठा, कुंडलिनी, मुक्तक, मुक्त छंद
- अलंकार (figure): अनुप्रास, यमक, उपमा, रूपक, अतिशयोक्ति, मानवीकरण
- रस (mood): शृंगार, हास्य, करुण, रौद्र, वीर, भयानक, बीभत्स, अद्भुत, शांत
- काव्य गुण: माधुर्य, ओज, प्रसाद

## Everything else

Same as English Agent 2. Same Chinese wall, same forbidden content list in
IN_COPYRIGHT mode.
