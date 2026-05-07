# Math — Strands (index)

Every math chapter declares one **primary strand**. The Stage 5 author reads `playbook.md` plus the strand file matching the chapter's primary strand.

| Strand | File | Covers |
|---|---|---|
| Arithmetic & Number Sense | `strand_arithmetic.md` | Whole numbers, place value, fractions, decimals, percentages, ratios, integers, four operations |
| Measurement | `strand_measurement.md` | Length, weight, capacity, volume, time, money, unit conversion |
| Algebra | `strand_algebra.md` | Variables, expressions, equations, identities, polynomials, factoring |
| Geometry | `strand_geometry.md` | Shape, angle, congruence, similarity, area, perimeter, surface area, volume, lines, circles, transformations |
| Statistics & Probability | `strand_statistics.md` | Data handling, central tendency, dispersion, charts, probability |

A chapter may touch a secondary strand (e.g. a measurement chapter that uses some arithmetic). The Stage 5 author reads only the primary strand file by default; if a secondary is significant, the chapter metadata declares it and the author reads both.

Strand is inferred from the concept graph if the chapter does not declare one explicitly: the strand whose topics dominate `concept_graph.concepts[].name` wins.
