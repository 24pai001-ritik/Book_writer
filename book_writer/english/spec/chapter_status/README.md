# English Chapter Status

The English chapter audit lives in `_shared/chapter_audit/chapter_status.json`.
See `_shared/chapter_audit/README.md` for the audit schema.

This directory exists for any English-specific overrides or annotations.

For now, everything English is in `_shared/chapter_audit/chapter_status.json`
filtered by `language == "english"` (or absence of `language` field, since
English is the default).

## Filter for English chapters

```bash
jq '.chapters[] | select(.language == "english" or .language == null)' \
  ../../_shared/chapter_audit/chapter_status.json
```

## Mode routing

The mode_routing logic in `chapter_status.json` applies to English chapters
without modification:

- `PD_AVAILABLE` → mode = `PD`
- `IN_COPYRIGHT` → mode = `IN_COPYRIGHT`
- `BORDERLINE_PD_BY_2031` → mode = `IN_COPYRIGHT` (treat as in-copyright until verified)
- `NCERT_COMMISSIONED` → mode = `IN_COPYRIGHT`
- `FLAGGED` → mode = `HUMAN_REVIEW`
