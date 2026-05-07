"""figure_collision — three structural checks against the design plan.

Reads `09_design_plan.json` and applies R7.5.3 hard rules without simulating
the browser layout. Catches the failure modes that bit us in real chapters:

  1. Same-track adjacency on a page without `clear_before` → FAIL.
  2. `track=float-*` with `width_pct > 50` on a two-column page (or > 60 on
     full-width) → FAIL.
  3. Two `float-*` figures on the same page whose `width_pct` sums above 95
     → WARN.

If the plan has no `pages[]` or no `layout` blocks, returns PASS — older
plans don't go through this gate.
"""
from __future__ import annotations
import json
from pathlib import Path
from . import Verdict


def _build_lookups(plan: dict):
    """Return (figure_by_id, page_layout_by_pn, elements_per_page)."""
    fig_by_id: dict[str, dict] = {}
    for f in plan.get("figures", []):
        if f.get("element_id"):
            fig_by_id[f["element_id"]] = f
    for g in plan.get("figure_groups", []):
        if g.get("element_id"):
            fig_by_id[g["element_id"]] = g
    page_layout: dict[int, str] = {}
    elements_per_page: dict[int, list[str]] = {}
    for p in plan.get("pages", []):
        pn = p.get("page_number")
        if pn is None:
            continue
        page_layout[pn] = p.get("layout", "two-column")
        elements_per_page[pn] = [
            slot.get("element_id", "") for slot in p.get("main_column_elements", [])
        ]
    return fig_by_id, page_layout, elements_per_page


def check(run_dir: Path, cfg: dict, *_args, **_kw) -> Verdict:
    plan_path = run_dir / "09_design_plan.json"
    if not plan_path.exists():
        return Verdict("figure_collision", "PASS", "no design plan to check")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))

    fig_by_id, page_layout, elements_per_page = _build_lookups(plan)
    if not fig_by_id or not elements_per_page:
        return Verdict("figure_collision", "PASS",
                       "plan has no figures or no pages[] — nothing to collide")

    violations: list[dict] = []   # FAIL items
    warnings: list[dict] = []     # WARN items

    for pn, eids in elements_per_page.items():
        layout = page_layout.get(pn, "two-column")
        page_figs = [(eid, fig_by_id[eid]) for eid in eids if eid in fig_by_id]

        # Rule 2 — float widths too wide for the page layout
        for eid, fig in page_figs:
            L = fig.get("layout") or {}
            track = L.get("track", "")
            width = int(L.get("width_pct", 0)) if L else 0
            if track in ("float-left", "float-right"):
                cap = 50 if layout == "two-column" else 60
                if width > cap:
                    violations.append({
                        "rule": "width_cap",
                        "page": pn,
                        "element_id": eid,
                        "issue": f"{track} at {width}% on {layout} page (cap {cap}%)",
                    })

        # Rule 1 — same-track adjacency without clear_before
        prev_track = None
        for eid, fig in page_figs:
            L = fig.get("layout") or {}
            track = L.get("track", "")
            clear_before = bool(L.get("clear_before", False))
            if track in ("float-left", "float-right", "body") and track == prev_track:
                if not clear_before:
                    violations.append({
                        "rule": "same_track_adjacency",
                        "page": pn,
                        "element_id": eid,
                        "issue": f"second {track} on page {pn} without clear_before",
                    })
            prev_track = track

        # Rule 3 — float width sum > 95 on a single page
        floats = [int((fig.get("layout") or {}).get("width_pct", 0))
                  for _, fig in page_figs
                  if (fig.get("layout") or {}).get("track", "") in ("float-left", "float-right")]
        if len(floats) >= 2 and sum(floats) > 95:
            warnings.append({
                "rule": "float_sum",
                "page": pn,
                "issue": f"float widths sum to {sum(floats)}% on page {pn} (cap 95)",
            })

    if violations:
        return Verdict(
            "figure_collision", "FAIL",
            f"{len(violations)} hard-rule violation(s); see findings",
            findings=violations + warnings,
        )
    if warnings:
        return Verdict(
            "figure_collision", "WARN",
            f"{len(warnings)} float-density warning(s)",
            findings=warnings,
        )
    return Verdict("figure_collision", "PASS",
                   f"{sum(len(v) for v in elements_per_page.values())} element slots checked, no collisions")
