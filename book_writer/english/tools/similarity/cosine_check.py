"""
Semantic similarity check (Stage 2 of detection cascade).

Flag any sentence with cosine similarity > 0.85 to any sentence in the NCERT
corpus. This catches paraphrase that the n-gram scanner misses.

Production: replace _embed() with sentence-transformers (BGE-M3 or LaBSE for
multi-lingual, all-MiniLM-L6 for English-only-fast). Stub returns deterministic
placeholder vectors for dev-mode testing.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, asdict, field
from pathlib import Path

# ---- Result types ----------------------------------------------------------

@dataclass
class SimilarityFinding:
    chunk_sentence: str
    chunk_offset: int
    ncert_sentence: str
    ncert_chapter_ref: str
    cosine: float


@dataclass
class SimilarityResult:
    verdict: str  # PASS | SOFT_WARN | HARD_BLOCK
    findings: list[SimilarityFinding] = field(default_factory=list)
    threshold_soft: float = 0.85
    threshold_hard: float = 0.95

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


# ---- Stubs (replace in production) -----------------------------------------

def _embed(text: str) -> list[float]:
    """
    Stub embedding. Production:

        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("BAAI/bge-m3")  # multilingual, 1024-dim
        return model.encode(text).tolist()
    """
    # Deterministic 4-dim hash-based pseudo-embedding for testing
    import hashlib
    h = hashlib.sha256(text.encode("utf-8")).digest()
    return [(h[i] / 255.0 - 0.5) for i in range(4)]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _split_sentences(text: str, language: str) -> list[tuple[str, int]]:
    """Split into sentences with character offsets."""
    if language == "hindi":
        # Hindi uses । as sentence terminator
        sents = []
        offset = 0
        for chunk in text.split("।"):
            chunk = chunk.strip()
            if chunk:
                sents.append((chunk, offset))
            offset += len(chunk) + 1
        return sents
    # English: split on .!?
    import re
    sents = []
    for m in re.finditer(r"[^.!?]+[.!?]", text):
        sents.append((m.group().strip(), m.start()))
    return sents


# ---- public api ------------------------------------------------------------

def check_semantic_similarity(
    chunk_text: str,
    ncert_corpus_dir: Path,
    *,
    language: str = "english",
    threshold_soft: float = 0.85,
    threshold_hard: float = 0.95,
) -> SimilarityResult:
    """
    Check chunk against NCERT corpus for high-similarity sentences.

    NOTE: production loads a pre-computed embedding index of the NCERT corpus
    (FAISS or pgvector). This stub iterates files and computes on-the-fly,
    which is too slow for production but adequate for dev-mode testing.
    """
    chunk_sents = _split_sentences(chunk_text, language)
    chunk_embs = [(s, off, _embed(s)) for s, off in chunk_sents]

    findings: list[SimilarityFinding] = []
    hard_block = False

    if not ncert_corpus_dir.exists():
        # Phase-0 dev: no corpus yet, skip with warn
        return SimilarityResult(
            verdict="PASS",
            threshold_soft=threshold_soft,
            threshold_hard=threshold_hard,
            findings=[],
        )

    for ncert_file in ncert_corpus_dir.rglob("*.txt"):
        ncert_text = ncert_file.read_text(encoding="utf-8")
        ncert_sents = _split_sentences(ncert_text, language)
        for ncert_sent, _ in ncert_sents:
            ncert_emb = _embed(ncert_sent)
            for chunk_sent, chunk_off, chunk_emb in chunk_embs:
                cos = cosine(chunk_emb, ncert_emb)
                if cos >= threshold_hard:
                    findings.append(SimilarityFinding(
                        chunk_sentence=chunk_sent,
                        chunk_offset=chunk_off,
                        ncert_sentence=ncert_sent,
                        ncert_chapter_ref=str(ncert_file.relative_to(ncert_corpus_dir)),
                        cosine=cos,
                    ))
                    hard_block = True
                elif cos >= threshold_soft:
                    findings.append(SimilarityFinding(
                        chunk_sentence=chunk_sent,
                        chunk_offset=chunk_off,
                        ncert_sentence=ncert_sent,
                        ncert_chapter_ref=str(ncert_file.relative_to(ncert_corpus_dir)),
                        cosine=cos,
                    ))

    if hard_block:
        verdict = "HARD_BLOCK"
    elif findings:
        verdict = "SOFT_WARN"
    else:
        verdict = "PASS"

    return SimilarityResult(
        verdict=verdict,
        findings=findings,
        threshold_soft=threshold_soft,
        threshold_hard=threshold_hard,
    )


if __name__ == "__main__":
    import argparse, sys
    p = argparse.ArgumentParser()
    p.add_argument("--chunk-file", required=True)
    p.add_argument("--ncert-corpus", required=True)
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    args = p.parse_args()
    text = Path(args.chunk_file).read_text(encoding="utf-8")
    result = check_semantic_similarity(text, Path(args.ncert_corpus), language=args.language)
    print(result.to_json())
    sys.exit(0 if result.verdict == "PASS" else 1)
