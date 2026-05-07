# ASL & CASLT Speaking-Listening Pipeline

> **Status:** V0.1 May 2026. Skeleton only. Phase 3 deliverable.

ASL = Assessment of Speaking and Listening (CBSE Cl 9–10).
CASLT = Continuous Assessment of Speaking and Listening Tasks (CBSE Cl 6–8).

These are oral-skill components of the CBSE English curriculum that need
their own chunk type.

## Why a separate sub-pipeline

Speaking-listening tasks differ from literary chunks:
- **Audio output** — chunks produce TTS-ready scripts, not just printed prose
- **Pronunciation guidance** — IPA or simplified pronunciation hints
- **Listening comprehension passages** — fresh audio scripts, ZERO overlap
  with NCERT audio (which is itself often borrowed from BBC/All India Radio)
- **Role-play scripts** — dialogues for student pairs/groups
- **Phonics + intonation pedagogy** — features absent from literary chunks

## Sub-pipeline architecture

Reuses:
- Voice Doc V1.0 (script tone matches house voice)
- Provenance dossier
- TTS infrastructure (when scripts are voiced)

Distinct:
- Phonetic/IPA dictionary
- Intonation marking conventions
- Role-play script schema
- Audio-asset rights tracking (NEVER use NCERT audio; commission fresh)

## CBSE ASL/CASLT topic areas

- Cl 6–8: introductions, descriptions, narrating, requesting, giving
  directions, listening for gist + detail
- Cl 9–10: discussions, role-plays, oral presentations,
  listening for inference, speaking with prepared notes

## NCERT audio rights

Critical: the NCERT-supplied audio for ASL/CASLT chapters is recorded by
NCERT-commissioned voice artists. Reasonify produces FRESH audio with its
own commissioned artists. NCERT scripts are also off-limits — the actual
practice items must be original.

## Phase 3 sequencing

After Phase 2's literary corpus is complete, activate this sub-pipeline.
Voice studio costs (₹3000–8000/hour for professional Hindi+English voice
artists) are budgeted in Phase 3.
