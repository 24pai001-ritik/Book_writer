"""
Build the air-gapped NCERT Hindi n-gram index.

Uses Hindi normalization (NFC + anusvara + nukta + ZWJ/ZWNJ) BEFORE n-gram
generation. Without this step, the same string encoded two ways evades the
scanner.

Output (Hindi-tuned):
  index_dir/
    5gram.json   — hard-block hashes
    4gram.json   — soft-warn hashes
    manifest.json
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Reuse Hindi tokenizer + normalizer from scanner
sys.path.insert(0, str(Path(__file__).parent))
from scanner import normalize_hindi, tokenize_hindi, _hash  # noqa: E402

# Reuse English builder as a base for the manifest pattern
sys.path.insert(0, str(Path(__file__).parents[3]))


def build_hindi_index(
    corpus_dir: Path,
    out_dir: Path,
    *,
    n_sizes: tuple[int, int] = (5, 4),
    edition_pattern: str = "*",
) -> None:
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
            text = normalize_hindi(text)
            tokens = [t[0] for t in tokenize_hindi(text)]
            total_token_count += len(tokens)
            for n in n_sizes:
                for i in range(len(tokens) - n + 1):
                    ngram = " ".join(tokens[i : i + n])
                    h = _hash(ngram)
                    indices[n][h] = edition_tag

    for n, idx in indices.items():
        out_path = out_dir / f"{n}gram.json"
        out_path.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")

    manifest = {
        "schema": "ngram-index-1.0",
        "language": "hindi",
        "built_at": datetime.now(timezone.utc).isoformat(),
        "corpus_dir": str(corpus_dir),
        "n_sizes": list(n_sizes),
        "chapter_count": chapter_count,
        "total_token_count": total_token_count,
        "preprocessing": ["NFC", "anusvara_canonicalize", "nukta_canonicalize", "ZWJ_ZWNJ_strip"],
        "editions": [d.name for d in sorted(corpus_dir.glob(edition_pattern)) if d.is_dir()],
        "index_byte_count": {n: (out_dir / f"{n}gram.json").stat().st_size for n in n_sizes},
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Built {chapter_count} Hindi chapters across {len(manifest['editions'])} editions.")
    for n in n_sizes:
        print(f"  {n}-gram index: {len(indices[n]):,} unique hashes")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Build NCERT Hindi n-gram index.")
    p.add_argument("--corpus-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--n-hard", type=int, default=5)
    p.add_argument("--n-soft", type=int, default=4)
    args = p.parse_args()

    build_hindi_index(
        Path(args.corpus_dir),
        Path(args.out_dir),
        n_sizes=(args.n_hard, args.n_soft),
    )
