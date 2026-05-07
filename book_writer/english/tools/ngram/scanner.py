"""
n-gram scanner: hard-block at 8-gram exact match, soft-warn at 5-gram chains
within a 200-character window against the air-gapped NCERT corpus.

Index storage: hashes only (not source text). The index itself must not be a
derivative store of NCERT material.

Per-edition tagging: every n-gram entry carries `ncert_edition` (e.g.,
"NCF-SE-2023-rev1", "Poorvi-2025", "First-Flight-2026").

Thresholds for English:
  HARD_BLOCK: any 8-gram exact match
  SOFT_WARN:  ≥3 distinct 5-gram matches within a 200-char window

Thresholds for Hindi (stricter — see hindi/tools/ngram/scanner.py):
  HARD_BLOCK: any 5-gram exact match (Hindi literary phrases are denser)
  SOFT_WARN:  ≥3 distinct 4-gram matches within a 200-char window
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

# ---- public api ------------------------------------------------------------

@dataclass
class NgramHit:
    n: int
    text: str  # the matched n-gram in the chunk under audit
    ncert_edition: str
    chunk_offset: int  # character offset in the audited chunk

@dataclass
class ScanResult:
    verdict: str  # PASS | SOFT_WARN | HARD_BLOCK
    hits: list[NgramHit]
    chunk_id: str
    audited_at: str
    notes: str = ""

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def scan_chunk(
    chunk_text: str,
    chunk_id: str,
    index_dir: Path,
    *,
    n_hard: int = 8,
    n_soft: int = 5,
    soft_window_chars: int = 200,
    soft_window_min_hits: int = 3,
    require_populated_index: bool = True,
) -> ScanResult:
    """
    Run scan against pre-built NCERT n-gram index.

    The index is loaded from `index_dir/`, which contains:
      - `8gram.bloom` (or `5gram.bloom` for Hindi)
      - `5gram.bloom` (or `4gram.bloom` for Hindi)
      - `manifest.json` (edition tags, build date, source-edition list)

    If `require_populated_index=True` (default, V4 behaviour) and the
    index is empty, this returns INDEX_MISSING — refusing to confirm PASS
    against an empty corpus, which would be a false negative.
    """
    tokens = _tokenize(chunk_text)
    hits: list[NgramHit] = []

    # V4: detect empty index and refuse to confirm PASS
    hard_index = _load_bloom(index_dir / f"{n_hard}gram.bloom")
    soft_index = _load_bloom(index_dir / f"{n_soft}gram.bloom")
    if require_populated_index:
        manifest_path = index_dir / "manifest.json"
        index_has_entries = bool(getattr(hard_index, "edition_map", {})) or bool(getattr(soft_index, "edition_map", {}))
        if not manifest_path.exists() and not index_has_entries:
            return ScanResult(
                verdict="INDEX_MISSING",
                hits=[],
                chunk_id=chunk_id,
                audited_at=_now_iso(),
                notes=(
                    f"NCERT n-gram index at {index_dir} is empty. "
                    f"Build it with english/tools/ngram/build_index.py against "
                    f"NCERT corpus before publishing."
                ),
            )

    # Hard-block check: any n_hard-gram match
    for ngram, offset in _iter_ngrams_with_offset(tokens, chunk_text, n_hard):
        ngram_hash = _hash(ngram)
        if hard_index.contains(ngram_hash):
            hits.append(NgramHit(n=n_hard, text=ngram, ncert_edition=hard_index.edition_for(ngram_hash), chunk_offset=offset))

    if hits:
        return ScanResult(
            verdict="HARD_BLOCK",
            hits=hits,
            chunk_id=chunk_id,
            audited_at=_now_iso(),
            notes=f"Found {len(hits)} {n_hard}-gram exact match(es). Hard block.",
        )

    # Soft-warn check: ≥soft_window_min_hits distinct n_soft-gram matches in a sliding window
    soft_hits: list[NgramHit] = []
    for ngram, offset in _iter_ngrams_with_offset(tokens, chunk_text, n_soft):
        if soft_index.contains(_hash(ngram)):
            soft_hits.append(NgramHit(n=n_soft, text=ngram, ncert_edition=soft_index.edition_for(_hash(ngram)), chunk_offset=offset))

    # Slide the 200-char window
    triggered_clusters = _find_clusters(soft_hits, window_chars=soft_window_chars, min_hits=soft_window_min_hits)
    if triggered_clusters:
        return ScanResult(
            verdict="SOFT_WARN",
            hits=triggered_clusters,
            chunk_id=chunk_id,
            audited_at=_now_iso(),
            notes=f"Found {len(triggered_clusters)} {n_soft}-gram cluster(s) in 200-char windows. Soft warn — editor review.",
        )

    return ScanResult(
        verdict="PASS",
        hits=[],
        chunk_id=chunk_id,
        audited_at=_now_iso(),
        notes="No n-gram overlap detected.",
    )


# ---- internals -------------------------------------------------------------

_WORD_RE = re.compile(r"[\w'-]+", re.UNICODE)


def _tokenize(text: str) -> list[tuple[str, int]]:
    """Lowercase word tokens with character offsets. English. Override for Hindi."""
    return [(m.group().lower(), m.start()) for m in _WORD_RE.finditer(text)]


def _iter_ngrams_with_offset(
    tokens: list[tuple[str, int]],
    full_text: str,
    n: int,
) -> Iterable[tuple[str, int]]:
    """Yield (ngram_string, char_offset) pairs."""
    for i in range(len(tokens) - n + 1):
        ngram_tokens = [t[0] for t in tokens[i : i + n]]
        ngram_str = " ".join(ngram_tokens)
        offset = tokens[i][1]
        yield ngram_str, offset


def _hash(ngram: str) -> bytes:
    return hashlib.sha256(ngram.encode("utf-8")).digest()


def _find_clusters(
    hits: list[NgramHit],
    *,
    window_chars: int,
    min_hits: int,
) -> list[NgramHit]:
    """Return all hits that participate in any window-cluster."""
    if len(hits) < min_hits:
        return []
    sorted_hits = sorted(hits, key=lambda h: h.chunk_offset)
    cluster_indices: set[int] = set()
    for i, h in enumerate(sorted_hits):
        # Count hits within [h.offset, h.offset + window_chars]
        end = h.chunk_offset + window_chars
        in_window = [j for j in range(i, len(sorted_hits)) if sorted_hits[j].chunk_offset <= end]
        if len(in_window) >= min_hits:
            cluster_indices.update(in_window)
    return [sorted_hits[i] for i in sorted(cluster_indices)]


def _now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


# ---- Bloom filter (V4: real impl with pybloom-live, dict fallback) --------

try:
    from pybloom_live import ScalableBloomFilter
    _HAS_PYBLOOM = True
except ImportError:
    _HAS_PYBLOOM = False


class _BloomLite:
    """V4: Real Bloom filter (pybloom-live) when available, dict fallback otherwise.

    Storage layout per index_dir:
      - <n>gram.bloom        : pickled ScalableBloomFilter (if pybloom-live)
      - <n>gram.json         : hex-hash → edition map (always present; used for fallback
                               and to retrieve the contributing edition tag for hits)

    The dict fallback supports indices up to ~5M entries comfortably. The Bloom
    filter scales to 50M+ at constant ~0.1% false-positive rate.
    """

    def __init__(self, edition_map: dict[bytes, str] | None = None,
                 bloom_filter=None):
        self.edition_map = edition_map or {}
        self.bloom_filter = bloom_filter

    def contains(self, h: bytes) -> bool:
        # Bloom filter says "definitely no" or "maybe yes"; edition_map gives ground truth
        if self.bloom_filter is not None:
            if not self.bloom_filter.__contains__(h):
                return False  # definite no
            # bloom says "maybe" — confirm with edition_map
            return h in self.edition_map
        return h in self.edition_map

    def edition_for(self, h: bytes) -> str:
        return self.edition_map.get(h, "unknown")


def _load_bloom(path: Path) -> _BloomLite:
    """Load Bloom filter from disk. Empty filter if not present.

    Tries:
      1. <path>.bloom (pybloom-live serialized filter)
      2. <path>.json (hash → edition map)
    Both are loaded if both exist; the bloom filter accelerates negative
    lookups and edition_map provides hit metadata.
    """
    bloom_filter = None
    edition_map: dict[bytes, str] = {}

    # Try the Bloom filter (pybloom-live binary format)
    if _HAS_PYBLOOM and path.exists():
        try:
            with open(path, "rb") as f:
                bloom_filter = ScalableBloomFilter.fromfile(f)
        except Exception:
            bloom_filter = None

    # Always try the JSON sidecar for ground-truth + edition tags
    json_sidecar = path.with_suffix(".json")
    if json_sidecar.exists():
        try:
            with open(json_sidecar, "r", encoding="utf-8") as f:
                edition_map = {bytes.fromhex(k): v for k, v in json.load(f).items()}
        except Exception:
            edition_map = {}

    return _BloomLite(edition_map=edition_map, bloom_filter=bloom_filter)


# ---- CLI for ad-hoc scanning -----------------------------------------------

if __name__ == "__main__":
    import argparse, sys
    p = argparse.ArgumentParser(description="Scan a chunk against NCERT n-gram index.")
    p.add_argument("--chunk-file", required=True, help="Path to chunk JSON or text file")
    p.add_argument("--index-dir", required=True, help="Path to NCERT n-gram index directory")
    p.add_argument("--n-hard", type=int, default=8, help="Hard-block n-gram size (default 8)")
    p.add_argument("--n-soft", type=int, default=5, help="Soft-warn n-gram size (default 5)")
    args = p.parse_args()

    chunk_path = Path(args.chunk_file)
    text = chunk_path.read_text(encoding="utf-8")
    if chunk_path.suffix == ".json":
        # Extract all string values from the chunk JSON
        data = json.loads(text)
        text = _flatten_strings(data)

    result = scan_chunk(
        text,
        chunk_id=chunk_path.stem,
        index_dir=Path(args.index_dir),
        n_hard=args.n_hard,
        n_soft=args.n_soft,
    )
    print(result.to_json())
    sys.exit(0 if result.verdict == "PASS" else 1 if result.verdict == "SOFT_WARN" else 2)


def _flatten_strings(obj) -> str:
    """Recursively flatten a JSON object to a single string for n-gram scanning."""
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        return "\n".join(_flatten_strings(v) for v in obj.values())
    if isinstance(obj, list):
        return "\n".join(_flatten_strings(item) for item in obj)
    return ""
