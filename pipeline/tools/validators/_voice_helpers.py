"""Shared helpers for voice validators.

Single source of truth for: paragraph walking, sentence splitting, word
counting, band lookup. Voice validators import from here so the rules don't
drift across files.
"""
from __future__ import annotations
import json, re
from pathlib import Path


# Maps "5", "6", "5-6" etc. to the canonical band string used in pipeline_config.
def band_for_class(class_num: int | str) -> str:
    n = int(str(class_num).split("-", 1)[0]) if class_num else 5
    if n <= 6:
        return "5-6"
    if n <= 8:
        return "7-8"
    return "9-10"


def chapter_id_class(chapter_id: str) -> int:
    m = re.search(r"_c(\d+)_ch", chapter_id or "")
    return int(m.group(1)) if m else 5


_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Zऀ-ॿ])")
_TOK = re.compile(r"\w+")
CONNECTORS = {"and", "but", "so", "because", "when", "if", "while",
              "although", "since", "though", "yet"}


def sentences(text: str) -> list[str]:
    """Split prose into sentences. Conservative — splits on `.!?` followed by
    capital. Keeps abbreviations etc. intact most of the time."""
    text = (text or "").strip()
    if not text:
        return []
    # Strip MathJax to avoid mis-splitting on $...$
    text = re.sub(r"\$\$.+?\$\$", " MATHEXP ", text, flags=re.DOTALL)
    text = re.sub(r"\$[^$]+?\$", " MATHEXP ", text)
    parts = _SENT_SPLIT.split(text)
    return [p.strip() for p in parts if p.strip()]


def word_count(text: str) -> int:
    return len(_TOK.findall(text or ""))


def walk_paragraphs(draft: dict):
    """Yield (where, paragraph_dict) for every authored paragraph in the draft.

    `where` is a string like "B2/bridge/p1" or "hook/p0" or "summary/p0".
    """
    for j, p in enumerate(draft.get("hook", {}).get("paragraphs", [])):
        yield f"hook/p{j}", p
    for j, p in enumerate(draft.get("introduction", {}).get("paragraphs", [])):
        yield f"introduction/p{j}", p
    for blk in draft.get("blocks", []):
        bid = blk.get("id", "?")
        for ph in blk.get("phases", []):
            pname = ph.get("phase", "?")
            for j, p in enumerate(ph.get("paragraphs", [])):
                yield f"{bid}/{pname}/p{j}", p
    for j, p in enumerate(draft.get("summary", {}).get("paragraphs", [])):
        yield f"summary/p{j}", p


def load_draft(run_dir: Path) -> dict | None:
    p = run_dir / "05_clean_room_author.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def band_window(cfg: dict, band: str) -> dict:
    """Return the sentence-length spec for a band, with fallbacks."""
    return (cfg.get("voice_global", {})
               .get("sentence_length_by_band", {})
               .get(band, {"mean_min": 9, "mean_max": 18, "hard_cap": 35, "floor": 5}))
