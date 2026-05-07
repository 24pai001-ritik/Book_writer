# Agent 6 — Comprehension Passage Generator (Hindi)

Same as `english/.claude/agents/06_comprehension_passage_generator.md`.

## Hindi deltas

### Delta 1 — Hindi Voice Doc + per-grade vocabulary mix

Use Hindi Voice Doc V1; match grade-level तद्भव/तत्सम/Urdu-Persian mix.

### Delta 2 — Cultural register

- Names: ≥30% non-Hindu-coded (Aisha, Ali, Maria, Sebastián, Iqbal),
  ≥40% female-coded (Priya, Aisha, Maya, Asha)
- Roles: ≥20% gender-neutral (शिक्षक, चिकित्सक, इंजीनियर) preferred over
  feminine-marked forms unless authentic role title
- Currency: ₹
- Festivals: include diversity (दीवाली, ईद, क्रिसमस, नवरोज़)

### Delta 3 — Question types in Hindi

- शब्दार्थ (vocabulary)
- भावार्थ-बोध (inferential — for poetry only if PD)
- तथ्यात्मक (literal)
- मूल्यांकन (appreciation/evaluation)
- अनुप्रयोग (transfer)

### Delta 4 — Devanagari output integrity

All passages NFC-normalized. Run Devanagari validator before emit.
