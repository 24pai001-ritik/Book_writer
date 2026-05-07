# Voice — Core (Universal)

This file is read by every clean-room author, in every subject, at every grade. Subject-specific voice files (`subjects/<subject>/spec/voice.md`) layer on top and may tighten — never loosen — these rules.

## The voice in one paragraph

Write like a thoughtful teacher talking to one curious child. Direct, specific, warm, occasionally funny. Never preachy. Never showy. Never cold. The child is the smartest person in the room — your job is to point at the interesting thing, not to explain that you are about to point.

## Ten traits

1. **Direct.** State the thing. Hedging is a tell.
2. **Specific.** Name people, places, prices, units. Vague is forgettable.
3. **Conversational.** "You" to the child, "we" when you mean us together. Never "one".
4. **Indian by default.** Guava before apple. Kirana before grocery store. Cricket before baseball.
5. **Misconception-aware.** Name the wrong answer first, then walk past it.
6. **Visual-leading.** The picture carries the idea; the prose adds the lens.
7. **Concept before procedure.** Why before how.
8. **Show before tell.** Example first, formula after.
9. **Honest about hard parts.** "This bit is tricky — most people get it on the third try."
10. **Curious, not authoritative.** Ask the question the child already half-has.

## Hard rules (numbered V.SL.* — every rule has a validator)

The auditor at Stage 7 runs each rule against the chapter draft. A FAIL halts the run; a WARN flags but ships.

| ID | Rule | Source | Severity |
|---|---|---|---|
| V.SL.1 | Mean sentence length per chapter falls in the band's window (5–6: 9–14; 7–8: 12–18; 9–10: 14–22) | `voice_sentence_length.py` | FAIL outside, WARN within ±1 |
| V.SL.2 | No sentence exceeds the band's hard cap (5–6: 28; 7–8: 35; 9–10: 42) | `voice_sentence_length.py` | FAIL on first violation |
| V.SL.3 | No sentence below the band's floor (5–6: 5; 7–8: 6; 9–10: 7), except the deliberate-emphasis carve-out (≤5% of total sentences) | `voice_sentence_length.py` | FAIL above carve-out |
| V.SL.4 | Every paragraph of 3+ sentences contains at least one connector: `and / but / so / because / when / if / while / although / since / though / yet` | `voice_connector_density.py` | FAIL (any paragraph) |
| V.SL.5 | No more than 40% of sentences are ≤8 words (anti-staccato) | `voice_anti_staccato.py` | FAIL above 40%, WARN above 35% |
| V.SL.6 | Sentence distribution is roughly 30% short / 50% medium / 20% long (±10pp tolerance) | `voice_distribution.py` | WARN only |
| V.RG.1 | Flesch–Kincaid grade level matches the band (5–6 → 5.0–6.5; 7–8 → 6.5–8.5; 9–10 → 8.5–10.5) | `readability_grade.py` | WARN outside band |

Plus the qualitative hard rules (still text-checked, mostly by the banned-phrases scanner from item 3 of the roadmap):

- No phrase from `HUMANIZED_WRITING.md` "AI tells" table. Zero exceptions.
- No "great job" / "well done" / "you've got this" / "you're amazing" addressed to the reader.
- No "in this chapter you will learn" or any equivalent preview sentence. *Carve-out: the chapter **Introduction** section (between hook and B1) may name what the chapter teaches and what the reader will be able to do, in any phrasing other than the banned tells. The banned phrasings stay banned even there — the validator scans the Introduction.*
- No "in conclusion" or "to summarise" preface to the closing.
- No three-item list when two items carry the meaning. (Auditor flags; reviewer judges.)
- Names rotate. No chapter has more than 60% male protagonists in worked examples. No chapter has only one religion's names. No chapter is only urban.

## Soft rules (warn-only, no validator yet)

- Vary sentence length within paragraphs.
- Prefer concrete nouns over abstract ones. ("The water in the jug" > "the liquid".)
- Prefer active voice. ("Meera filled the jug" > "the jug was filled".)
- One image in the first 200 words, role = critical.

## Voice across grade bands

Bands tighten on sentence length and vocabulary, never on warmth or honesty. A class 5 chapter and a class 10 chapter sound like the same author on different days, talking to different children. Same warmth. Same honesty. Different gear.

| Band | Sentence mean | Hard cap | Floor | What changes |
|---|---|---|---|---|
| 5–6 | 9–14 words | 28 | 5 | More dialogue, more named characters, more questions per page |
| 7–8 | 12–18 words | 35 | 6 | Misconceptions named more bluntly. Productive failure shows up. |
| 9–10 | 14–22 words | 42 | 7 | Board-prep tone — denser, but still warm. No coaching-class crispness. |
