"""figure_dedup — flag bindings whose filename differs only in trailing .E<n>,
and FAIL when two figure entries inside the same anchor block point to the
exact same asset_id (R7.5.3 rule 6).

Sibling assets (E1, E2 of the same scene) are warned; identical-asset twins
in one block are a hard fail.
"""
from __future__ import annotations
import json, re
from collections import defaultdict
from pathlib import Path
from . import Verdict


def _check_same_asset_in_block(run_dir: Path) -> list[dict]:
    """Scan 09_design_plan.json for two figures with the same asset_id inside
    the same anchor block_id. Returns a list of offending groups."""
    plan_path = run_dir / "09_design_plan.json"
    if not plan_path.exists():
        return []
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []

    by_block: dict[tuple[str, str], list[str]] = defaultdict(list)
    for fig in plan.get("figures", []):
        aid = fig.get("ref", {}).get("asset_id", "")
        bid = fig.get("anchor_paragraph_ref", {}).get("block_id", "")
        if aid and bid:
            by_block[(bid, aid)].append(fig.get("element_id", ""))

    return [
        {"block_id": bid, "asset_id": aid, "element_ids": eids}
        for (bid, aid), eids in by_block.items() if len(eids) > 1
    ]


def check(run_dir: Path, cfg: dict, *_) -> Verdict:
    # Hard fail: same asset twice in one block.
    block_dups = _check_same_asset_in_block(run_dir)
    if block_dups:
        return Verdict(
            "figure_dedup", "FAIL",
            f"{len(block_dups)} block(s) bind the same asset twice (R7.5.3 rule 6)",
            findings=block_dups,
        )

    bindings_path = run_dir / "04_asset_concept_mapper.json"
    if not bindings_path.exists():
        return Verdict("figure_dedup", "PASS", "no bindings")
    bindings = json.loads(bindings_path.read_text(encoding="utf-8")).get("bindings", [])

    fb = cfg.get("figure_budget", {})
    if not fb.get("dedup_by_filename_stem", True):
        return Verdict("figure_dedup", "PASS", "dedup disabled in config")
    pattern = re.compile(fb.get("dedup_stem_pattern", r"^(.+?)\.E\d+$"))

    groups: dict[str, list[str]] = defaultdict(list)
    for b in bindings:
        aid = b.get("asset_id", "")
        # strip .png to apply pattern, then re-attach for reporting
        m = pattern.match(aid.removesuffix(".png"))
        stem = m.group(1) if m else aid.removesuffix(".png")
        groups[stem].append(aid)

    duplicates = [{"stem": s, "assets": v} for s, v in groups.items() if len(v) > 1]
    if not duplicates:
        return Verdict("figure_dedup", "PASS", "no sibling-of-bound duplicates")
    return Verdict(
        "figure_dedup", "WARN",
        f"{len(duplicates)} group(s) of sibling assets bound; consider dropping one per group",
        findings=duplicates,
    )
