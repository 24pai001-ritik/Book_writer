"""unfulfilled_needs — Stage 4 may declare `unmet_needs[]` for image gaps.

If any unmet need is `severity: blocking`, FAIL — the pipeline halts and the
operator must commission art (or supply an image, or downgrade the need).
"""
from __future__ import annotations
import json
from pathlib import Path
from . import Verdict


def check(run_dir: Path, cfg: dict, *_) -> Verdict:
    bindings_path = run_dir / "04_asset_concept_mapper.json"
    if not bindings_path.exists():
        return Verdict("unfulfilled_needs", "PASS", "no bindings file")
    data = json.loads(bindings_path.read_text(encoding="utf-8"))
    needs = data.get("unmet_needs", [])
    if not needs:
        return Verdict("unfulfilled_needs", "PASS", "no unmet needs declared")

    blocking = [n for n in needs if n.get("severity") == "blocking"]
    preferred = [n for n in needs if n.get("severity") == "preferred"]

    if blocking:
        return Verdict(
            "unfulfilled_needs", "FAIL",
            f"{len(blocking)} blocking image need(s); pipeline cannot ship without these",
            findings=blocking,
        )
    return Verdict(
        "unfulfilled_needs", "WARN",
        f"{len(preferred)} preferred image need(s) — chapter ships, but prose is doing extra work",
        findings=preferred,
    )
