# Learnings

Things the first chapters taught us. Read this before you write the next one.

These are not opinions. Each item is something that went wrong, or something that worked surprisingly well, in a real run. The first column of every section is **the rule**. The rest is **why**.

---

## On the chinese wall

**The wall is the product.** Originality is not a vibe — it is a chain of evidence. We hash Stage 5's input bundle, log the hashes, and log the n-gram audit. The first time someone asks how we know our chapter wasn't copied, the answer is "here is the SHA-256 of every byte the author saw, and here is the n-gram report against the source." Don't shortcut this. The provenance dossier is what makes the chapter defensible.

**Most "violations" are carve-outs.** When we first ran the wall check on the math concept graph, it lit up with dozens of 5-gram hits. Almost all of them were standard English ("in the same way as", "for each of these", "you can see that") or unprotectable mathematical fact ("the angles of a triangle"). The carve-out classifier is what made the wall usable. Without it, the wall cried wolf and we stopped trusting it.

**Source-facing agents must emit JSON only.** Early on, Stage 2 sometimes returned a sentence of NCERT-flavoured prose tucked inside a "description" field. That sentence then leaked into Stage 5. The rule is: stages 1–4 emit structured fields (concept name, definition-as-list-of-properties, learning objective). They do not paraphrase. Paraphrase is authoring; authoring is Stage 5's job and Stage 5 has not seen the source.

---

## On voice

**Word count grows without limit unless you cap it per category.** The first math chapter targeted 1.2× source word count and ended up at 1.6×. The cause: the author kept adding misconception callouts and worked examples. The fix: a per-tag cap (`core`, `intuition`, `example`, `practice`, `summary`) declared in `pipeline_config.json`, validated by Stage 7. The total cap alone wasn't enough — categories drift independently.

**The author writes shorter sentences than children can read.** When we measured Flesch–Kincaid grade level on the first drafts, they were one full grade *below* target. The author was over-correcting for "simple". Children at this age can hold a 14-word sentence. They cannot tolerate a paragraph of nine-word sentences in a row — it sounds like a list of bullet points pretending to be prose. The voice document now has an *anti-staccato* rule: at most 40% of sentences may be ≤8 words.

**A connector per paragraph or it stops sounding like thought.** Paragraphs without "but / so / because / when / if / although" feel like dictation. We added a soft check (Stage 7 warn) for paragraphs of three or more sentences with no connector.

**"You" works. "We" works. "One" doesn't.** "One can see that…" was the most reliable AI-tell in the early drafts. Children don't say "one". Replace with "you" or with a named character (Suresh, Meera) the chapter has already introduced.

---

## On being human (not AI)

**No throat-clearing.** "It is important to note that…" / "In essence…" / "Let us delve into…" — these phrases say nothing and signal a chatbot. Cut every one. If the next sentence is important, the importance shows in the sentence; we don't have to announce it.

**No three-item lists when two will do.** AI prose loves the rhythm of three. "Curious, careful, and creative." Children can hold two ideas in a sentence; the third is filler. Two crisp items beats three smooth ones.

**Specific beats abstract, every single time.** "A shopkeeper sells fruit" is forgettable. "Suresh's kirana shop in Block 4 sells guavas at ₹40 per dozen" is a scene. Specific examples are also harder to plagiarise — they prove you wrote them.

**Show, don't preview.** "In this chapter you will learn about…" is the opening sentence of every textbook ever. We do not write that sentence. We open with a moment — a child noticing something, a question, a small puzzle. The first paragraph earns the next paragraph. There is no "in this chapter you will learn".

---

## On the hooking opening

**Open with a question children might already have.** Not a textbook question ("What is matter?"), a curious question ("Why does the cooker hiss louder when Amma is making rajma than when she's making rice?"). The chapter then earns its way to the formal concept.

**The opening must be answerable by the chapter, but not in the first paragraph.** If the answer is given in the first paragraph, there is no reason to keep reading. The hook is a debt the chapter pays back over the next three pages.

**One image in the first 200 words, role = critical.** Children scan before they read. The first image decides whether they read at all. It carries the hook; the prose doesn't have to.

---

## On values, woven not preached

**Values live in the example, not in a sidebar.** A box that says *Value of the Day: Honesty* is read by no one. A worked example where Meera notices the shopkeeper has given her ₹2 too much and walks back to return it teaches honesty without naming it. The reader notices. The reader does not feel lectured.

**Diversity is a default, not a feature.** Names rotate across regions and faiths (Anaya, Ibrahim, Tenzin, Lakshmi, Joseph, Pooja). Occupations rotate too — kirana owner, weaver, fisherwoman, pilot, software engineer, farmer, ASHA worker. We do not write a "diversity chapter"; every chapter is one.

**Care for the planet is in the framing.** A water-volume problem is set in a tank that has to last a week, not a swimming pool that can spill. A multiplication problem counts seedlings being planted, not bullets. This is a small choice repeated a thousand times.

---

## On images

**Tag every image with a pedagogical role.** `critical`, `important`, `decorative`, `optional`. The renderer reads the role and sizes the image accordingly: 80%, 50%, 30%, 15% of page width. Without the role, the renderer made every image either too big (eating a page) or too small (invisible). Authors do not pick pixel widths. They pick a role.

**The asset reconciler earns its keep on chapter three.** First two chapters, we trusted the bindings. Chapter three, two of the delivered images had the wrong caption attached because the binding referenced an image that was never produced. Stage 4.5 (vision-based check) caught it. It now runs on every chapter.

**Same image used twice in non-adjacent sections is almost always a mistake.** Stage 7 flags it. Override only if the duplication is intentional (a callback).

---

## On rendering

**Do not let the LLM produce HTML.** It will. It will be inconsistent. It will make a `<div class="callout">` here and a `<aside class="note">` there. Stage 8 is pure Python. The author emits structured JSON; the designer turns it into HTML. The renderer is the contract between the two.

**A4 print is the master format.** The chapter must look right on a printed A4 page first. Web is a side-effect. Children read printed worksheets in classrooms; that's the artefact.

**Page breaks are pedagogical.** A worked example split across pages is a worked example children won't follow. The renderer has a "keep-together" hint per block. The author tags blocks; the renderer respects the tag.

---

## On running the pipeline

**Resume is your friend.** A run takes 40–90 minutes. Stages 5 and 6 are the long ones. Always check `provenance/run_metadata.json` before re-running from scratch — most failures only need stages 7–8 to re-run.

**Smoke runs go to a smoke folder.** `runs/ollama_smoke_*` and `runs/*_v3_test/` clutter the runs directory and confuse the next person. Smoke output goes to `runs/_smoke/` and is gitignored.

**Read the audit summary before you read the chapter.** A chapter that reads beautifully but fails the n-gram check is not a chapter. The audit summary takes one minute to read; reading a chapter takes twenty.

---

## What did not work

- **Auto-grading the chapter against the source for "coverage".** This pulled the chapter back toward the source structure. We dropped it. Coverage is now measured against the *concept graph*, which lives on our side of the wall.
- **Letting the author choose image roles.** Authors picked "critical" for everything. The renderer's page balance broke. Roles are now declared in Stage 4 (binding) and the author cannot change them.
- **Long, multi-paragraph docstrings in spec files.** Nobody read them. Spec files are now bullet rules with one example per rule.
