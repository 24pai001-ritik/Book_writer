# Math — Fingerprints

Phrases unique to the source textbook. Authors never emit any of these. The `banned_phrases.py` validator scans the chapter draft and FAILs the audit on any hit.

When you add a phrase here, it must be:
- ≥ 5 words long.
- Distinctive (not a common English compound).
- Verified by editorial review as a phrase the source uses repeatedly across chapters.

Carve-outs (mathematical facts and standard English) live in `pipeline/tools/carve_outs_*.txt` and are *not* duplicated here.

## Phrase list (machine-readable)

The validator reads everything between the `<!-- phrases:start -->` and `<!-- phrases:end -->` markers below. One phrase per line. Lines starting with `#` are comments and are ignored. Phrases are matched case-insensitive against paragraph text.

<!-- phrases:start -->
# Add real fingerprints here as editorial review identifies them.
# Examples (commented out until verified):
# the smaller the bottom number is the bigger the piece
# count the squares carefully in the box
<!-- phrases:end -->
