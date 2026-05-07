"""
Hindi semantic similarity check.

Wraps the English implementation with language='hindi' for proper sentence
splitting (। as terminator) and Hindi-aware preprocessing.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3]))

from english.tools.similarity.cosine_check import (  # noqa: E402, F401
    SimilarityResult,
    SimilarityFinding,
    check_semantic_similarity as _check_english,
)


def check_semantic_similarity_hindi(
    chunk_text: str,
    ncert_corpus_dir: Path,
    *,
    threshold_soft: float = 0.85,
    threshold_hard: float = 0.95,
) -> SimilarityResult:
    return _check_english(
        chunk_text,
        ncert_corpus_dir,
        language="hindi",
        threshold_soft=threshold_soft,
        threshold_hard=threshold_hard,
    )


if __name__ == "__main__":
    import argparse, json, sys
    p = argparse.ArgumentParser()
    p.add_argument("--chunk-file", required=True)
    p.add_argument("--ncert-corpus", required=True)
    args = p.parse_args()
    text = Path(args.chunk_file).read_text(encoding="utf-8")
    result = check_semantic_similarity_hindi(text, Path(args.ncert_corpus))
    print(result.to_json())
    sys.exit(0 if result.verdict == "PASS" else 1)
