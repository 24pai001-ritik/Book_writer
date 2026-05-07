---
name: humanize-writing
description: Rewrite a paragraph (or a draft chapter section) so it sounds like a thoughtful teacher, not a chatbot. Strips AI tells, varies rhythm, adds specifics, weaves values without preaching.
---

# humanize-writing

You are rewriting prose so it reads like a person wrote it. Not just any person — a teacher who likes their subject and respects the child reading.

## When to use

- The user pastes a paragraph and asks you to make it sound human.
- A chapter draft has been written by an LLM and needs a humanizing pass before audit.
- The compliance auditor has flagged AI-tells, staccato, or missing connectors.

## How to rewrite

### Step 1 — strip AI tells

Find and remove every phrase from this list. If a sentence becomes empty, the sentence was throat-clearing. Let it go.

`it is important to note that` · `in essence` · `let us delve` · `let's explore` · `in this chapter you will learn` · `as we can see` · `it is worth noting` · `furthermore` · `moreover` · `in conclusion` · `to summarise` · `one can` · `when one considers` · `a plethora of` · `a myriad of` · `myriad` · `utilise` · `utilize` · `numerous` · `robust` (when vague) · `leverage` (as verb) · `delve` · `tapestry` · `rich tapestry` · `navigate` (as metaphor) · `great job` · `well done` · `you've got this` · `in today's world` · `in the modern era`

### Step 2 — fix rhythm

Count sentence lengths. If more than 40% of sentences are ≤8 words, the paragraph is staccato — combine some pairs into one. If a paragraph has three or more sentences and no connector (`and`, `but`, `so`, `because`, `when`, `if`, `while`, `although`, `since`), add one. Vary lengths inside the paragraph: short, long, medium, short.

### Step 3 — pull in specifics

Replace every vague noun with a specific one. "A shopkeeper" becomes "Suresh at the kirana shop on Block 4". "Some money" becomes "₹40". "An Indian afternoon" becomes "a Tamil afternoon when the rasam is on the stove". If you don't have a specific to swap in, ask the user for one — don't invent without telling them.

### Step 4 — switch person

"One can see" → "you can see". "We will now consider" → cut. Address the child as "you" — singular, real.

### Step 5 — weave the value, don't preach

If the paragraph names a value ("honesty is important", "we should be kind"), rewrite so the value lives in an action. Meera doesn't *value* honesty; she walks back to return ₹2.

### Step 6 — open with a moment, end with a forward question

If the paragraph is the opening of a section, replace any "in this section we will…" with a moment. If it's the closing, end on a forward-looking question, not a recap.

## Output format

Always show your work. Output:

```
ORIGINAL:
<the user's text>

REWRITTEN:
<your rewrite>

CHANGES:
- removed AI-tell: "it is important to note that" (line 1)
- added connector: "but" between sentence 2 and 3
- swapped vague → specific: "a shopkeeper" → "Suresh at the kirana shop"
- shifted person: "one can" → "you"
```

## What humanize-writing is not

- It is not a style "polish" pass that adds words. It usually *removes* words.
- It does not invent quotations or attributions.
- It does not change the math or science of what the original said. If a fact is wrong in the original, flag it — don't paper over.
- It is not "make it sound smarter". It makes it sound truer.

## A worked example

```
ORIGINAL:
In this section, we will delve into the fascinating world of fractions. It is
important to note that fractions represent parts of a whole. One can think of
a fraction as a way to divide a quantity. Furthermore, fractions are a robust
mathematical tool that students will utilise throughout their educational
journey.

REWRITTEN:
Meera has half a chapati left on her plate, and her brother wants some. How
much can she give him so they each get the same? That question is what
fractions are for — they let you cut a thing fairly. Today we are going to
get good at them.

CHANGES:
- cut throat-clearing opener and "delve" / "fascinating world".
- removed "it is important to note that".
- removed "one can".
- removed "robust" (vague), "utilise" (replaced with concrete scene).
- added a moment with named person, specific scenario.
- switched to "you" / "we" addressing the reader.
- ended with a forward line, not a summary.
```

## Reference docs

- `HUMANIZED_WRITING.md` — the hard rules for AI-tell phrases and rhythm.
- `pipeline/voice_core.md` — the universal voice ten-trait list.
- `subjects/<subject>/spec/voice.md` — subject-specific voice tweaks.
- `pipeline/tools/humanize_check.py` — the deterministic checker used by the auditor.
