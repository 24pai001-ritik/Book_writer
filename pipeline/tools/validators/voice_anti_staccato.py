"""voice_anti_staccato — V.SL.5.

At most 40% of sentences may be ≤8 words. WARN above 35%, FAIL above 40%.
Catches choppy "list-pretending-to-be-prose" runs.
"""
from __future__ import annotations
from pathlib import Path
from . import Verdict
from ._voice_helpers import load_draft, walk_paragraphs, sentences, word_count


SHORT_THRESHOLD = 8
WARN_AT = 0.35
FAIL_AT = 0.40


def check(run_dir: Path, cfg: dict, *_args, **_kw) -> Verdict:
    draft = load_draft(run_dir)
    if not draft:
        return Verdict("voice_anti_staccato", "PASS", "no draft")

    short_threshold = (cfg.get("voice_global", {})
                          .get("short_sentence_threshold_words", SHORT_THRESHOLD))
    fail_at = cfg.get("voice_global", {}).get("anti_staccato_max_short_ratio", FAIL_AT)
    warn_at = max(0.0, fail_at - 0.05)

    total = 0
    short = 0
    short_paragraphs: list[dict] = []  # paragraphs with >=70% short sentences

    for where, para in walk_paragraphs(draft):
        ss = sentences(para.get("text", ""))
        if not ss:
            continue
        para_short = sum(1 for s in ss if word_count(s) <= short_threshold)
        total += len(ss)
        short += para_short
        if len(ss) >= 3 and para_short / len(ss) >= 0.7:
            short_paragraphs.append({
                "where": where,
                "ratio": round(para_short / len(ss), 2),
                "n_sentences": len(ss),
            })

    if total == 0:
        return Verdict("voice_anti_staccato", "PASS", "no sentences")

    ratio = short / total
    findings = []
    if short_paragraphs:
        findings.append({"rule": "V.SL.5",
                         "issue": "paragraphs running ≥70% short sentences",
                         "samples": short_paragraphs[:8]})

    if ratio >= fail_at:
        return Verdict(
            "voice_anti_staccato", "FAIL",
            f"{ratio:.0%} short (≤{short_threshold}w), cap {fail_at:.0%}",
            findings=findings)
    if ratio >= warn_at:
        return Verdict(
            "voice_anti_staccato", "WARN",
            f"{ratio:.0%} short, approaching cap {fail_at:.0%}",
            findings=findings)
    return Verdict("voice_anti_staccato", "PASS",
                   f"{ratio:.0%} short, n={total}")
