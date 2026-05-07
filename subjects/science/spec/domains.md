# Science — Domains (index)

Every science chapter declares one **primary domain**. The Stage 5 author reads `playbook.md` plus the domain file matching the chapter's primary domain.

| Domain | File | Covers |
|---|---|---|
| Physics | `domain_physics.md` | Motion, force, energy, light, sound, electricity, magnetism, heat, universe |
| Chemistry | `domain_chemistry.md` | Matter, atoms, molecules, mixtures, solutions, acids/bases, metals/non-metals, reactions, periodic table |
| Biology | `domain_biology.md` | Plants, animals, human body, cells, ecosystems, genetics, evolution, health |

A chapter may touch a secondary domain (e.g. biochemistry blurs chemistry and biology). The Stage 5 author reads only the primary by default; if a secondary is significant, the chapter metadata declares it and the author reads both.

Domain is inferred from the concept graph if the chapter does not declare one explicitly: the domain whose topics dominate `concept_graph.concepts[].name` wins.
