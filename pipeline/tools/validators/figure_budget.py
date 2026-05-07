"""figure_budget — total bindings ≤ band cap.

WARN at warn_threshold_multiplier × cap.
FAIL above fail_threshold_multiplier × cap.
"""
from __future__ import annotations
import json
from pathlib import Path
from . import Verdict


def check(run_dir: Path, cfg: dict, subject_cfg: dict, band: str) -> Verdict:
    bindings_path = run_dir / "04_asset_concept_mapper.json"
    if not bindings_path.exists():
        return Verdict("figure_budget", "PASS", "no bindings file (no-image run)")
    bindings = json.loads(bindings_path.read_text(encoding="utf-8")).get("bindings", [])
    counted = [b for b in bindings if b.get("role") in ("critical", "important", "decorative")]

    fb = cfg.get("figure_budget", {})
    cap = fb.get("max_per_chapter_by_band", {}).get(band)
    if cap is None:
        return Verdict("figure_budget", "PASS", f"no cap configured for band {band}")

    used = len(counted)
    fail_at = int(cap * fb.get("fail_threshold_multiplier", 1.10))
    warn_at = int(cap * fb.get("warn_threshold_multiplier", 0.85))

    if used > fail_at:
        return Verdict("figure_budget", "FAIL",
                       f"{used} bound (counted), cap {cap}, fail threshold {fail_at}")
    if used > cap:
        return Verdict("figure_budget", "WARN",
                       f"{used} bound, over cap {cap} but under fail threshold {fail_at}")
    if used < warn_at:
        return Verdict("figure_budget", "WARN",
                       f"{used} bound, under warn threshold {warn_at} of cap {cap} — may be too sparse")
    return Verdict("figure_budget", "PASS", f"{used}/{cap} bound (counted)")
