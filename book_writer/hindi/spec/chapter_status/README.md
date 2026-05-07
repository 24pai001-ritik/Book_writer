# Hindi Chapter Status

The Hindi chapter audit lives in `_shared/chapter_audit/chapter_status.json`.

This directory exists for Hindi-specific overrides and annotations. The
key Hindi-specific logic is bhaavarth eligibility per chapter — see
`hindi/spec/bhaavarth_eligibility/gate_logic.md`.

## Filter for Hindi chapters

```bash
jq '.chapters[] | select(.language == "hindi")' \
  ../../_shared/chapter_audit/chapter_status.json
```

## Hindi-specific status flags

In addition to English's PD_AVAILABLE / IN_COPYRIGHT / BORDERLINE_PD_BY_2031
/ NCERT_COMMISSIONED / FLAGGED, Hindi chapters may carry:

- `bhaavarth_eligibility`: PERMIT_FULL | FORBID_USE_THEMATIC | FORBID_FLAG_FOR_REVIEW
- `moral_rights_critical`: true | false  (§57 sensitivity)
- `translator_pd_status`: VERIFIED | UNRESOLVED | NOT_APPLICABLE  (for translated
  works where translator copyright runs separately)

## Mode routing

Same as English. Bhaavarth eligibility is a separate gate evaluated by
`hindi/tools/bhaavarth_gate/gate.py` and does NOT affect mode routing
directly — a chapter can be PD mode (full source available) but bhaavarth-
forbidden if the author's §57 sensitivity is unverified.
