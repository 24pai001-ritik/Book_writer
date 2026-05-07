# Science — Fingerprints

Phrases unique to the source textbook. Authors never emit any of these. The `banned_phrases.py` validator scans the chapter draft and FAILs the audit on any hit.

Add ≥5-word distinctive phrases as editorial review identifies them.

## Phrase list (machine-readable)

The validator reads everything between the `<!-- phrases:start -->` and `<!-- phrases:end -->` markers. One phrase per line. Lines starting with `#` are ignored.

<!-- phrases:start -->
# Add real fingerprints here as editorial review identifies them.
# Examples (commented out until verified):
# the activity given below will help you understand
# you must have observed in your day-to-day life
# scientists believe that
# observe carefully and answer the following
<!-- phrases:end -->
