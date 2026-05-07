# Hindi Vyakaran Pedagogy

> **Status:** V0.1 May 2026. Skeleton. Phase 3 deliverable.

**Vyakaran** = Hindi grammar.

Hindi grammar is taught as both a standalone subject (व्याकरण) and as
embedded language work (`भाषा की बात`) within literary chapters. Both
contexts need chunks; this sub-pipeline produces the standalone chunks.

## Why a separate sub-pipeline

- **Sandhi / Samaas / Karaka** are not Western grammar concepts; they
  require their own pedagogy
- **Tense system** in Hindi is unlike English (compound tenses with
  multiple auxiliary structures)
- **Honorifics + register** (आप / तुम / तू, सम्मानार्थ, आदर) are central
  to Hindi grammar in ways no English equivalent exists for
- **Devanagari script pedagogy** — letter recognition, conjunct
  recognition, mātrā usage — for Cl 5–7
- **Sanskrit-tatsama vs. tadbhav distinction** as grammatical marker

## Sub-pipeline architecture

Reuses:
- Voice Doc V1.0 (instructional voice)
- Provenance dossier
- Devanagari validator (Agent 9)
- Schema validation

Distinct:
- Vyakaran topic taxonomy (CBSE Hindi Cl 5–10 grammar curriculum)
- Sandhi/Samaas worked-example templates
- Karaka exercise generators
- Honorific-form practice patterns

## CBSE Hindi vyakaran curriculum reference

- Cl 5–6: वर्णमाला, संज्ञा, सर्वनाम, क्रिया (introductory),
  लिंग, वचन, काल basics
- Cl 7–8: सन्धि (स्वर/व्यंजन), समास taxonomy, क्रिया विशेषण,
  कारक (परिचय), तत्सम-तद्भव
- Cl 9–10: सन्धि (विसर्ग), सम्पूर्ण समास, उपसर्ग-प्रत्यय,
  क्रिया रूप परिवर्तन, अलंकार (overlap with literary), रस (overlap with literary),
  वाक्य परिवर्तन, मुहावरे/लोकोक्तियाँ

## Phase 3 sequencing

After Phase 2 literary corpus complete, activate this. The standalone
vyakaran chunks anchor a separate workbook product (Reasonify Hindi
Vyakaran Cl 5/6/7/8/9/10) — high-margin, low-controversy, evergreen.
