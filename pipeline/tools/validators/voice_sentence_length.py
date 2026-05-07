"""voice_sentence_length — V.SL.1, V.SL.2, V.SL.3.

V.SL.1: chapter mean sentence length falls in the band's window.
V.SL.2: no sentence exceeds the band's hard cap.
V.SL.3: at most 5% of sentences fall below the band's floor.
"""
from __future__ import annotations
import statistics
from pathlib import Path
from . import Verdict
from ._voice_helpers import (
    load_draft, walk_paragraphs, sentences, word_count,
    band_for_class, chapter_id_class, band_window,
)


def check(run_dir: Path, cfg: dict, *_args, **_kw) -> Verdict:
    draft = load_draft(run_dir)
    if not draft:
        return Verdict("voice_sentence_length", "PASS", "no draft")

    cls = chapter_id_class(draft.get("chapter_id", ""))
    band = band_for_class(cls)
    spec = band_window(cfg, band)

    all_lens: list[int] = []
    over_cap: list[dict] = []
    under_floor: list[dict] = []

    for where, para in walk_paragraphs(draft):
        text = para.get("text", "")
        for s in sentences(text):
            n = word_count(s)
            if n == 0:
                continue
            all_lens.append(n)
            if n > spec["hard_cap"]:
                over_cap.append({"where": where, "len": n, "snippet": s[:80]})
            elif n < spec["floor"]:
                under_floor.append({"where": where, "len": n, "snippet": s[:80]})

    if not all_lens:
        return Verdict("voice_sentence_length", "PASS", "no sentences")

    mean = statistics.fmean(all_lens)
    short_ratio = len(under_floor) / len(all_lens) if all_lens else 0

    findings = []
    fail = False
    warn = False

    # V.SL.1 — mean within band
    if mean < spec["mean_min"] - 1 or mean > spec["mean_max"] + 1:
        fail = True
        findings.append({"rule": "V.SL.1", "issue":
            f"mean {mean:.1f} outside band {band} window [{spec['mean_min']}, {spec['mean_max']}] by >1"})
    elif mean < spec["mean_min"] or mean > spec["mean_max"]:
        warn = True
        findings.append({"rule": "V.SL.1", "issue":
            f"mean {mean:.1f} just outside band {band} window [{spec['mean_min']}, {spec['mean_max']}]"})

    # V.SL.2 — hard cap (any single violation = FAIL)
    if over_cap:
        fail = True
        findings.append({"rule": "V.SL.2", "issue":
            f"{len(over_cap)} sentence(s) over hard cap {spec['hard_cap']}",
            "samples": over_cap[:5]})

    # V.SL.3 — floor with 5% carve-out for deliberate emphasis
    if short_ratio > 0.05:
        fail = True
        findings.append({"rule": "V.SL.3", "issue":
            f"{len(under_floor)} sentence(s) below floor {spec['floor']} "
            f"({short_ratio:.0%} of total; carve-out cap 5%)",
            "samples": under_floor[:5]})

    if fail:
        return Verdict("voice_sentence_length", "FAIL",
                       f"band={band}, mean={mean:.1f}", findings=findings)
    if warn:
        return Verdict("voice_sentence_length", "WARN",
                       f"band={band}, mean={mean:.1f}", findings=findings)
    return Verdict("voice_sentence_length", "PASS",
                   f"band={band}, mean={mean:.1f}, n={len(all_lens)}")
