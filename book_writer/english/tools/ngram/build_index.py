"""
Build the air-gapped NCERT n-gram index for a given language.

Inputs: NCERT corpus directory containing per-edition subdirectories, each
with the edition's chapter texts (extracted via Agent 1 ingestion).

Output: index_dir/ containing
  - 8gram.json (English) or 5gram.json (Hindi)  — hash → edition
  - 5gram.json (English) or 4gram.json (Hindi)  — hash → edition
  - manifest.json — build provenance

CRITICAL: the index stores HASHES ONLY, never source text. The index file
itself must not be a derivative store of NCERT material.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

# Same tokenizer as scanner.py — must match for hash consistency.
_WORD_RE = re.compile(r"[\w'-]+", re.UNICODE)


def tokenize(text: str) -> list[str]:
    return [m.group().lower() for m in _WORD_RE.finditer(text)]


def hash_ngram(ngram: str) -> str:
    return hashlib.sha256(ngram.encode("utf-8")).hexdigest()


def build_index(
    corpus_dir: Path,
    out_dir: Path,
    *,
    n_sizes: tuple[int, int] = (8, 5),
    edition_pattern: str = "*",
) -> None:
    """
    Walk corpus_dir/<edition>/<chapter>.txt files and emit hash maps.

    edition is the directory name (e.g., 'NCF-SE-2023-rev1', 'Poorvi-2025').
    """
    out_dir.mkdir(parents=True, exist_ok=True)

    indices: dict[int, dict[str, str]] = {n: {} for n in n_sizes}
    chapter_count = 0
    total_token_count = 0

    for edition_dir in sorted(corpus_dir.glob(edition_pattern)):
        if not edition_dir.is_dir():
            continue
        edition_tag = edition_dir.name
        for chapter_path in sorted(edition_dir.glob("*.txt")):
            chapter_count += 1
            text = chapter_path.read_text(encoding="utf-8")
            tokens = tokenize(text)
            total_token_count += len(tokens)
            for n in n_sizes:
                for i in range(len(tokens) - n + 1):
                    ngram = " ".join(tokens[i : i + n])
                    h = hash_ngram(ngram)
                    # Last-edition-wins is fine; we only care that SOME edition has it
                    indices[n][h] = edition_tag

    # Write hash → edition maps
    for n, idx in indices.items():
        out_path = out_dir / f"{n}gram.json"
        out_path.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")

    # V4: also build Bloom filters when pybloom-live is available
    bloom_built: dict[int, bool] = {}
    try:
        from pybloom_live import ScalableBloomFilter
        for n, idx in indices.items():
            bloom_path = out_dir / f"{n}gram.bloom"
            sbf = ScalableBloomFilter(
                initial_capacity=max(10_000, len(idx) * 2),
                error_rate=0.001,
                mode=ScalableBloomFilter.SMALL_SET_GROWTH,
            )
            for hex_hash in idx:
                sbf.add(bytes.fromhex(hex_hash))
            with open(bloom_path, "wb") as f:
                sbf.tofile(f)
            bloom_built[n] = True
    except ImportError:
        pass  # JSON-only fallback works for indices up to ~5M entries

    # Manifest
    manifest = {
        "schema": "ngram-index-1.0",
        "language": "english",  # override per language
        "built_at": datetime.now(timezone.utc).isoformat(),
        "corpus_dir": str(corpus_dir),
        "n_sizes": list(n_sizes),
        "chapter_count": chapter_count,
        "total_token_count": total_token_count,
        "editions": [d.name for d in sorted(corpus_dir.glob(edition_pattern)) if d.is_dir()],
        "index_byte_count": {n: (out_dir / f"{n}gram.json").stat().st_size for n in n_sizes},
        "bloom_filters_built": bloom_built,
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Built {chapter_count} chapters across {len(manifest['editions'])} editions.")
    for n in n_sizes:
        print(f"  {n}-gram index: {len(indices[n]):,} unique hashes")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Build NCERT n-gram index.")
    p.add_argument("--corpus-dir", required=True, help="NCERT corpus directory")
    p.add_argument("--out-dir", required=True, help="Output index directory")
    p.add_argument("--n-hard", type=int, default=8, help="Hard-block n-gram size")
    p.add_argument("--n-soft", type=int, default=5, help="Soft-warn n-gram size")
    args = p.parse_args()

    build_index(
        Path(args.corpus_dir),
        Path(args.out_dir),
        n_sizes=(args.n_hard, args.n_soft),
    )
