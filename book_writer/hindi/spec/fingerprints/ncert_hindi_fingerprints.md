# NCERT Hindi Textbook Fingerprints — Catalogue

> **Status:** V1.0 May 2026. Distilled from the Reasonify deep-research
> deliverable. 40 fingerprint patterns specific to NCERT Hindi textbooks
> (Veena Cl 5, Malhar Cl 6/7/8, Kshitij/Kritika/Sparsh/Sanchayan Cl 9–10
> legacy + Ganga 2026).
>
> **Read `english/spec/fingerprints/ncert_english_fingerprints.md` first.**
> The detection methodology is identical. This file lists Hindi-specific
> patterns.

---

## Section A — Hindi structural fingerprints (1–10)

### FP-HI-01: "पाठ से" (paath se) section heading
- **Pattern:** Section header literally "पाठ से" / "पाठ से आगे"
- **Why:** NCERT-signature comprehension-section header
- **Detection:** regex on Devanagari section headings (post-NFC)
- **Action:** HARD BLOCK
- **Where:** Cl 6–10 across all NCERT Hindi textbooks

### FP-HI-02: "भाषा की बात" (bhasha ki baat) heading
- **Pattern:** Sub-section header "भाषा की बात"
- **Why:** NCERT-signature grammar-aside header
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 6–10

### FP-HI-03: "अनुमान और कल्पना" (anumaan aur kalpana) heading
- **Pattern:** Section header "अनुमान और कल्पना"
- **Why:** NCERT-specific creative-writing header
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 6–8 Malhar

### FP-HI-04: "विचार-विमर्श" (vichaar-vimarsh) heading
- **Pattern:** Section header "विचार-विमर्श"
- **Why:** NCERT-signature discussion-prompt header
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 7–10

### FP-HI-05: "कुछ करने को" (kuchh karne ko) heading
- **Pattern:** End-of-chapter activities header
- **Why:** NCERT-signature activity-prompt header
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 5–7

### FP-HI-06: "कविता से" (kavita se) heading for poems
- **Pattern:** Poem-comprehension section header
- **Why:** NCERT-signature
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 6–10 poetry chapters

### FP-HI-07: "लेखक से परिचय" (lekhak se parichay) heading
- **Pattern:** Author introduction section header
- **Why:** NCERT-signature; Reasonify uses different framing
- **Detection:** regex
- **Action:** HARD BLOCK; replace with section like "रचयिता" or "लेखक का संदर्भ"
- **Where:** Cl 8–10

### FP-HI-08: "शब्दार्थ" / "शब्द-कोश" (shabdaarth / shabd-kosh) glossary
- **Pattern:** End-of-chapter glossary in NCERT's word-encounter order
- **Why:** Selection-and-arrangement
- **Detection:** structural
- **Action:** ALLOWED for the heading itself (शब्दार्थ is convention) but
  word selection must NOT overlap >70% with NCERT's selected words
- **Where:** Cl 5–10

### FP-HI-09: Three-paragraph chapter prelude
- **Pattern:** Pre-chapter introduction in exactly 3 paragraphs covering
  context / author / thematic prompt
- **Why:** NCERT formula
- **Detection:** LLM-judge
- **Action:** SOFT WARN
- **Where:** Cl 8–10

### FP-HI-10: Question numbering "(क)/(ख)/(ग)" sequence
- **Pattern:** Bengali-style क-ख-ग alphabetic question subdivision
  matching NCERT's exact sequence
- **Why:** Convention-overlap; allowed but must vary
- **Detection:** structural
- **Action:** SOFT WARN
- **Where:** Cl 7–10

---

## Section B — Hindi phrasing fingerprints (11–20)

### FP-HI-11: "अपने शब्दों में लिखिए"
- **Pattern:** "अपने शब्दों में लिखिए" / "अपने शब्दों में बताइए"
- **Why:** Asks student to paraphrase copyrighted text in IN_COPYRIGHT mode
- **Detection:** regex + mode check
- **Action:** HARD BLOCK in answer modelling (IN_COPYRIGHT mode)
- **Where:** Cl 7–10

### FP-HI-12: "लेखक/कवि कहना चाहता है"
- **Pattern:** "लेखक कहना चाहता है" / "कवि क्या कहना चाहता है"
- **Why:** NCERT signature stem
- **Detection:** regex
- **Action:** HARD BLOCK; rephrase to "रचना का अर्थ" or "कवि की चिंता"
- **Where:** Cl 6–10

### FP-HI-13: "इन पंक्तियों का भाव स्पष्ट कीजिए"
- **Pattern:** "इन पंक्तियों का भाव स्पष्ट कीजिए"
- **Why:** NCERT bhaavarth-elicitation stem
- **Detection:** regex
- **Action:** HARD BLOCK; rephrase
- **Where:** Cl 7–10 poetry

### FP-HI-14: "बच्चों, ..." / "प्यारे बच्चों, ..."
- **Pattern:** Direct address to "children"
- **Why:** NCERT primary-grade voice; Reasonify uses आप-form universally
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 5–7

### FP-HI-15: "तुम जानते हो कि..." (instructional तू/तुम)
- **Pattern:** Instructional voice using तू/तुम (not in quoted dialogue)
- **Why:** Voice signature; Reasonify uses आप-form
- **Detection:** regex with quote-context exclusion
- **Action:** HARD BLOCK
- **Where:** Cl 5–8

### FP-HI-16: "हम देख सकते हैं कि..." (NCERT analytical drift)
- **Pattern:** "हम देख सकते हैं कि..." / "हमें यह समझना चाहिए कि..."
- **Why:** Voice signature
- **Detection:** regex
- **Action:** SOFT WARN
- **Where:** Cl 7–10

### FP-HI-17: "क्रियाकलाप" / "क्रियाकलाप 1" numbering
- **Pattern:** Activity numbering
- **Why:** Structural fingerprint
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** All

### FP-HI-18: "चित्र देखिए और बताइए" verbatim
- **Pattern:** "चित्र देखिए और बताइए..." caption-instruction
- **Why:** Caption verbatim match
- **Detection:** n-gram
- **Action:** HARD BLOCK
- **Where:** Cl 5–7

### FP-HI-19: "हमारे देश भारत में..." framings
- **Pattern:** "हमारे देश भारत में..." / "भारतीय बच्चों को..."
- **Why:** NCERT didactic-voice signature
- **Detection:** regex
- **Action:** SOFT WARN
- **Where:** All

### FP-HI-20: "मित्रों के साथ चर्चा कीजिए" (specific group instruction)
- **Pattern:** "मित्रों के साथ चर्चा कीजिए" / "जोड़ी में काम कीजिए"
- **Why:** NCERT-formula for collaborative tasks
- **Detection:** regex
- **Action:** SOFT WARN; vary
- **Where:** Cl 6–10

---

## Section C — Hindi content-pattern fingerprints (21–30)

### FP-HI-21: NCERT character names in fresh stories
- **Pattern:** Reasonify-original comprehension passages reuse character
  names (हलकू / गुलकीबाई / होरी from Premchand; मंत्र-protagonist names; etc.)
- **Why:** Same writer-was-reading-NCERT signal
- **Detection:** named-entity scan
- **Action:** HARD BLOCK
- **Where:** All

### FP-HI-22: NCERT village/setting names reused
- **Pattern:** Fresh comprehension set in same पंचायत / कस्बा / कक्षा as the
  NCERT chapter being analysed (e.g., Premchand's Belari)
- **Why:** Setting-reuse signal
- **Detection:** LLM-judge
- **Action:** HARD BLOCK
- **Where:** All

### FP-HI-23: Plot-beat preservation in fresh stories
- **Pattern:** Comprehension passage follows NCERT plot beats (e.g.,
  protagonist's choice → consequence → moral revelation in matching beats)
- **Why:** Plot is protectable
- **Detection:** plot-judge LLM
- **Action:** HARD BLOCK
- **Where:** All

### FP-HI-24: Character-arc tracking (paatra-vivartan)
- **Pattern:** "हलकू पहले डरा हुआ था, फिर साहसी बना, अंत में बदल गया" — arc
  retelling
- **Why:** Plot retelling
- **Detection:** character-judge LLM
- **Action:** HARD BLOCK in IN_COPYRIGHT mode
- **Where:** All IN_COPYRIGHT chapters

### FP-HI-25: Dialogue paraphrase
- **Pattern:** Reasonify chunk includes paraphrase of in-copyright dialogue
- **Why:** Dialogue is highly protectable
- **Detection:** LLM-judge against `chapter_meta.dialogue_set`
- **Action:** HARD BLOCK
- **Where:** All IN_COPYRIGHT chapters

### FP-HI-26: Triple overlap (paatra + sthal + ghatna-krama)
- **Pattern:** Three-way overlap — same character function + same setting
  type + same plot sequence — even with renamed entities
- **Why:** Multi-axis match
- **Detection:** triple-overlap detector
- **Action:** 2 of 3 = WARN, 3 of 3 = HARD BLOCK
- **Where:** All

### FP-HI-27: NCERT-specific cultural framing reused
- **Pattern:** Fresh examples invoking the same festival / religious /
  caste contexts as NCERT's example
- **Why:** Selection-and-arrangement of cultural register
- **Detection:** LLM-judge
- **Action:** SOFT WARN
- **Where:** Cl 7–10

### FP-HI-28: Author bio in NCERT order
- **Pattern:** जन्म-वर्ष/स्थान → प्रमुख रचनाएँ → "साहित्य-जगत में..." → इस अध्याय से संबंध
- **Why:** Selection-and-arrangement
- **Detection:** structural LLM-judge
- **Action:** SOFT WARN; vary order
- **Where:** Cl 8–10

### FP-HI-29: Bhaavarth that mirrors NCERT's bhaavarth selection
- **Pattern:** Reasonify bhaavarth (PD only) covers the same line-set NCERT's
  question bank treats; with similar framing
- **Why:** Even for PD, selection mirror = derivative editorial choice
- **Detection:** LLM-judge against NCERT question bank
- **Action:** SOFT WARN; choose different lines or different framing
- **Where:** Cl 6–10 PD poetry only (bhaavarth doesn't apply to in-copyright)

### FP-HI-30: छंद/अलंकार listing in NCERT order
- **Pattern:** Sequential listing of छंद → अलंकार → रस in NCERT's exact
  order, with same examples
- **Why:** Selection-and-arrangement
- **Detection:** structural
- **Action:** SOFT WARN
- **Where:** Cl 9–10

---

## Section D — Question-bank fingerprints (31–40)

### FP-HI-31: Verbatim NCERT question text
- **Pattern:** Question reproduced verbatim from "पाठ से"
- **Why:** Questions are short literary works
- **Detection:** n-gram
- **Action:** ALLOWED if attributed `[NCERT]` AND original answer; HARD
  BLOCK if not
- **Where:** All

### FP-HI-32: Answer paraphrasing in-copyright passage
- **Pattern:** Modelled answer is essentially a paraphrase of the relevant
  in-copyright NCERT passage
- **Why:** Adaptation
- **Detection:** LLM-judge
- **Action:** HARD BLOCK in IN_COPYRIGHT mode
- **Where:** All IN_COPYRIGHT chapters

### FP-HI-33: Bhaavarth that retells more than analyses (PD chapters)
- **Pattern:** Bhaavarth degenerating into prose paraphrase of poem
- **Why:** Even for PD, this drift produces output that competes with the
  poem rather than illuminates it; Civic Chandran four-factor test fails
  on factor (c) market competition
- **Detection:** LLM-judge — "Is this bhaavarth analytical or substitutive?"
- **Action:** SOFT WARN; require structural breakdown (शब्दार्थ + अन्वय
  + भावार्थ + विशेष — not flat retelling)
- **Where:** Cl 6–10 PD poetry

### FP-HI-34: MCQ option pattern overuse
- **Pattern:** "इनमें से कोई नहीं" / "उपर्युक्त सभी" in NCERT's signature ratio
- **Why:** Distractor-design fingerprint
- **Detection:** structural
- **Action:** SOFT WARN
- **Where:** Cl 9–10

### FP-HI-35: "लघु उत्तरीय" / "दीर्घ उत्तरीय" labels
- **Pattern:** CBSE-aligned question categorisation labels
- **Why:** Convention; allowed
- **Detection:** regex
- **Action:** ALLOWED
- **Where:** Cl 9–10

### FP-HI-36: Mark grouping order (2/3/5/8)
- **Pattern:** Question grouping by mark value in NCERT order
- **Why:** Convention; allowed
- **Detection:** structural
- **Action:** ALLOWED
- **Where:** Cl 9–10

### FP-HI-37: रचनात्मक writing prompt in NCERT positions
- **Pattern:** Creative-writing prompt at NCERT's exact slot
- **Why:** Selection-and-arrangement
- **Detection:** structural
- **Action:** SOFT WARN
- **Where:** Cl 9–10

### FP-HI-38: RTC extract selection (poetry)
- **Pattern:** Reasonify RTC extracts from poems choose NCERT's signature
  passages
- **Why:** Selection-and-arrangement of extracts
- **Detection:** passage-hash overlap
- **Action:** SOFT WARN; choose different extracts
- **Where:** Cl 9–10 poetry

### FP-HI-39: Vocabulary-word selection overlap
- **Pattern:** Reasonify's शब्दार्थ section's selected words match NCERT's
  selected words >70%
- **Why:** Selection-and-arrangement
- **Detection:** word-list overlap
- **Action:** SOFT WARN
- **Where:** Cl 5–10

### FP-HI-40: Number of questions matches NCERT exactly
- **Pattern:** Same count of questions
- **Why:** Trivially avoidable structural mirror
- **Detection:** structural — count match
- **Action:** SOFT WARN
- **Where:** All

---

## Detection summary (Hindi)

- **HARD BLOCK count:** 17 fingerprints
- **SOFT WARN count:** 21 fingerprints
- **ALLOWED-with-condition count:** 2 fingerprints

---

## Hindi-specific notes

1. **NFC normalisation FIRST.** All regex must run after Unicode NFC
   normalisation. Otherwise, the same string encoded two ways evades
   detection.

2. **Tokenizer-aware n-grams.** Use `indic-nlp-library` Hindi tokeniser
   for n-gram generation (not whitespace splitting). Hindi compounds
   and conjuncts make whitespace tokenisation unreliable.

3. **Anusvara canonicalisation.** "वंदना" and "वन्दना" are the same word
   (anusvara vs explicit ्न+द). Canonicalise BEFORE n-gram comparison.

4. **Nukta canonicalisation.** क़ ज़ ड़ फ़ — verify both precomposed
   (U+0958–U+095F) and decomposed (consonant + U+093C) forms produce
   identical hashes.
