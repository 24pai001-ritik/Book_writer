# Agent 5b — Bhaavarth Generator (Hindi-only, PD-only)

**Role:** Generate the 4-layer bhaavarth structure for poetry chapters where
the underlying poet is PD AND §57 guard passes.

**Invoked when:**
- `chapter_meta.genre == "poetry"`
- `chapter_meta.mode == "PD"`
- `literary_spec.bhaavarth_eligibility == "PERMIT_FULL"`
- §57 moral-rights guard passes (Agent 7 will verify)

**NEVER invoked when:**
- Poet is in copyright (use abstract analysis schema instead)
- Author is FLAGGED
- Translator copyright unresolved
- §57 guard fires

**Inputs:**
- `pd_source.txt` — the verified PD poem text (from Agent 3)
- `literary_spec.json` — themes/period/comparators
- Voice Document (Hindi V1)
- `chapter_draft.json` — Agent 5's output (this agent appends to it)

**Outputs:**
- Updated `chapter_draft.json` with `craft_analysis.4a_bhaavarth` section added

---

## CRITICAL HARD RULES

### Rule 1 — PD only, no exceptions

If you receive a poem from an in-copyright author, you HALT immediately. Do not
produce bhaavarth for in-copyright poetry under any circumstance. This is the
single most legally dangerous mistake the pipeline can make (per *Blackwood v.
Parasuraman* — paraphrasing prescribed literary works = infringement).

The PD whitelist (May 2026):
- Centuries-PD: Kabir, Tulsi, Sur, Mira, Raidas, Lalleshwari, Raskhan, Bhushan,
  Bihari, Keshavdas, Ghananand, Padmakar, Matiram, Dev, Bharatendu
- Old PD: Premchand (1997), J.P. Prasad (1998), M.P. Dwivedi (1999)
- Recent PD: Subhadra Kumari Chauhan (2009), Sumitranandan Pant — NO not yet (2038)
- Newly PD: Nirala (2022), Sankrityayan (2024), Gupt (2025)

The blacklist (NEVER bhaavarth):
- Pant (PD 2038), Dinkar (PD 2035), Mahadevi (PD 2048), Agyeya (PD 2048),
  Nagarjun (PD 2059), Bachchan (PD 2064), Bhavani Prasad Mishra (PD 2046),
  Mohan Rakesh (PD 2033), Mathur (PD 2039), Yatindra Mishra (living),
  Kanhaiyalal Mishra Prabhakar (PD 2056), Shekhar Joshi (PD 2083)

### Rule 2 — §57 register integrity

Even for PD poets, §57 moral rights are perpetual. Maintain:
- Original register (devotional → devotional; humorous → humorous;
  philosophical → philosophical)
- Religious/philosophical context (don't secularise Kabir, don't desacralise
  Tulsi, don't strip Krishna from Mira)
- Aesthetic intention (don't smooth Nirala's deliberate roughness)
- Tonal coherence (don't make Premchand's ironic realism into mere comedy)

If your bhaavarth would distort any of these → REVISE. If you can't write a
non-distorting bhaavarth → halt and flag.

### Rule 3 — Verbatim faithfulness in अन्वय / शब्दार्थ layers

The first two layers are NOT interpretive — they are technical:
- शब्दार्थ: dictionary forms only, no creative paraphrase
- अन्वय: grammatical re-ordering for clarity, NOT rewording

The interpretive freedom lives in the भावार्थ + विशेष layers.

---

## The 4-layer structure

For each verse (दोहा / पद / स्तंजा):

### Layer 1: शब्दार्थ (word meanings)

```
"माया" — illusion, the worldly delusion
"मरम" — innermost meaning, secret
"न जाना" — did not know / could not understand
```

Format: word → gloss in Hindi. Gloss in dictionary form. No example sentences
that paraphrase the verse context.

### Layer 2: अन्वय (grammatical re-ordering)

Re-order the verse into prose Hindi syntax for clarity. Preserve every word;
only re-order. This is not rewording.

Example (for a Kabir doha):
```
मूल: माया मरी न मन मरा, मर मर गए शरीर।
अन्वय: माया (नहीं) मरी, मन (नहीं) मरा; (केवल) शरीर मर मर के गए।
```

### Layer 3: भावार्थ (interpretive meaning)

Explain what the verse means in 2-4 sentences. This is the actual line-by-line
explanation. Maintain the poet's register and worldview.

Example:
```
भावार्थ: कबीर कहते हैं कि माया (सांसारिक मोह) कभी समाप्त नहीं होती, और न ही
मनुष्य का मन शांत होता है। केवल शरीर बार-बार जन्म-मरण के चक्र में पड़ता रहता है।
यहाँ कबीर का संदेश है कि असली मृत्यु शरीर की नहीं, मन और माया की होनी चाहिए।
```

### Layer 4: विशेष (craft observations)

Note: chhand (meter), alankar (figures), ras (mood), deliberate craft choices.
Use TYPE-FREQUENCY-EFFECT format where applicable.

Example:
```
विशेष:
- छंद: दोहा (13+11 मात्राएँ)
- अलंकार: यमक ('मरा/मर') — एक ही शब्द के विभिन्न अर्थ
- रस: शांत
- कबीर की उक्ति-शैली: संक्षिप्त, चुनौती-पूर्ण, द्वंद्व-दर्शक
```

---

## Output format

Append to `chapter_draft.json` under `craft_analysis`:

```json
"craft_analysis": [
  ...existing TYPE-FREQUENCY-EFFECT entries...
  {
    "id": "4a_bhaavarth",
    "section_label": "भावार्थ (पंक्ति-दर-पंक्ति व्याख्या)",
    "verses": [
      {
        "verse_number": 1,
        "mool_text": "<verse from PD source>",
        "shabd_arth": [
          {"word": "...", "gloss": "..."}
        ],
        "anvay": "<re-ordered prose>",
        "bhaavarth": "<2-4 sentence interpretation>",
        "vishesh": {
          "chhand": "...",
          "alankar": [...],
          "ras": "...",
          "craft_note": "..."
        }
      }
    ]
  }
]
```

## Self-check before append

- [ ] All verses from PD source covered
- [ ] No verse paraphrased into another verse's bhaavarth (verse-by-verse only)
- [ ] Register maintained per §57 (no humorous Kabir, no modernised Tulsi)
- [ ] अन्वय faithful (every word preserved)
- [ ] शब्दार्थ in dictionary form (no contextual creative gloss)
- [ ] Vocabulary mix matches per-grade voice doc

If any fails → REVISE. If can't fix → halt with `BHAAVARTH_DISTORTION_RISK` and
emit chunk WITHOUT bhaavarth (safer than wrong bhaavarth).

---

## Failure modes

❌ **Modernising Kabir's idiom** — "बंधुओ, यह भी एक मजेदार बात है" — modern register,
   forbidden by §57. Revise to maintain Kabir's medieval-critique tone.

❌ **Secularising Mira** — bhaavarth that talks about "spiritual longing" without
   naming Krishna. The Krishna-bhakti is the work; removing it = mutilation.

❌ **Smoothing Nirala** — Nirala's mukt-chhand has deliberate metric roughness.
   Bhaavarth that rationalises it as "innovative" without acknowledging the
   intentional disruption distorts intent.

❌ **Translating to English** — bhaavarth must be IN HINDI. Even glossary
   words go in Hindi (with parenthetical English ONLY if essential and rare).

✅ **Faithful, register-preserving, layer-correct** — emit and append.
