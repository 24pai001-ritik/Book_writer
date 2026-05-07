"""
Hindi n-gram scanner. Stricter than English:
  HARD_BLOCK at 5-gram (vs English 8-gram)
  SOFT_WARN  at 4-gram (vs English 5-gram)

Hindi literary phrases are denser — fewer grams encode more.

Pre-processing pipeline (CRITICAL — must match build_index.py exactly):
  1. NFC normalisation
  2. Anusvara canonicalisation (वंदना ↔ वन्दना)
  3. Nukta canonicalisation (precomposed क़ vs decomposed क+्)
  4. ZWJ/ZWNJ canonicalisation
  5. Indic tokenisation via indic-nlp-library

Without these steps, the same string encoded two ways evades the scanner.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

# ---- Hindi pre-processing --------------------------------------------------

def normalize_hindi(text: str) -> str:
    """
    Full Hindi normalization pipeline. Order matters.
    """
    # 1. NFC (composed forms)
    text = unicodedata.normalize("NFC", text)

    # 2. Anusvara canonicalization — convert explicit nasal-conjuncts to anusvara
    # Standard Reasonify convention: prefer anusvara form (वंदना) for non-Sanskrit
    # Replace ्न+द → ंद; ्म+ब → ंब; ्म+प → ंप; ्न+त → ंत; ्न+द → ंद
    nasal_map = {
        "न्द": "ंद", "न्त": "ंत", "न्न": "न्न",  # keep n_n
        "म्ब": "ंब", "म्प": "ंप", "म्म": "म्म",  # keep m_m
        "ङ्क": "ंक", "ङ्ग": "ंग",
        "ञ्च": "ंच", "ञ्ज": "ंज",
        "ण्ट": "ंट", "ण्ड": "ंड",
    }
    for explicit, anusvara in nasal_map.items():
        text = text.replace(explicit, anusvara)

    # 3. Nukta canonicalization — explode then recompose to canonical form
    text = unicodedata.normalize("NFD", text)
    text = unicodedata.normalize("NFC", text)

    # 4. ZWJ / ZWNJ — strip from n-gram comparison (they're rendering hints,
    # not phonetic content). Keep in actual output text, but normalize for hash.
    text = text.replace("\u200d", "").replace("\u200c", "")

    return text


# ---- Hindi tokenisation ----------------------------------------------------

# Hindi word boundaries. Devanagari word characters + danda (।) as sentence
# boundary handled separately. Hyphen and apostrophe as in English.
_HINDI_WORD_RE = re.compile(r"[\u0900-\u097F]+(?:['\u0027-]+[\u0900-\u097F]+)*", re.UNICODE)


def tokenize_hindi(text: str) -> list[tuple[str, int]]:
    """
    Hindi tokenizer with character offsets.

    Production: substitute indic_nlp.tokenize.indic_tokenize.trivial_tokenize
    for better handling of Sanskrit-tatsama and compound words. The regex
    fallback below works for most literary prose.
    """
    text = normalize_hindi(text)
    return [(m.group(), m.start()) for m in _HINDI_WORD_RE.finditer(text)]


# ---- public api (mirror of English scanner) --------------------------------

@dataclass
class NgramHit:
    n: int
    text: str
    ncert_edition: str
    chunk_offset: int

@dataclass
class ScanResult:
    verdict: str
    hits: list[NgramHit]
    chunk_id: str
    audited_at: str
    notes: str = ""

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def scan_hindi_chunk(
    chunk_text: str,
    chunk_id: str,
    index_dir: Path,
    *,
    n_hard: int = 5,
    n_soft: int = 4,
    soft_window_chars: int = 200,
    soft_window_min_hits: int = 3,
) -> ScanResult:
    """Hindi-tuned n-gram scan."""
    tokens = tokenize_hindi(chunk_text)
    hits: list[NgramHit] = []

    hard_index = _load_bloom(index_dir / f"{n_hard}gram.json")
    for ngram, offset in _iter_ngrams(tokens, n_hard):
        h = _hash(ngram)
        if h in hard_index:
            hits.append(NgramHit(n=n_hard, text=ngram, ncert_edition=hard_index[h], chunk_offset=offset))

    if hits:
        return ScanResult(
            verdict="HARD_BLOCK",
            hits=hits,
            chunk_id=chunk_id,
            audited_at=_now_iso(),
            notes=f"Found {len(hits)} {n_hard}-gram exact match(es) (Hindi). Hard block.",
        )

    soft_index = _load_bloom(index_dir / f"{n_soft}gram.json")
    soft_hits: list[NgramHit] = []
    for ngram, offset in _iter_ngrams(tokens, n_soft):
        h = _hash(ngram)
        if h in soft_index:
            soft_hits.append(NgramHit(n=n_soft, text=ngram, ncert_edition=soft_index[h], chunk_offset=offset))

    clusters = _find_clusters(soft_hits, soft_window_chars, soft_window_min_hits)
    if clusters:
        return ScanResult(
            verdict="SOFT_WARN",
            hits=clusters,
            chunk_id=chunk_id,
            audited_at=_now_iso(),
            notes=f"Found {len(clusters)} {n_soft}-gram cluster(s). Soft warn.",
        )

    return ScanResult(verdict="PASS", hits=[], chunk_id=chunk_id, audited_at=_now_iso())


# ---- internals -------------------------------------------------------------

def _iter_ngrams(tokens: list[tuple[str, int]], n: int) -> Iterable[tuple[str, int]]:
    for i in range(len(tokens) - n + 1):
        ngram_str = " ".join(t[0] for t in tokens[i : i + n])
        yield ngram_str, tokens[i][1]


def _hash(ngram: str) -> str:
    return hashlib.sha256(ngram.encode("utf-8")).hexdigest()


def _load_bloom(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _find_clusters(hits, window_chars, min_hits):
    if len(hits) < min_hits:
        return []
    sorted_hits = sorted(hits, key=lambda h: h.chunk_offset)
    cluster_idx: set[int] = set()
    for i, h in enumerate(sorted_hits):
        end = h.chunk_offset + window_chars
        in_window = [j for j in range(i, len(sorted_hits)) if sorted_hits[j].chunk_offset <= end]
        if len(in_window) >= min_hits:
            cluster_idx.update(in_window)
    return [sorted_hits[i] for i in sorted(cluster_idx)]


def _now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


if __name__ == "__main__":
    import argparse, sys
    p = argparse.ArgumentParser(description="Scan a Hindi chunk against NCERT n-gram index.")
    p.add_argument("--chunk-file", required=True)
    p.add_argument("--index-dir", required=True)
    p.add_argument("--n-hard", type=int, default=5)
    p.add_argument("--n-soft", type=int, default=4)
    args = p.parse_args()

    text = Path(args.chunk_file).read_text(encoding="utf-8")
    result = scan_hindi_chunk(
        text,
        chunk_id=Path(args.chunk_file).stem,
        index_dir=Path(args.index_dir),
        n_hard=args.n_hard,
        n_soft=args.n_soft,
    )
    print(result.to_json())
    sys.exit(0 if result.verdict == "PASS" else 1 if result.verdict == "SOFT_WARN" else 2)
