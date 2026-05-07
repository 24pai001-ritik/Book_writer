# Social Science — Cartography Rules

Hard rules for any map of India that appears in any chapter of this house. Stage 4.5 (asset reconciler) checks every map and **hard-blocks** the run if any rule is violated.

## Survey of India compliance

- **Aksai Chin** is shown as part of India.
- **Arunachal Pradesh** is shown as part of India, with its full extent.
- **Jammu & Kashmir, Ladakh** are shown with India's claimed boundary.
- **Lakshadweep** and **Andaman & Nicobar Islands** appear on every India map. (They are often dropped from informal maps.)
- **The K2K coast** (Kanyakumari to Kashmir, the entire Indian coastline) is shown intact.
- The **Line of Control** and **Line of Actual Control** are marked when the map's purpose covers those regions, with India's claim shown unbroken.
- The **maritime boundary** in the Indian Ocean is consistent with Survey of India publications.

## Rules of presentation

- Map titles do not say "Indian Subcontinent" when the map is "India". The terms are not synonyms.
- State boundaries are shown only when the map is at a scale that supports them.
- Disputed external boundaries are *labelled* as such ("Line of Control with Pakistan"), not hidden.
- The map's source is credited in the caption. Source attribution names the in-house cartographer or the open-data dataset; it never names the source textbook.

## Process

1. Stage 3 (asset cataloger) tags every map with `kind: map`.
2. Stage 4.5 (asset reconciler) inspects every map flagged in stage 3.
3. If any rule above is violated, the reconciler returns `verdict: mismatch` and adds the asset to `hard_blocks`.
4. The pipeline halts. A human reviews. The map is replaced; the run resumes.

## What never appears

- Any map sourced from outside India that omits Aksai Chin, Arunachal, or the islands.
- Any map labelled "for representation only" without that label being printed in the rendered chapter.
