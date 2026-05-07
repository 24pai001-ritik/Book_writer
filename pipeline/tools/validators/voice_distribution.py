"""voice_distribution — V.SL.6 (warn-only).

Sentence distribution should be roughly 30% short / 50% medium / 20% long
(±10pp tolerance). Catches monotone rhythm: all-short or all-long chapters.
"""
from __future__ import annotations
from pathlib import Path
from . import Verdict
from ._voice_helpers import (
    load_draft, walk_paragraphs, sentences, word_count,
    band_for_class, chapter_id_class, band_window,
)


def check(run_dir: Path, cfg: dict, *_args, **_kw) -> Verdict:
    draft = load_draft(run_dir)
    if not draft:
        return Verdict("voice_distribution", "PASS", "no draft")

    cls = chapter_id_class(draft.get("chapter_id", ""))
    band = band_for_class(cls)
    spec = band_window(cfg, band)
    short_max = spec["floor"] + 4   # short = floor..floor+4 (e.g. 5–9 words for 5-6 band)
    long_min = spec["mean_max"] + 1  # long = above the band's window

    total = short = medium = long_ = 0
    for _, para in walk_paragraphs(draft):
        for s in sentences(para.get("text", "")):
            n = word_count(s)
            if n == 0:
                continue
            total += 1
            if n <= short_max:
                short += 1
            elif n >= long_min:
                long_ += 1
            else:
                medium += 1

    if total == 0:
        return Verdict("voice_distribution", "PASS", "no sentences")

    pct_short = short / total
    pct_med = medium / total
    pct_long = long_ / total

    target = {"short": 0.30, "medium": 0.50, "long": 0.20}
    actual = {"short": pct_short, "medium": pct_med, "long": pct_long}
    deltas = {k: actual[k] - target[k] for k in target}
    out_of_band = [k for k, d in deltas.items() if abs(d) > 0.10]

    detail = (f"short {pct_short:.0%} / med {pct_med:.0%} / long {pct_long:.0%} "
              f"(target 30/50/20, ±10pp)")

    if out_of_band:
        return Verdict("voice_distribution", "WARN",
                       f"{detail} — {','.join(out_of_band)} out of band",
                       findings=[{"actual": {k: round(v, 2) for k, v in actual.items()},
                                  "target": target,
                                  "out_of_band": out_of_band}])
    return Verdict("voice_distribution", "PASS", detail)
