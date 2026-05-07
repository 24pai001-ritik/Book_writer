# English Literary Specs Library

This directory accumulates `literary_spec.json` outputs from Agent 2 across
production runs. The library serves three purposes:

1. **Reuse** — when re-running a chapter (e.g., after voice doc V1.1
   recalibration), the spec can be reused without re-invoking Agent 2.
2. **Audit** — the spec is the legal interface between the contaminated
   team (Agent 2) and the clean team (Agent 5). Archived specs make the
   wall auditable.
3. **Pattern library** — over time, common patterns emerge (PD poetry
   spec shape, in-copyright prose spec shape, etc.) that inform Agent 2
   prompt engineering.

## Naming convention

```
<textbook>_cl<grade>_<chapter_id>_<spec_version>.json
```

Examples:
- `santoor_cl5_ch9_vocation_v1.json` — Tagore "Vocation" Cl 5 Santoor
- `firstflight_cl9_ch1_letterToGod_v1.json` — Cl 9 First Flight Ch 1
- `beehive_cl9_ch1_soundOfMusic_v1.json` — Cl 9 Beehive Ch 1

## Spec schema

All entries conform to `lit-spec-1.0` — see Agent 2 for the schema definition.

## Archival policy

Specs are immutable once archived. Updates produce new versioned entries
(`v2.json`, `v3.json`). The orchestrator picks the highest-version spec
unless a specific version is requested.
