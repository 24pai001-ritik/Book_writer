# NCERT English Textbook Fingerprints — Catalogue

> **Status:** V1.0 May 2026. Distilled from the Reasonify deep-research
> deliverable (compass_artifact 2026). 40 fingerprint patterns.
>
> **Purpose:** This is an Agent 7 reference. Every pattern is something a
> chunk MUST NOT exhibit. The pattern is a *fingerprint* — its presence
> signals derivative authorship even when no exact NCERT phrase is reused.
>
> **Detection method per fingerprint** is named below the pattern.

---

## Schema

Each fingerprint carries:

```
FP-EN-NN: <one-line label>
  Pattern: <what to detect>
  Why it's a fingerprint: <signal of derivative authorship>
  Detection: <regex | n-gram | LLM-judge | structural | manual>
  Action: <HARD BLOCK | SOFT WARN | MANUAL REVIEW>
  Where it appears: <NCERT textbooks/grades>
```

---

## Section A — Structural fingerprints (1–10)

These are NCERT's chapter architecture patterns. Reproducing the
structure is reproducing protectable selection-and-arrangement.

### FP-EN-01: "Working with the text" section heading
- **Pattern:** Section header literally "Working with the text" / "Working
  with the poem" / "Working with words"
- **Why:** NCERT-specific phrasing for comprehension exercises; not
  generic English-pedagogy phrasing
- **Detection:** regex on section headings
- **Action:** HARD BLOCK
- **Where:** Cl 6–10 across most NCERT English textbooks

### FP-EN-02: "Speaking and writing" sub-section heading
- **Pattern:** Section header "Speaking and writing" or "Speaking" + "Writing"
  paired
- **Why:** NCERT's pedagogical division; replicating it = structural copying
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 6–10

### FP-EN-03: "Before You Read" pre-reading prompts
- **Pattern:** Section header "Before You Read" + 2–4 short prompt
  questions
- **Why:** NCERT's signature pre-reading scaffolding
- **Detection:** regex
- **Action:** HARD BLOCK; replace with Reasonify "Hook" or "Setting In"
- **Where:** Cl 7–10 First Flight / Beehive

### FP-EN-04: "Comprehension Check" mid-chapter break
- **Pattern:** Mid-chapter section labelled "Comprehension Check"
- **Why:** NCERT's signature mid-chapter pause structure
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 7–10 prose chapters

### FP-EN-05: Question numbering style "I." / "1." / "(a)"
- **Pattern:** Roman-Roman-Roman + Arabic + lower-alpha nesting style
  characteristic of NCERT exercise sections
- **Why:** Specific selection-and-arrangement of question hierarchy
- **Detection:** structural — flag if exact pattern appears in 3+ consecutive
  question groups
- **Action:** SOFT WARN; require numbering variation
- **Where:** All NCERT English textbooks

### FP-EN-06: "Read and Enjoy" / "Read Aloud" instructions
- **Pattern:** Direct instructional phrases used at chapter openings
- **Why:** NCERT's voice; not generic pedagogical
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 5–7

### FP-EN-07: Chapter sub-numbering with author-then-title order
- **Pattern:** "Lesson 4: The Lost Child by Mulk Raj Anand" — author appears
  AFTER title in prescribed format
- **Why:** NCERT's specific bibliographic order
- **Detection:** structural
- **Action:** SOFT WARN; reorder format
- **Where:** Cl 9–10

### FP-EN-08: Three-paragraph chapter introduction
- **Pattern:** Pre-text introduction in exactly 3 paragraphs covering (1)
  context, (2) author, (3) what to expect
- **Why:** NCERT's chapter prelude formula
- **Detection:** LLM-judge structural match
- **Action:** SOFT WARN; vary paragraph count to 1–2 or 4–5
- **Where:** Cl 8–10

### FP-EN-09: Glossary at end-of-chapter format
- **Pattern:** End-of-chapter "Glossary" with NCERT's exact word ordering
  (chapter-encounter order vs. alphabetical)
- **Why:** NCERT lists glosses in encounter order, not alphabetical;
  Reasonify chunks should diverge
- **Detection:** structural
- **Action:** SOFT WARN
- **Where:** Cl 6–8

### FP-EN-10: "Note" callouts in italics with specific positioning
- **Pattern:** "*Note:*" callouts mid-chapter at NCERT's specific positions
  (after each major scene break)
- **Why:** Editorial choice
- **Detection:** structural
- **Action:** SOFT WARN
- **Where:** Cl 5–7

---

## Section B — Phrasing fingerprints (11–20)

### FP-EN-11: "with reference to the context"
- **Pattern:** Question stem "with reference to the context"
- **Why:** Not standard English literary terminology; NCERT-specific
- **Detection:** regex
- **Action:** HARD BLOCK in question writing
- **Where:** Cl 9–10

### FP-EN-12: "What does the poet/author wish to convey?"
- **Pattern:** Verbatim question stem
- **Why:** NCERT's signature interpretive prompt
- **Detection:** regex
- **Action:** HARD BLOCK; rephrase
- **Where:** Cl 8–10

### FP-EN-13: "Pick out the lines from the poem that..."
- **Pattern:** Exact question stem
- **Why:** NCERT-formula
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 6–10 poetry

### FP-EN-14: "In your own words, describe..."
- **Pattern:** This stem applied to in-copyright chapter content
- **Why:** Even though stem is generic, in IN_COPYRIGHT mode it asks
  students to paraphrase copyrighted text — Reasonify cannot model the answer
- **Detection:** regex + mode check
- **Action:** HARD BLOCK in IN_COPYRIGHT mode answer modelling
- **Where:** All

### FP-EN-15: "The author/poet says..." answer-stub
- **Pattern:** Answer modelling that begins "The author says..." +
  paraphrase of in-copyright text
- **Why:** Direct adaptation
- **Detection:** regex + LLM-judge
- **Action:** HARD BLOCK
- **Where:** Cl 7–10 IN_COPYRIGHT chapters

### FP-EN-16: "We can see how..."
- **Pattern:** Reasonify analytical prose that drifts into NCERT's
  expository voice
- **Why:** Voice signature
- **Detection:** voice-check (LLM-judge against banned-phrase list)
- **Action:** SOFT WARN
- **Where:** All

### FP-EN-17: "Children, ..." / "Dear children, ..."
- **Pattern:** Direct address to "children"
- **Why:** NCERT's primary-grade voice; Reasonify uses you-form, never
  "children"
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** Cl 5–7

### FP-EN-18: "Activity 1.1" / "Activity X.Y" numbering
- **Pattern:** Activity numbering carried over from NCERT
- **Why:** Structural fingerprint
- **Detection:** regex
- **Action:** HARD BLOCK
- **Where:** All (especially Science-influenced English chapters)

### FP-EN-19: "Look at the picture" + caption verbatim
- **Pattern:** Image instruction matches NCERT's exact phrasing for
  the same visual
- **Why:** Captions are short literary works; verbatim match = reproduction
- **Detection:** n-gram
- **Action:** HARD BLOCK
- **Where:** Cl 5–7 Santoor / Poorvi

### FP-EN-20: "Discuss in pairs" / "Work in groups of four"
- **Pattern:** Specific group-size instructions
- **Why:** Pedagogical choice; NCERT picks specific group sizes per activity
- **Detection:** regex
- **Action:** SOFT WARN; vary
- **Where:** All

---

## Section C — Content-pattern fingerprints (21–30)

### FP-EN-21: NCERT character names in fresh examples
- **Pattern:** Reasonify-original comprehension passages reuse character
  names from NCERT chapters (e.g., "Margie" from Asimov, "Wanda" from
  Estes' "Hundred Dresses")
- **Why:** Signals the writer was reading NCERT while writing
- **Detection:** named-entity scan against NCERT character database
- **Action:** HARD BLOCK
- **Where:** All

### FP-EN-22: NCERT setting reuse
- **Pattern:** Fresh comprehension passage set in same town/region/
  institution as the NCERT chapter being analysed
- **Why:** Same writer-was-reading-NCERT signal
- **Detection:** LLM-judge against `chapter_meta.setting`
- **Action:** HARD BLOCK
- **Where:** All

### FP-EN-23: Plot-beat preservation
- **Pattern:** Comprehension passage or worked example follows the same
  plot sequence as the NCERT chapter (problem → escalation → resolution
  in matching beats)
- **Why:** Plot is protectable expression
- **Detection:** plot-judge LLM (Stage 3 cascade)
- **Action:** HARD BLOCK
- **Where:** All

### FP-EN-24: Character-arc tracking
- **Pattern:** Character interpretation describes a transformational arc
  ("she begins fearful, gains courage, ends transformed")
- **Why:** Arc tracking is plot retelling
- **Detection:** LLM-judge (Stage 4 cascade)
- **Action:** HARD BLOCK in IN_COPYRIGHT mode
- **Where:** All IN_COPYRIGHT chapters

### FP-EN-25: NCERT-specific dialogue paraphrase
- **Pattern:** Reasonify chunk includes a paraphrase of dialogue from the
  NCERT chapter (e.g., "the king demanded to know who was the wisest
  person"  — paraphrasing Tolstoy's "The Three Questions")
- **Why:** Dialogue is highly protectable
- **Detection:** LLM-judge with NCERT chapter reference
- **Action:** HARD BLOCK
- **Where:** All

### FP-EN-26: Triple overlap (character + setting + plot beat)
- **Pattern:** Three-way overlap — same character function + same
  setting type + same plot beat sequence — even with renamed entities
- **Why:** Multi-axis match = derivative; this is the *Blackwood* test
  applied with skill
- **Detection:** triple-overlap detector (Stage 5 cascade); 2 of 3 = WARN,
  3 of 3 = HARD BLOCK
- **Action:** Per cascade
- **Where:** All

### FP-EN-27: Verbatim animal/object names from fables
- **Pattern:** Specific animal names ("Mongoose Rikki-Tikki-Tavi"-style
  named animals) carried into fresh examples
- **Why:** Names are protectable expression
- **Detection:** named-entity scan
- **Action:** HARD BLOCK
- **Where:** Cl 5–7 fable chapters

### FP-EN-28: NCERT's specific cultural framing
- **Pattern:** "In our country, India,..." or "Indian children must
  understand..." framings characteristic of NCERT didactic voice
- **Why:** Voice signature
- **Detection:** regex + voice-check
- **Action:** SOFT WARN
- **Where:** All

### FP-EN-29: Author biography paragraph order
- **Pattern:** Author bio that follows NCERT's order: birth-year/place →
  major works → "is regarded as..." → connection-to-this-chapter
- **Why:** Selection-and-arrangement of biographical facts
- **Detection:** structural LLM-judge
- **Action:** SOFT WARN; vary order (open with chapter relevance, close
  with biography)
- **Where:** Cl 8–10

### FP-EN-30: NCERT's poem analysis schema
- **Pattern:** Poem analysis ordered (1) summary, (2) themes, (3) figures
  of speech listed
- **Why:** NCERT's three-step poem analysis is replicated industry-wide;
  Reasonify breaks the schema
- **Detection:** structural
- **Action:** SOFT WARN; use TYPE-FREQUENCY-EFFECT triples instead
- **Where:** Cl 6–10 poetry

---

## Section D — Question-bank fingerprints (31–40)

### FP-EN-31: Verbatim NCERT question text in exam-prep section
- **Pattern:** Question reproduced verbatim from NCERT's "Working with the
  text" section
- **Why:** NCERT questions are short literary works
- **Detection:** n-gram
- **Action:** ALLOWED if attributed `[NCERT]` AND original answer modelled;
  HARD BLOCK if unattributed OR if answer is paraphrase of NCERT
- **Where:** All

### FP-EN-32: Answer modelling that paraphrases NCERT chapter
- **Pattern:** Reasonify's modelled answer to a comprehension question
  is essentially a paraphrase of the relevant NCERT passage
- **Why:** Adaptation
- **Detection:** LLM-judge against `chapter_meta.passage_for_question`
- **Action:** HARD BLOCK
- **Where:** All IN_COPYRIGHT mode

### FP-EN-33: "MCQ option (D) — All of the above" pattern overuse
- **Pattern:** MCQ distractor design that uses "All of the above" or
  "None of the above" in NCERT's signature ratio
- **Why:** Distractor-design fingerprint
- **Detection:** structural
- **Action:** SOFT WARN
- **Where:** Cl 9–10

### FP-EN-34: Question difficulty ladder follows NCERT order
- **Pattern:** Question 1 = easy recall, Question 2 = inference, etc., in
  NCERT's exact ladder
- **Why:** Selection-and-arrangement
- **Detection:** structural
- **Action:** SOFT WARN
- **Where:** All

### FP-EN-35: "Long answer type" / "Short answer type" labels
- **Pattern:** Question categorisation using NCERT's exact labels
- **Why:** CBSE-aligned but NCERT-flavoured
- **Detection:** regex
- **Action:** ALLOWED (CBSE convention) — but vary phrasing where possible
- **Where:** Cl 9–10

### FP-EN-36: Five-mark / three-mark / two-mark grouping order
- **Pattern:** Exam-prep questions grouped 2-mark first, then 3-mark, then
  5-mark, in NCERT order
- **Why:** Convention that matches NCERT; Reasonify books are CBSE-aligned
  so this is allowed if not exhaustively mirrored
- **Detection:** structural
- **Action:** ALLOWED
- **Where:** Cl 9–10

### FP-EN-37: "HOTS" labelling as NCERT does
- **Pattern:** "HOTS (Higher Order Thinking Skills)" labelled questions
  appearing in NCERT's positions
- **Why:** CBSE convention; allowed but not in NCERT's exact slots
- **Detection:** structural
- **Action:** SOFT WARN
- **Where:** Cl 9–10

### FP-EN-38: Reference-to-context (RTC) extract selection
- **Pattern:** Reasonify RTC extracts choose the same passages NCERT
  question banks excerpt
- **Why:** Selection-and-arrangement of extracts
- **Detection:** passage-hash overlap with NCERT-question-bank
- **Action:** SOFT WARN; choose different extracts where pedagogically
  equivalent
- **Where:** Cl 9–10 IN_COPYRIGHT chapters

### FP-EN-39: Vocabulary-question word selection
- **Pattern:** Reasonify's chosen vocabulary words for glossing match
  NCERT's chosen vocabulary words (especially in narrowly difficult words
  where NCERT had clear editorial choice)
- **Why:** Selection-and-arrangement
- **Detection:** word-list overlap with NCERT glossary
- **Action:** SOFT WARN if >70% overlap; require diversification
- **Where:** All

### FP-EN-40: Comprehension question count matches NCERT exactly
- **Pattern:** Reasonify produces exactly the same number of comprehension
  questions as NCERT's "Working with the text"
- **Why:** Selection-and-arrangement; trivially avoidable
- **Detection:** structural — count match
- **Action:** SOFT WARN; vary count
- **Where:** All

---

## Detection summary

- **HARD BLOCK count:** 17 fingerprints (Agent 7 must reject)
- **SOFT WARN count:** 21 fingerprints (Agent 7 flags; editor reviews)
- **ALLOWED-with-condition count:** 2 fingerprints

Total: 40 (with allowance for catalogue growth as new patterns surface
in production).
