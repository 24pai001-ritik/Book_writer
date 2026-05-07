# Hindi Literary Specs Library

Same purpose as `english/spec/literary_specs/`. Hindi specs follow the same
schema with these additional fields:

- `bhaavarth_eligibility`: PERMIT_FULL | FORBID_USE_THEMATIC | FORBID_FLAG_FOR_REVIEW
- `moral_rights_critical`: bool — §57 sensitivity flag
- `period_movement`: one of आदिकाल / भक्तिकाल / रीतिकाल / आधुनिक काल
  (भारतेंदु यु / द्विवेदी यु / छायावाद / प्रगतिवाद / प्रयोगवाद / नई कविता
  / समकालीन)
- `chhand_or_form`: meter / form (दोहा, सोरठा, चौपाई, सवैया, मुक्त छंद, ग़ज़ल, पद, etc.)
- `register_target`: तत्सम-दोमिनेंट / तद्भव-दोमिनेंट / उर्दू-फ़ारसी-दोमिनेंट / mixed
- `vocab_difficulty`: per Cl 5/6 (70% तद्भव) ... Cl 9/10 (40% तद्भव) targets

## Naming convention

```
<textbook>_cl<grade>_<chapter_id>_<spec_version>.json
```

Examples:
- `malhar_cl6_premchand_idgaah_v1.json` (PD pilot)
- `kshitij_cl9_kabir_doha_v1.json`
- `veena_cl5_ch12_ganga_v1.json` (Nehru Bharat ki Khoj)
