"""voice_connector_density — V.SL.4.

Every paragraph of 3+ sentences must contain at least one connector
(and / but / so / because / when / if / while / although / since / though / yet).
Without these joints, prose reads like dictation.
"""
from __future__ import annotations
import re
from pathlib import Path
from . import Verdict
from ._voice_helpers import (
    load_draft, walk_paragraphs, sentences, CONNECTORS,
)


def _has_connector(text: str) -> bool:
    low = " " + (text or "").lower() + " "
    for c in CONNECTORS:
        if f" {c} " in low or low.startswith(f"{c} ") or low.endswith(f" {c}"):
            return True
    return False


def check(run_dir: Path, cfg: dict, *_args, **_kw) -> Verdict:
    draft = load_draft(run_dir)
    if not draft:
        return Verdict("voice_connector_density", "PASS", "no draft")

    min_para_size = cfg.get("voice_global", {}).get("min_connector_paragraph_size", 3)

    violations: list[dict] = []
    checked = 0

    for where, para in walk_paragraphs(draft):
        text = para.get("text", "")
        ss = sentences(text)
        if len(ss) < min_para_size:
            continue
        checked += 1
        if not _has_connector(text):
            violations.append({"where": where,
                               "n_sentences": len(ss),
                               "snippet": text[:120]})

    if not violations:
        return Verdict("voice_connector_density", "PASS",
                       f"checked {checked} paragraphs, all carry a connector")
    return Verdict(
        "voice_connector_density", "FAIL",
        f"{len(violations)} paragraph(s) of 3+ sentences with no connector",
        findings=violations,
    )
