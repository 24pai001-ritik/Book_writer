"""readability_grade — V.RG.1.

Flesch–Kincaid grade level should match the chapter's grade band.
WARN outside the tolerance window; PASS otherwise.

Computed manually (no external dep): 0.39·(words/sentences) + 11.8·(syllables/words) − 15.59.
"""
from __future__ import annotations
import re
from pathlib import Path
from . import Verdict
from ._voice_helpers import (
    load_draft, walk_paragraphs, sentences, word_count,
    band_for_class, chapter_id_class,
)


_VOWEL_GROUP = re.compile(r"[aeiouyAEIOUY]+")


def _syllables(word: str) -> int:
    """Cheap English syllable count. ±1 per word; aggregate is close enough
    for FK. Strips trailing silent 'e' and clamps minimum to 1."""
    w = re.sub(r"[^A-Za-z]", "", word)
    if not w:
        return 0
    groups = _VOWEL_GROUP.findall(w)
    n = len(groups)
    if w.endswith("e") and n > 1:
        n -= 1
    return max(1, n)


# Target FK grade per band — slightly tighter than the band number itself,
# because FK overstates difficulty on Indian-context prose with named scenarios.
TARGETS = {
    "5-6":  {"min": 5.0, "max": 6.5},
    "7-8":  {"min": 6.5, "max": 8.5},
    "9-10": {"min": 8.5, "max": 10.5},
}


def check(run_dir: Path, cfg: dict, *_args, **_kw) -> Verdict:
    draft = load_draft(run_dir)
    if not draft:
        return Verdict("readability_grade", "PASS", "no draft")

    cls = chapter_id_class(draft.get("chapter_id", ""))
    band = band_for_class(cls)
    target = TARGETS.get(band, {"min": 5.0, "max": 9.0})

    n_words = 0
    n_syll = 0
    n_sents = 0

    for _, para in walk_paragraphs(draft):
        for s in sentences(para.get("text", "")):
            words = re.findall(r"[A-Za-z']+", s)
            if not words:
                continue
            n_sents += 1
            n_words += len(words)
            n_syll += sum(_syllables(w) for w in words)

    if n_sents == 0 or n_words == 0:
        return Verdict("readability_grade", "PASS", "no measurable prose")

    fk = (0.39 * (n_words / n_sents) + 11.8 * (n_syll / n_words) - 15.59)
    fk_round = round(fk, 1)

    detail = f"FK grade {fk_round}, band {band} target {target['min']}-{target['max']}"
    if fk < target["min"]:
        return Verdict("readability_grade", "WARN",
                       f"{detail} — easier than target (oversimplified prose?)")
    if fk > target["max"]:
        return Verdict("readability_grade", "WARN",
                       f"{detail} — harder than target (dense prose?)")
    return Verdict("readability_grade", "PASS", detail)
