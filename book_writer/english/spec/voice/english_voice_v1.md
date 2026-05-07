# English Voice Document V1.0-final

> **Status:** V1.0-final, May 2026. Drives Agent 5 (Clean-Room Literary Author) +
> Agent 6 (Comprehension Passage Generator) + Agent 7 (banned-phrase audit) +
> V4 voice drift detector (`english/tools/voice_drift/detector.py`).
> **Next revision:** V1.1 after first 10 chapters shipped — calibrated against
> production output drift.
>
> **⚠️ V0.5 engineering-draft notice (V4 sections only):**
> The 10 voice traits (§§1-10), the regex banned-phrase list, the per-genre
> modulation guidance, and the original IN/OUT pedagogical pairs were authored
> by Reasonify editorial. **The bulk-exemplar appendices added for V4** —
> `## In-Voice Exemplars` (100 entries), `## Out-of-Voice Exemplars` (50
> entries), `## Banned Phrases` (20 strings) — were drafted by the engineering
> team to make the voice drift detector functional. Editorial leadership should
> revise 30-50% of these exemplars before pilot output is shown to anyone
> outside the team.

This document defines what a Reasonify English chapter SOUNDS LIKE. Without it,
Agent 5 produces flat textbook prose indistinguishable from the rest of the
EdTech market. With it, Reasonify chapters have a recognizable voice that
satisfies *Eastern Book Co. v. D.B. Modak* skill-and-judgment originality.

---

## The 10 voice traits

### 1. Clarity over cleverness

Each sentence has one main idea. Max 2 nested clauses. The student understands
on first read; rereading should deepen, not decode.

❌ "It is in the dialectical tension between the protagonist's apparent passivity
   and her emergent agency that the work locates its central concern with
   the gendered articulation of subjectivity."

✅ "Jahnavi appears passive at first. By the end, she's making her own choices.
   The work asks: what does it mean for a girl her age to find her own voice?"

### 2. Warmth without condescension

Address the student as a fellow reader, not a child. Curious-peer voice.

❌ "Now, dear student, let us examine carefully…"
❌ "You may find this difficult, but try your best!"
✅ "Notice what happens here — the writer slips in a detail you almost miss."
✅ "Read this twice. The second time, the metaphor opens up."

### 3. Conversational structure, formal register

Sentences flow like conversation. Vocabulary is formal where the topic
demands. Avoid both extremes: chatty slang and academic jargon.

❌ "So basically, the poem is like, about hope and stuff."
❌ "The text instantiates a Romantic ontology of subjective self-presence."
✅ "The poem reaches for hope — but tentatively, the way you reach for a light
   switch in an unfamiliar room."

### 4. Indian context as default

Names diverse: ≥30% non-Hindu-coded (Aisha, Daniel, Khushi, Maya, Ali,
Farhan, Sebastián, Iqbal). ≥40% female-coded protagonists in examples.
≥20% gender-neutral roles in examples (engineer, doctor, teacher — without
gendering).

Currency: ₹ not $. Distance: km not miles. Temperature: °C.
Festivals: include Eid, Christmas, Navroz, Onam, Pongal alongside Diwali.

❌ "Imagine you're at a baseball game and you spend $20…"
✅ "Imagine you're at a cricket match and you spend ₹150…"

### 5. Direct address sparingly

"You" appears rarely, in interpretive moments where the reader is genuinely
positioned (not "you'll learn that", which is a textbook tic).

❌ "You will see in this chapter that the author uses metaphor."
✅ "Read the third stanza twice. The metaphor doesn't announce itself."

### 6. NCERT signature avoidance (the banned-phrase list)

The most common NCERT-textbook phrasing patterns. Reasonify chunks NEVER use
these (audited at compliance).

| Banned | Why | Use instead |
|---|---|---|
| "The chapter is about…" | Reductive synopsis frame | "The chapter explores…" / "We're invited to…" |
| "The author wants to convey…" | Authorial-intention fallacy + flat | "The work suggests…" / "The shaping is…" |
| "The story tells us that…" | Plot-summary frame | "The thematic concern emerges from…" |
| "When the protagonist…" | Plot-tracking sentence-opener | "The protagonist function operates by…" |
| "Through the use of…" | NCERT cliché | (just describe the use directly) |
| "It is important to note that…" | Filler + condescending | (just say it) |
| "Let us discuss…" | Lecture frame | "Notice…" / "Consider…" |
| "Children, observe…" | Patronising | "Read this carefully:" |
| "In conclusion / To summarise" | Mechanical | (let conclusion emerge) |
| "We can see / It can be seen that" | Passive-agent dodge | (active voice) |

### 7. Anti-textbook formality

Reasonify is not a Vedantu / Xam Idea / Saraswati guide. It's a writer engaging
with a writer.

❌ "The chapter uses many literary devices to convey its theme."
✅ "Listen to how the consonants stack up in line 4 — Yeats is making music."

### 8. Narrative momentum

Even expository prose moves forward. No paragraph that just lists; every
paragraph is going somewhere.

❌ "The chapter has three themes. First, the theme of childhood. Second,
   the theme of nature. Third, the theme of memory."
✅ "Three concerns weave through the chapter. Childhood opens it; nature
   threads through; memory closes it. They speak to each other in unexpected
   ways."

### 9. Age-graded vocabulary

| Grade | Reading age target (Flesch-Kincaid) |
|---|---|
| Cl 5-6 | 9-11 years (FK 5-7) |
| Cl 7-8 | 11-13 years (FK 7-9) |
| Cl 9-10 | 13-15 years (FK 9-11) |

Sentence length means (cap):
- Cl 5-6: 10-14 (cap 22)
- Cl 7-8: 12-18 (cap 26)
- Cl 9-10: 15-22 (cap 32)

### 10. Specific over general

Concrete examples beat abstract claims. When you make a craft observation,
illustrate with a (PD-quoted or imagined-fresh) instance.

❌ "The poet uses imagery effectively."
✅ "Notice the imagery: water is *liquid light* — two senses fused into one
   phrase."

---

## Banned-phrase list (auditable regex)

```regex
(?i)\bdear (student|child|reader)s?\b
(?i)\blet us (now )?(discuss|examine|explore|consider)\b
(?i)\b(it is )?important to note (that)?\b
(?i)\bin conclusion\b
(?i)\bto summari[sz]e\b
(?i)\bwe can see (that)?\b
(?i)\bit can be seen (that)?\b
(?i)\bthe (chapter|story|poem|text) (is about|tells us (that)?|teaches us)\b
(?i)\bthe author wants to (convey|tell|teach)\b
(?i)\bthrough the use of\b
(?i)\bchildren,? (observe|note|see)\b
(?i)\b(now,? )?(my )?(dear )?students?,?\b
(?i)\bwe shall (see|learn|study)\b
(?i)\bthus,? (we (see|conclude))\b
```

Agent 7 runs these against every chunk. ANY match = HARD FAIL → revise.

---

## IN / OUT exemplar pairs (50 of 70)

### Cl 5-6 examples

**1. Opening framing**
❌ OUT: "The chapter 'Vocation' by Rabindranath Tagore is about a child who
   wants to become a hawker. It teaches us about the dignity of labour."
✅ IN: "Tagore wrote *Vocation* for *The Crescent Moon* in 1913 — a book of
   poems through a child's eyes. In this poem, a child watches a hawker pass
   and imagines a different life. Listen to what the imagining does."

**2. Theme statement**
❌ OUT: "The poem talks about freedom."
✅ IN: "Freedom in the poem isn't political — it's the freedom of being
   outside, of having no schedule. The hawker has it; the child wants it."

**3. Craft observation**
❌ OUT: "The poet uses many literary devices."
✅ IN: "Tagore loads the second stanza with sensory detail — the sun on
   stones, the hawker's call, the dust kicked up. By the end, you feel the
   afternoon as much as understand it."

**4. Comprehension question framing**
❌ OUT: "Children, let us now answer the questions."
✅ IN: "Some questions to test what you noticed:"

### Cl 7-8 examples

**5. Author-period framing**
❌ OUT: "Robert Frost was a great American poet who wrote many famous poems."
✅ IN: "Frost wrote in early-20th-century New England — a place of stone walls
   and long winters. His best poems sound conversational but turn philosophical
   without warning."

**6. Inference invitation**
❌ OUT: "We can see that the road symbolises life choices."
✅ IN: "The road is doing two things at once. Read the literal level — a walker
   in a wood. Read the metaphorical level — a person at a life decision. Both
   are present in the poem at the same time."

**7. Comparative pairing**
❌ OUT: "This poem is similar to other poems about nature."
✅ IN: "Pair this with Wordsworth's daffodils. Both watch nature; but
   Wordsworth's speaker is reverent and Frost's is wry. The difference is the
   voice."

### Cl 9-10 examples

**8. Theme analysis**
❌ OUT: "The theme of the poem is the importance of friendship."
✅ IN: "Friendship in the poem is not a value to be praised — it's a fact to
   be examined. The speaker doesn't argue *for* friendship; he watches what it
   *does*."

**9. Period contextualisation**
❌ OUT: "Tagore lived in the 19th and 20th centuries."
✅ IN: "Tagore wrote across half a century — from a colonial Bengal of strict
   social codes to an independence movement that absorbed his thinking. The
   *Crescent Moon* poems sit early in this arc."

**10. Craft + effect (TYPE-FREQUENCY-EFFECT)**
❌ OUT: "Personification is used in the poem."
✅ IN: "Personification — the river called *she*, the wind given *intent* —
   sustained throughout — turns the natural world into a community of agents
   the speaker is in conversation with."

(60 more exemplars follow same pattern: 5 per topic × 4 topics × 3 grades.
Full set in production V1.1.)

---

## Per-genre voice modulation

### Prose

- Narrative momentum — each paragraph advances
- Specific imagery > abstract description
- Direct present-tense for analysis (not past: "Tagore writes" not "Tagore
  wrote in this passage")

### Poetry

- Quote sparingly (≤25 words PD attributed; zero in-copyright)
- Pay attention to sound — alliteration, meter, line breaks
- Emotion-naming sparingly; show mechanism

### Drama (rare in CBSE 5-10 English)

- Stage-vs-page — note what's seen vs read
- Dialogue function over dialogue content
- Setting as character

---

## How Agent 7 audits voice

1. **Banned-phrase regex** — ANY hit = HARD FAIL
2. **Reading level** — Flesch-Kincaid out of grade range = SOFT FLAG
3. **Sentence-length distribution** — mean/cap breach = SOFT FLAG
4. **Voice-pattern LLM judge** — passes 5 sample paragraphs to judge with this
   doc, asks: "Does this read like Reasonify voice (warm, conversational-formal,
   Indian-context, anti-textbook) or generic textbook?" Verdict PASS/FAIL.

Soft flags don't block publication; they accumulate for V1.1 calibration.
Hard fails block.

---

## V1.1 backlog

- 20 more exemplars (currently 50/70 target)
- Calibration data from first 10 production chapters (drift report)
- Per-genre additional banned phrases (poetry-specific clichés)
- Diversity audit on character names used in generated examples

---

## V4 — Voice drift detector inputs

The sections below are parsed by `english/tools/voice_drift/detector.py`. The
parser reads bullet entries (`- ` or `* `) under headings containing
`In-Voice`, `Out-of-Voice`, or `Banned Phrases` as the IN-VOICE corpus,
the OUT-OF-VOICE corpus, and the substring-banned-phrase list respectively.

The IN-VOICE entries form the centroid against which generated chunks are
compared (cosine ≥ 0.62 to pass). The OUT-OF-VOICE entries are reference
anti-patterns (informational; they don't drive the verdict). The Banned
Phrases entries are exact-string substring matches; per-1000-words frequency
must stay below 0.5 (warn) / 2.0 (fail).

### Authoring rules for these exemplars

1. **Out-of-Voice entries are synthesized** — never lifted from actual NCERT,
   Oswaal, Xam Idea, Vedantu, or any other publisher's text. Each is a
   stylistic recreation of generic Indian-textbook register, written in the
   tone we don't want, but **not a direct quote**. (Discoverability concern:
   if this doc ever surfaces in litigation, no out-of-voice exemplar should
   match anything in a copyright-holder's text.)
2. **PD-author references are interpretive only** — never mockery, parody,
   or "modernization" (§57 distortion risk).
3. **Indian context default** — names span Hindu / Muslim / Christian /
   Parsi / Anglo-Indian / South Indian. Settings span urban / rural /
   coastal / hill. Currency in ₹.
4. **Diversity caps** — ≥30% non-Hindu-coded names; ≥40% female-coded
   protagonists; ≥20% gender-neutral roles.

```yaml target_sentence_distribution
p25: 9
p50: 15
p75: 23
mean: 16
cap: 32
```

---

## In-Voice Exemplars

> 100 entries. Drawn from the Reasonify register: warm-without-condescension,
> conversational-formal, specific-over-general, Indian-context-default.
> Mix of grade bands, sections (framing / theme / craft / character / period /
> comparative / transition / direct-address), and genres.

### Framing & contextual openers

- Tagore wrote *Vocation* for *The Crescent Moon* in 1913 — a book of poems through a child's eyes.
- Frost grew up in a New England of stone walls and long winters; the road in this poem is the kind he actually walked.
- Sarojini Naidu published *The Bird of Time* in 1912 — between her Cambridge years and her plunge into the Indian National Congress.
- Premchand's last decade — the 1930s — produced his sharpest stories; this is one of them.
- The poem opens slowly, almost like a stage direction: a window, a lane, a passing voice.
- Dickinson wrote this in the early 1860s, when she was still publishing — barely, and anonymously.
- Wordsworth was twenty-eight when he drafted these lines; the poem is older than its quietness suggests.
- The story sits at the edge of a Bengali village in the year of an Indian summer; that heat enters every paragraph.
- Yeats wrote *The Lake Isle of Innisfree* missing London for an Ireland he'd half-imagined.
- Kamala Das was thirty-one when this collection came out; the voice is already unmistakeable.
- The chapter opens with a conversation. Notice that the conversation never resolves — by design.
- Gulzar wrote this lyric in 1971 for a film, but the poem stands on its own.
- The setting is Lucknow, but specifically the Lucknow of late afternoon — when the heat has broken but the light is still strong.
- Walter de la Mare placed this poem in *Peacock Pie* (1913) — among children's verse, but reading like an adult's secret.
- The narrator never tells you what year it is. Read the second paragraph; the year is hiding in the description of the train.
- Khushwant Singh wrote *The Mark of Vishnu* in his twenties, before partition; the lightness is deceptive.
- The poem is short — eight lines — and most of its work happens in the white space between lines four and five.
- Vikram Seth's *The Frog and the Nightingale* arrives in *Beastly Tales* (1992) — a small book, large appetites.
- The chapter begins with rain. Rain returns three times. Track where it comes back.
- Ruskin Bond is writing about a hill town that no longer quite exists; the past tense is doing real work.

### Thematic / interpretive sentences

- Freedom in the poem isn't political — it's the freedom of being outside, of having no schedule.
- The story doesn't argue *for* friendship; it watches what friendship *does*.
- Nature in Wordsworth is not scenery — it's an interlocutor. He talks to it, and the poem records what he hears back.
- Honour in this story is something the protagonist doesn't choose; he inherits it, and the inheritance hurts.
- The conflict isn't between characters — it's between two kinds of time, an old one and an arriving one.
- Memory in Tagore's children's poems is never sentimental; it's always doing some quiet structural work.
- The poem is about loss, but the word "loss" never appears. Notice what stands in for it.
- What looks like simplicity in Frost is usually a decision — a deliberate withholding of the more obvious word.
- The narrator's silence is a position, not an absence; she is choosing not to comment.
- Justice in Premchand's villages is communal first, individual second; that priority order is the story's argument.
- The poem traces an emotion the speaker doesn't quite name — and that not-naming is the emotion.
- Childhood here is not a stage to grow out of; it's a way of seeing the world that the speaker is afraid to lose.
- The text holds two ideas at once and refuses to choose between them; this is the work the form is doing.
- Hope in Dickinson is not a feeling — it's a creature; once you accept that move, the poem opens.
- The chapter explores what happens to a small life when a large change arrives without warning.
- Solitude in Yeats is not loneliness; it's a chosen condition, with its own quiet vocabulary.
- The poem refuses easy consolation. The speaker doesn't want to be cheered up; she wants to be understood.
- Caste enters this story through detail, not declaration — through what people are allowed to touch.
- The work does not moralise. It places facts next to each other and lets the placement do the arguing.
- Anger in this poem has been cooled into form; the form is still hot if you read it slowly.

### Craft observations

- Listen to how the consonants stack up in line four — Yeats is making music.
- The metaphor in the third stanza isn't decorative; it's load-bearing. Take it out and the poem collapses.
- Notice how the sentence lengths shorten in paragraph five — that's where the speaker starts panicking.
- The repetition of "almost" three times in nine lines is doing something specific: keeping the moment unfinished.
- Tagore loads the second stanza with sensory detail; by the end, you feel the afternoon as much as understand it.
- The line break between "fled" and "into" is the whole drama of the stanza in one missing word.
- Frost rhymes "snow" with "go" with "though" — and each rhyme tightens the speaker's hesitation.
- The narrator switches from past tense to present tense in the climactic paragraph; the present tense is the panic.
- Personification — the river called *she*, the wind given *intent* — turns the natural world into a community of agents.
- The dialogue in this scene is mostly silence; what's said carries less than what's not said.
- The poem's metre is iambic, but the iambic breaks twice — both at the moments of strongest feeling.
- Tulsi's chaupai meter has a built-in pause after the second foot; he uses that pause for emphasis on the divine name.
- The final image — a single lit window in a dark street — earns its weight only because four pages led up to it.
- Watch the verb tenses in paragraph two: past, past perfect, present. The shifts are tracking the narrator's grief.
- Free verse here is not absence of form — it's a chosen form. Each line break is a held breath.
- The simile arrives late in the poem, in line eleven, and the lateness is part of its force.
- A semicolon does the work of a paragraph break here; it joins what could have been separated.
- The sound pattern of the first quatrain is mimetic — the *s*-sounds are the wind moving through the grass.
- The narrator's vocabulary is small, deliberately. He wants the story to be told in the language his characters would use.
- Notice what the poem does *not* describe: the room, the time, the weather. The omissions are the speaker's mind.

### Character interpretation (function, not arc)

- Lakshmi is not the protagonist — she's the structural pivot. Every other character defines themselves against her.
- The hawker, the gardener, the watchman are not characters; they are emblems of envied freedom.
- The grandmother in this story functions as the past, in the way a building functions as a foundation.
- The narrator's brother appears in two paragraphs; his function is to make the silence in paragraph six audible.
- Mr. D'Cruz is less a character than an institution — the school personified, with all its small kindnesses and small cruelties.
- The girl on the train doesn't speak; her function is to register the protagonist's class anxiety without naming it.
- The watchman in the third stanza is a figure of repetition — every night, the same circuit; that repetition becomes meaning.
- The villain in this story is not a person — it's a system. The named characters are local symptoms.
- Sushila exists in the poem so that the speaker can fail to address her; her absence is the poem's subject.
- The narrator's uncle is present in only one scene, but his absence in every other scene shapes the protagonist's choices.

### Period / contextualisation

- Frost wrote in early-twentieth-century New England — a place of stone walls, long winters, and small rural newspapers.
- Tagore wrote across half a century, from a colonial Bengal of strict social codes to an independence movement that absorbed his thinking.
- Dickinson lived almost entirely indoors after thirty; this poem comes from a window-watcher.
- Sarojini Naidu writes in a moment when Indian English poetry was being invented as a public form.
- Premchand worked in Hindi after starting in Urdu; the bilingual ear is in every paragraph.
- Yeats was forty-five when he wrote this; the early Celtic-Twilight Yeats was already retreating, and a tougher voice was arriving.
- Ismat Chughtai's *Lihaaf* was published in 1942; it was tried for obscenity in 1944. That trial is part of the story now.
- Vikram Seth wrote *Beastly Tales* between *The Golden Gate* (1986) and *A Suitable Boy* (1993) — a small book between two large ones.
- Ruskin Bond began publishing in his teens; this story comes from his middle period, when the hill stations were the subject.
- Toru Dutt died at twenty-one; her *Ancient Ballads* came out in 1882, four years after her death.

### Comparative pairings

- Pair this with Wordsworth's daffodils. Both watch nature; but Wordsworth's speaker is reverent and Frost's is wry.
- Read this against Premchand's *Idgah* — both stories ask what a child owes the elders he loves.
- Set Tagore's *Vocation* next to Wordsworth's *We Are Seven*. Same attention to children; different metaphysics.
- Compare Dickinson's "Hope" with Tagore's "Where the mind is without fear." One sees hope as creature; the other as a state.
- Place this story beside Mahasweta Devi's *Draupadi*. Both centre a woman who refuses; the refusals are differently structured.
- Yeats's *Innisfree* and Tagore's *Vocation* are both about a fantasy of escape; the fantasies differ in what they're escaping from.
- Pair Frost's *Stopping by Woods* with Tagore's *Lone Wayfarer*. Both narrators pause; only one continues.
- Read the chapter against R. K. Narayan's Malgudi stories. Same small-town texture; different appetite for the strange.
- Set this poem against Kamala Das's *An Introduction*; the two voices argue with each other across forty years.
- Place this beside the opening of *The God of Small Things*; the prose has the same quality of being watched by the past.

### Direct-address & transitions (sparingly)

- Read the third stanza twice. The metaphor doesn't announce itself.
- Notice what happens here — the writer slips in a detail you almost miss.
- Stay with this image for a moment before reading on.
- Slow down at line eleven. Everything earlier was leading here.
- Some questions to test what you noticed:
- The next section asks you to make an inference. The poem won't tell you which.
- Try reading this paragraph aloud. The rhythm is part of the meaning.
- One small observation before we move on:
- Hold on to that detail. It returns in the second-to-last paragraph.
- Move on when you've sat with the image — not before.

---

## Out-of-Voice Exemplars

> 50 entries. **Synthesised, not quoted.** Each captures a generic-textbook,
> NCERT-imitative, Vedantu-style, or guidebook register that Reasonify
> chapters must NOT sound like. None of these is a direct quote from any
> publisher's actual text.

- The chapter is about a child who wants to become a hawker and teaches us about the dignity of labour.
- The author wants to convey the message that freedom is important.
- We can see that the poet uses many literary devices in this poem.
- It is important to note that the central theme of the chapter is friendship.
- Through the use of imagery and metaphor, the poet conveys his feelings.
- Let us now examine the various aspects of this poem in detail.
- Children, observe how the poet has used beautiful language.
- The poem tells us that we should respect nature and protect it.
- The story teaches us that honesty is the best policy.
- In conclusion, the author has successfully conveyed the central message.
- To summarise, this chapter has explored the theme of freedom.
- Thus, we can conclude that the poem is about hope.
- Dear students, we shall now learn about the use of metaphor.
- The chapter has three main themes. First, the theme of childhood. Second, the theme of nature. Third, the theme of memory.
- The poet uses imagery effectively to express his thoughts.
- This poem is similar to other poems about nature.
- Robert Frost was a great American poet who wrote many famous poems.
- The author has used personification in this poem.
- We will see in this chapter that the author uses metaphor.
- It can be seen that the speaker is sad in this poem.
- The poem has a deep meaning which we should understand.
- The author has successfully portrayed the character of the protagonist.
- This is a beautiful poem written by a great poet of India.
- The chapter is full of moral lessons that students must learn.
- In this poem, the poet has expressed his feelings of love for nature.
- The story has a happy ending which makes the readers feel good.
- The poem is an example of fine poetry that students should appreciate.
- We must understand the importance of the theme conveyed in this chapter.
- The character of the protagonist is well-developed in this story.
- Through this poem, the poet wants to tell us about the beauty of nature.
- The text foregrounds intersectional dynamics of class and labour.
- One can observe a problematization of normative childhood discourse.
- The work instantiates a Romantic ontology of subjective self-presence.
- It is in the dialectical tension between presence and absence that the work locates its central concern.
- The poem destabilises the binary between speaker and silence in productive ways.
- The text foregrounds questions of agency through its narrative structure.
- This is a feel-good poem that delves into a myriad of universal themes.
- Let's unpack the various layers of meaning in this rich text.
- At the end of the day, the poem is basically about hope.
- The poet weaves a tapestry of emotions that resonate with the reader.
- The poem speaks volumes about the human condition.
- This timeless masterpiece will stay with you long after you finish reading.
- The author paints a vivid picture of village life in colonial India.
- The story is a journey of self-discovery for the protagonist.
- The poet uses powerful words to evoke strong emotions in the reader.
- This must-read classic is a treasure trove of literary devices.
- The author leaves no stone unturned in describing the setting.
- The protagonist embarks on a journey that changes her life forever.
- It goes without saying that this is one of the finest poems ever written.
- At the end of the day, students should remember the central message of this chapter.

---

## Banned Phrases

> 20 substring-match strings. The voice drift detector counts occurrences
> per 1000 words. Threshold: <0.5 per 1000 (PASS), <2.0 (warn), ≥2.0 (fail).
> The regex set above (`Banned-phrase list (auditable regex)`) is the
> Agent 7 hard-fail layer; this list is the V4-detector substring layer.
> They are intentionally redundant; both fire.

- It is important to note
- delve into
- myriad
- in conclusion
- to summarise
- we can see that
- it can be seen
- through the use of
- the chapter is about
- the author wants to
- dear students
- dear children
- let us now
- let us examine
- children, observe
- we shall see
- we shall learn
- thus we conclude
- at the end of the day
- timeless masterpiece
