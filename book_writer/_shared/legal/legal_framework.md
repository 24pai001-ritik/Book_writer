# Legal Framework — English & Hindi Pipeline

> **Status:** Settled. Do NOT re-litigate this in design discussions or Slack.
> **Last legal review:** Saikrishna Associates briefing 2025-09-12 (per project notes)
> **Next review:** Annual; or upon ANI v. OpenAI judgment publication

This document is the consolidated legal reasoning that the pipeline operationalises.
Every architectural choice — Chinese wall, three-tier English / two-corpus Hindi,
n-gram thresholds, bhaavarth gating, §57 guard, OpenTimestamps anchoring — traces
to one of the rules below. When in doubt about pipeline behavior, this file is
the authority over any individual specfile.

---

## 1. The two simultaneous infringements we are avoiding

The OBVIOUS shortcut — "modify NCERT chapters and store paraphrases in our database" —
infringes Indian Copyright Act 1957 in TWO independent ways:

| Statutory anchor | What it forbids | Why our old architecture violated it |
|---|---|---|
| **§14(a)(i)** | "Storing in any medium by electronic means" | Paraphrased NCERT text in PostgreSQL = electronic storage of a derivative |
| **§14(a)(vi) + §2(a)(v)** | Adaptation: "rearrangement or alteration" | The paraphrase ITSELF is an adaptation, separate restricted right |

Both happen simultaneously. The student never seeing the verbatim NCERT text is
LEGALLY IRRELEVANT — the database has already infringed the storage right by
holding the paraphrase, and the paraphrase act has already infringed the
adaptation right.

**Our defense is therefore not "we paraphrased well enough" but "we never accessed
the source during writing." This is independent creation under R.G. Anand.**

---

## 2. The eight verified Indian precedents (the foundation)

These are the only Indian copyright cases the pipeline architecture is grounded in.
Every other case discussed in legal literature is treated as illustrative, not load-bearing.

| Case | Citation | Holding | Our pipeline use |
|---|---|---|---|
| **R.G. Anand v. Deluxe Films** | AIR 1978 SC 1613 (SC 1978) | Independent creation is a complete defense to copying. Substantial-similarity test = "ordinary observer / unmistakable impression." | Justifies the Chinese wall — Agent 5 never sees NCERT, so no access link. |
| **Eastern Book Company v. D.B. Modak** | (2008) 1 SCC 1 (SC 2008) | Originality requires "skill, judgment, modicum of creativity" — not sweat-of-the-brow, not Feist threshold. | Sets the bar Reasonify's own content must meet. Also confirms paraphrases of NCERT are still adaptations. |
| **Chancellor Masters v. Narendra Publishing** | 2008 (38) PTC 385 (Del HC 2008) | Math questions express laws of nature, fail the merger test. Step-by-step solutions = "review" under §52(1)(a)(ii). | Math pipeline's strongest shield. Less relevant for English/Hindi but cited for the merger doctrine framework. |
| **Blackwood & Sons v. A.N. Parasuraman** | AIR 1959 Mad 410 (Mad HC 1959) | Commercial guidebooks paraphrasing prescribed literary works = infringement. Fair-dealing requires (a) no intent to compete, (b) no oblique commercial motive. | **The central pattern we must avoid.** This is why English/Hindi is highest risk and why Prose Chapter Chunk has zero source text for in-copyright works. |
| **Cambridge v. B.D. Bhandari** | ILR (2011) V Delhi 837 | Verbatim grammar exercises = injunction. Transformative repurposing for a genuinely different pedagogical purpose may be defensible. | Why grammar chapters use original sentences, not lifted exercises. |
| **Oxford v. Rameshwari** | (Del HC 2016 / DB 2017) | §52(1)(i) educational exception covers institutional course-pack preparation. Does NOT extend to commercial EdTech SaaS. | We do NOT lean on the educational exception. Pipeline operates as if §52(1)(i) is unavailable. |
| **Amar Nath Sehgal v. UOI** | (Del HC 2005) | §57 moral rights survive assignment, apply to mutilations and distortions. | Why the §57 guard against "humorous Kabir" exists, even though Kabir is PD. |
| **Mannu Bhandari v. Kala Vikas Pictures** | (Del HC 1986) | §57 distortion doctrine. Defendant's internal documents used in evidence. | Why "modified chunk" / "modified NCERT" is **forbidden terminology** in any internal artifact, Slack, Jira, Git commit, or planning doc. |
| **Civic Chandran v. C. Ammini Amma** | 1996 PTC 670 (Ker HC 1996) | Four-factor fair-dealing test: (a) quantum/value, (b) purpose, (c) market competition, (d) transformative nature. | Framework for any §52 fair-dealing argument we might raise as backup. |

---

## 3. Three open legal questions (no binding precedent)

The pipeline architecture is **defensible across plausible outcomes** of all three:

1. **Are vector embeddings "reproductions" under §14(a)(i)?**
   - Statutory text is broad ("any medium by electronic means"); embeddings could qualify.
   - Counter-argument: embeddings are lossy numerical representations, not the work itself.
   - *ANI v. OpenAI* (Del HC, judgment reserved 2026) may decide.
   - **Defense:** We store **only hashes** in the n-gram corpus, never source text. If embeddings ARE reproductions, our compliance corpus is still safe.

2. **Is RAG retrieval covered by §52(1)(b) "transient or incidental storage"?**
   - Drafted for ISP caching / browser buffers; RAG is purposeful, not incidental.
   - No precedent.
   - **Defense:** The pipeline does NOT use NCERT in retrieval at all. Agent 5 receives only structured metadata (concept_graph / literary_spec) from the Chinese-walled Agent 2. Even if RAG over NCERT were illegal, our pipeline doesn't do it.

3. **Does §52(1)(i) "course of instruction" extend to commercial EdTech SaaS?**
   - Counsel consensus: no. Rameshwari DB confined the exception institutionally.
   - **Defense:** We do NOT lean on the educational exception. Pipeline operates as if §52(1)(i) is unavailable.

---

## 4. The originality standard we must meet

**Eastern Book Company v. D.B. Modak (SC 2008)** sets the bar:

> Originality requires **"skill, judgment, and a flavour of minimum creativity"** —
> not mere "sweat of the brow," not the high U.S. Feist threshold.

This cuts BOTH ways:

- **Ally:** strips NCERT's copyright down to its expressive core. Syllabus, learning
  outcomes, problem types are NOT protected.
- **Warning:** Reasonify's own copyright is only as strong as its skill-and-judgment
  showing. Pure aggregation of facts is not defensible against imitators. Invest in
  original selection, sequencing, problems, illustrations, voice.

The Voice Document, Cultural Context Library, and the 388-rule pedagogy playbook
are how Reasonify clears this bar with room to spare.

---

## 5. What "independent creation" actually requires

Per *R.G. Anand v. Deluxe Films*, independent creation is a **complete defense** to
copying. To prove it, we need:

1. **Documentation that the writer never accessed the source during writing.**
   - In our case: hash of Agent 5's full context window, proving no NCERT prose present.
   - Provenance dossier with timestamps and signatures.

2. **Evidence that any similarity arises from common subject matter, not access.**
   - Our case: NCERT and Reasonify both teach the CBSE syllabus. CBSE syllabus is
     not protected (Narendra Publishing). Common subject matter explains structural
     similarity.

3. **Skill-and-judgment showing in expression.**
   - Our case: Voice Document, Cultural Context Library, original example bank,
     misconception-coded distractors, Bloom-tagged questions, Indian-context examples.

The pipeline is the **operational embodiment** of (1) and (3). The chapter_status.json
and CBSE-syllabus-anchor metadata document (2).

---

## 6. The §57 perpetual moral rights problem

Section 57 (as amended 2012) gives authors:

- **Paternity right** (right to be identified)
- **Integrity right** (right against distortion, mutilation, modification, derogatory action)

These rights:

- **Survive assignment** (Amar Nath Sehgal v. UOI)
- **Are perpetual** under the 2012 amendment
- **Apply to PD authors** (Kabir, Tulsi, Premchand) — even though their economic
  copyright has lapsed, their moral rights have NOT

This is why the Hindi pipeline has a `moral_rights_guard/` with a forbidden-distortion
list. "Humorous Kabir" / "modernised Tulsi" / "secularised Mira" are explicitly
forbidden, not because of economic copyright (they're PD) but because of §57.

---

## 7. The "modified chunk" terminology ban

Per *Mannu Bhandari v. Kala Vikas Pictures* — defendants' own internal documents were
used as evidence of derivative-work intent.

**HARD RULE:** Never use any of these terms in ANY artifact (Slack, Jira, Git, code
comments, planning docs, design reviews, Loom recordings, vendor briefings):

- "modified chunk"
- "modified NCERT"
- "NCERT-derived chunk"
- "paraphrased NCERT"
- "rewritten NCERT"

**APPROVED replacements:**

- "Reasonify chunk"
- "syllabus-aligned chunk"
- "Prose Chapter Chunk" (specifically for the in-copyright English/Hindi format)
- "concept-graph-derived chunk"

This applies to internal language as much as external. Litigation discovery is
broad in India.

---

## 8. Per-subject application summary

| Subject | Risk tier | Mode |
|---|---|---|
| English Literature (in-copyright authors) | **CRITICAL** — Blackwood directly applies | Prose Chapter Chunk; zero source text in storage |
| English Literature (PD authors: Tagore-2002, Frost-2024, Bharati-1982, Wordsworth, Yeats-2000) | LOW | Full text + commentary, source from PD edition only |
| English Grammar/Writing | LOW | Original sentences/exercises (Cambridge v. Bhandari) |
| Hindi Sahitya (PD: Premchand-1997, Nirala-2022, Gupt-2025, Kabir, Tulsi) | LOW | Full text + bhaavarth permitted with attribution; §57 guard mandatory |
| Hindi Sahitya (in-copyright: Bachchan, Mahadevi, Dinkar, Pant, Agyeya, Nagarjun) | **CRITICAL** | Prose Chapter Chunk; zero text in storage; **bhaavarth FORBIDDEN** |
| Hindi Vyakaran | LOW | Original exposition; Sandhi/Samaas rules unprotectable |
| Translation between languages | MEDIUM | NEVER translate Reasonify English → Hindi or vice versa; generate independently from same Layer-1 spec |
| NCERT-commissioned chapters | HIGH (NCERT §17(dd) ownership) | Treat as in-copyright; Prose Chapter Chunk |

---

## 9. The "next chunk test" (the operational test)

Before publishing ANY chunk, the editor asks:

> **"If NCERT disappeared tomorrow, does this chunk stand alone?"**

If NO → unsafe. The chunk is a parasite on NCERT's expression.
If YES → defensible. The chunk has its own skill-and-judgment originality.

This single test, applied honestly, catches more derivative-work risk than any
automated check. It is embedded in:

- The Agent 7 Compliance Auditor (Stage 5 LLM judge)
- The human review checklist (E1 prompt)
- The voice-doc banned-phrase list (catches NCERT-fingerprint phrasing)
- The fingerprint catalog (catches NCERT structural patterns)

If a chunk passes the cascade automatically but fails the "next chunk test" in
human review — the human override wins. Always.

---

## 10. References

- Indian Copyright Act 1957 — full text available at indiacode.nic.in
- The eight verified precedents above — citations included; pull from SCC Online or Manupatra
- NCERT All Rights Reserved notice + 7 April 2024 enforcement notice — cited but not relied on
- Saikrishna Associates briefing (project file) — privileged, not included here
- ANI Media v. OpenAI CS(COMM) 1028/2024 — judgment reserved; monitor

For pipeline behavior questions, consult:
- `_shared/architecture/ADR-001_chinese_wall.md`
- `_shared/architecture/ADR-002_three_tier_english.md`
- `_shared/architecture/ADR-003_two_corpus_hindi.md`
- `_shared/architecture/ADR-004_57_guard.md`
- `_shared/architecture/ADR-005_provenance_dossier.md`
