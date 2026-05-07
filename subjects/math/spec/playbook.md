# Math Playbook

How a math chapter is shaped, in this house.

## The five-phase shape of every concept

Each concept in a chapter gets all five phases. Skipping a phase produces a chapter that "covers" the topic but doesn't teach it.

1. **Spark** — a moment from a child's life that contains the concept in disguise. Not labeled. Not introduced. Just sitting there.
2. **Exploration** — the child plays with the moment. Counts something. Measures something. Notices a pattern.
3. **Bridge** — we name what the child noticed. The pattern becomes a definition. This is the only place a definition appears.
4. **Worked example** — one example, fully worked, with the wrong answer named first.
5. **Practice with retrieval** — short questions that pull on the concept *and* on something from earlier in the chapter.

A chapter is N concepts × five phases, plus the hook (which is the spark of concept 1) and a closing question (which seeds the next chapter).

## Misconceptions are the curriculum

Every concept has at least one misconception named in the bridge phase. The misconception is named bluntly:

> A common slip-up: people read 1/2 as "one out of two" and 1/4 as "one out of four", and then think 1/4 must be bigger than 1/2 because four is more than two. The trick is that the bottom number tells you *how many pieces the whole was cut into* — more pieces means smaller pieces.

Misconceptions are coded `M.MATH.<TOPIC>.<n>` and tracked across chapters. A chapter cannot use a misconception code that has not been registered in the global register.

## Concept before procedure

We never open with a procedure. "To add fractions, find a common denominator" is forbidden as an opening. We open with a question — *why* would we want to add fractions? — and the procedure emerges.

## Show, then formalise

Worked examples come *before* the formal statement, not after. A child who has seen three examples can read a formula. A child who has read a formula cannot apply it to three examples.

## Indian context, every example

- Money in ₹.
- Distances in km, but also in *how long it takes to walk*.
- Names rotated across regions.
- Scenarios from real Indian life: kirana shops, water tanks, kabaddi, rangoli, train timings, monsoon rainfall, ration cards, school assemblies.
- No "John buys two apples". Ever.

## Math-specific rules

- **Every formula is named.** "We call this the formula for the area of a rectangle." Names anchor memory.
- **Variables are introduced verbally first.** "Let's call the cost of one guava `g`. So 5 guavas cost `5g`."
- **Symbols use proper Unicode or LaTeX.** ×, ÷, ≈, °, π — never `x` for times or `~` for approximately.
- **Word problems specify units in the question and in the answer.** ₹40 per dozen → ₹40, not 40.
- **Worked examples include a "what could go wrong" line.** "If you wrote 3 × 4 + 2 instead of 3 × (4 + 2), you would get 14 instead of 18 — the brackets tell you what to do first."

## Strands

- **Algebra (A)** — see `strands.md`.
- **Geometry (G)** — see `strands.md`.
- **Statistics (S)** — see `strands.md`.

The strand is declared in the chapter metadata. Strand-specific rules layer on top of this playbook.

## Word budget

Per `pipeline_config.json`:

- Total ≤ 1.2 × source word count.
- `core` 100% of source, `intuition` 4%, `example` 8%, `practice` 30%, `summary` 6%, `callout` 4%.

Going over fails the audit at stage 7.
