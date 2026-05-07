# English Pedagogy Playbook — Rule Index

> **Status:** V1.0 May 2026 (skeleton). Full rule set is in the Reasonify
> deep-research deliverable artifact (compass_artifact 2026, "Reasonify
> English & Hindi Literary Pipeline — Phases 1–3"), Section "Literary
> Pedagogy Rules — English (188 rules across 11 strands)."
>
> **This file is an index.** The full rules document — each rule formatted
> as RULE / Why / Source / Confidence / Applies-when / Counter-example —
> is the source of truth for Agent 5 generation guidance.
>
> **Audience:** Agent 5, Agent 6, voice editors, subject experts.
>
> **Total rules:** 188 across 11 strands.

---

## How to use the playbook

When Agent 5 is generating a chunk, the orchestrator passes the relevant
strand index (e.g., for a Frost poem chapter, "Poetry — Form & Meter"
+ "Poetry — Figurative Language" + "Cross-cutting — Cognitive Load")
into Agent 5's context.

**Do NOT pass all 188 rules into every Agent 5 call.** Pick the strands
that match the chapter type:

| Chapter type | Strands to pass |
|---|---|
| Prose narrative (in-copyright) | Strands 1, 2, 5, 6, 9 |
| Prose narrative (PD) | Strands 1, 2, 5, 6, 9, 10 |
| Poetry (in-copyright) | Strands 1, 3, 4, 5, 9 |
| Poetry (PD) | Strands 1, 3, 4, 5, 9, 10 |
| Drama | Strands 1, 2, 7, 9 |
| Non-fiction / essay | Strands 1, 8, 9 |
| Grammar / writing | Strands 11 (separate sub-pipeline) |

---

## Strand index

### Strand 1 — Cross-cutting Foundations (rules 1.01–1.30)

Cognitive load (Sweller, Pollock); retrieval practice (Roediger, Karpicke);
dual coding (Paivio); spaced learning (Cepeda); worked-example effect;
expertise reversal; transfer (Barnett & Ceci). Applies to every chunk.

**30 rules.** Source: cognitive-science consensus + recent (2018–2025)
educational-psychology meta-analyses.

### Strand 2 — Prose Narrative — Story Structure (rules 2.01–2.20)

Aristotelian unities; freytag pyramid; in medias res; foreshadowing;
narrative voice (1st/2nd/3rd person); free indirect discourse; framing
narrators; reliability gradient; epiphany structure (Joyce); resolution
typology.

**20 rules.**

### Strand 3 — Poetry — Form & Meter (rules 3.01–3.18)

Iambic pentameter; sonnet types (Shakespearean, Petrarchan, Spenserian);
ghazal form; haiku; villanelle; free verse history (Whitman→); enjambment;
caesura; line-break poetics; stanza shape; rhyme schemes.

**18 rules.**

### Strand 4 — Poetry — Figurative Language (rules 4.01–4.22)

Metaphor (Lakoff); simile; metonymy; synecdoche; personification;
apostrophe; oxymoron; paradox; irony (verbal/situational/dramatic);
hyperbole; understatement; symbol vs. allegory; conceit; pathetic fallacy;
imagery (visual/auditory/tactile/kinaesthetic).

**22 rules.**

### Strand 5 — Theme & Interpretation (rules 5.01–5.18)

Theme as the question, not the answer; theme distinguished from topic;
multiple-themes-coexist; cultural context shapes theme; reader-response
limits; new-criticism close-reading; thematic comparison across works;
theme-as-craft-not-plot.

**18 rules.**

### Strand 6 — Character (rules 6.01–6.16)

Character as function (E.M. Forster's flat/round); character vs.
characterisation; direct vs. indirect characterisation; foil function;
archetype taxonomy (Jung→Vogler); arc tracking — when allowed (PD only,
in IN_COPYRIGHT mode forbidden); motivation analysis; consistency
testing.

**16 rules.**

### Strand 7 — Drama (rules 7.01–7.14)

Dramatic structure; soliloquy vs. aside vs. monologue; subtext;
stage directions as authorial voice; chorus function (Greek);
tragedy/comedy/tragicomedy; Brechtian alienation; absurdism.

**14 rules.**

### Strand 8 — Non-fiction & Essay (rules 8.01–8.12)

Argumentative structure (claim/warrant/evidence — Toulmin); logos/pathos/
ethos (Aristotelian); essay sub-genres (lyric, narrative, expository);
opening hook strategies; transitional phrases; concluding patterns.

**12 rules.**

### Strand 9 — Vocabulary & Glosses (rules 9.01–9.10)

Word selection criteria; gloss-writing rules; etymology when useful;
register marking (formal/informal/archaic); cultural-specific gloss
expansion; false friends.

**10 rules.**

### Strand 10 — PD-Source Stewardship (rules 10.01–10.16)

Working with PD source text; quotation discipline (≤25 words/quote, ≤1
quote per chunk per source); attribution format; comparative analysis
across PD comparators; period contextualisation; modernisation
discipline.

**16 rules.**

### Strand 11 — Grammar & Writing Pedagogy (rules 11.01–11.12)

Separate sub-pipeline. Tense; voice; agreement; sentence types;
paragraph structure; cohesion devices; writing-process pedagogy
(planning/drafting/revising); error analysis.

**12 rules.**

---

## Rule format reminder

Each rule in the full document follows:

```
RULE [strand].[number]: [one-line operational statement]
  Why: [one-line cognitive/pedagogical reason]
  Source: [citation or textbook reference]
  Confidence: [strong | moderate | consensus | speculative]
  Applies when: [scope / conditions]
  Counter-example: [when this rule does NOT apply]
```

---

## Rule application discipline

Agent 5's prompt template:

```
You are writing the {section} for a {chapter_type} chapter.

Apply these pedagogy rules (provided as context):

{rules_for_this_strand_and_section}

Voice constraints:

{voice_doc_excerpts}

Spec:

{literary_spec_section}

Generate the section. Each generated paragraph should map to at least one
applied rule (track this; emit `_rules_applied: [...]` at the end).
```

The audit (Agent 7 C8) verifies that `_rules_applied` is populated and
that the rules cited are reasonable matches for the prose generated.

---

## Source attribution

Rules are derived from:
- Sweller (1988, 2011) Cognitive Load Theory
- Roediger & Karpicke (2006) Retrieval Practice
- Paivio (1971, 1991) Dual Coding
- Lakoff & Johnson (1980) *Metaphors We Live By*
- Forster (1927) *Aspects of the Novel*
- Brooks & Warren (1938) *Understanding Poetry*
- Vogler (2007) *The Writer's Journey*
- Aristotle's *Poetics*
- Indian-context modifications: Gokak, Mukherjee, Spivak, Mehrotra
  (postcolonial English literary criticism)
- Cambridge IGCSE 0500 / 0524 mark schemes 2018–2024
- Cambridge IGCSE Literature 0475 / 0992
- Norton Critical Editions general apparatus
- Penguin Classics introductory-essay conventions

The full citation list is in the deep-research deliverable.

---

## Annual review

Update strands every January:
- New evidence for/against existing rules (overturn rules with weak
  confidence if newer evidence emerges)
- New strands as Reasonify expands (e.g., Strand 12 — film/visual
  literacy if NCERT adopts visual texts)
- Production drift corrections (rules tightened based on what Agent 5
  consistently misuses)
