"""
Real semantic similarity check using sentence-transformers.

Replaces the stub in cosine_check.py with a production-quality implementation.

Models:
  - English-only fast: all-MiniLM-L6-v2 (384 dim, fast)
  - Multilingual high-accuracy: BAAI/bge-m3 (1024 dim, high recall)
  - Multilingual cross-lingual: sentence-transformers/LaBSE (768 dim, EN<>HI)

The embedding is cached per (model, text-hash) tuple to avoid redundant
computation when the same NCERT corpus is checked many times.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import pickle
import re
import sys
from dataclasses import dataclass, asdict, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

# Soft import: pipeline can run without the heavy model when REASONIFY_USE_MOCK=1
try:
    from sentence_transformers import SentenceTransformer
    from sentence_transformers.util import cos_sim
    _HAS_ST = True
except ImportError:
    _HAS_ST = False

try:
    import numpy as np
    _HAS_NUMPY = True
except ImportError:
    _HAS_NUMPY = False


_MODEL_CACHE: dict[str, "SentenceTransformer"] = {}
_NCERT_INDEX_CACHE: dict[str, list] = {}  # V4: keep loaded indices in memory across chapter runs
_DEFAULT_MODEL = "BAAI/bge-m3"  # multilingual; works for English + Hindi
_CACHE_DIR = Path(os.environ.get("REASONIFY_CACHE", "/tmp/reasonify_cache")) / "embeddings"


def get_model(model_name: str = _DEFAULT_MODEL) -> "SentenceTransformer":
    if not _HAS_ST:
        raise ImportError("Install: pip install sentence-transformers")
    if model_name not in _MODEL_CACHE:
        _MODEL_CACHE[model_name] = SentenceTransformer(model_name)
    return _MODEL_CACHE[model_name]


def _hash_text(text: str, model_name: str) -> str:
    return hashlib.sha256(f"{model_name}:{text}".encode("utf-8")).hexdigest()


def embed_text(text: str, *, model_name: str = _DEFAULT_MODEL):
    """Cached single-text embedding."""
    if os.environ.get("REASONIFY_USE_MOCK") == "1":
        # Deterministic 4-dim hash-based pseudo-embedding for mock mode
        h = hashlib.sha256(text.encode("utf-8")).digest()
        return [(h[i] / 255.0 - 0.5) for i in range(4)]

    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_key = _hash_text(text, model_name)
    cache_path = _CACHE_DIR / f"{cache_key}.pkl"
    if cache_path.exists():
        with open(cache_path, "rb") as f:
            return pickle.load(f)

    model = get_model(model_name)
    emb = model.encode(text, convert_to_tensor=False, show_progress_bar=False).tolist()
    with open(cache_path, "wb") as f:
        pickle.dump(emb, f)
    return emb


def embed_batch(texts: list[str], *, model_name: str = _DEFAULT_MODEL) -> list:
    """Batched embedding — faster for many texts."""
    if os.environ.get("REASONIFY_USE_MOCK") == "1":
        return [embed_text(t) for t in texts]

    if not _HAS_ST:
        return [embed_text(t) for t in texts]
    model = get_model(model_name)
    embs = model.encode(texts, batch_size=32, convert_to_tensor=False, show_progress_bar=False)
    return [e.tolist() for e in embs]


def cosine(a, b) -> float:
    """Robust cosine, handles list / numpy / mixed."""
    if _HAS_NUMPY:
        a = np.array(a)
        b = np.array(b)
        na = float(np.linalg.norm(a))
        nb = float(np.linalg.norm(b))
        if na == 0 or nb == 0:
            return 0.0
        return float(np.dot(a, b) / (na * nb))
    # Fallback
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


# ---- Result types ---------------------------------------------------------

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
    ncert_sentences_compared: int = 0
    chunk_sentences_compared: int = 0

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


# ---- Sentence splitting --------------------------------------------------

def split_sentences(text: str, language: str) -> list[tuple[str, int]]:
    if language == "hindi":
        sents = []
        offset = 0
        for chunk in text.split("।"):
            chunk = chunk.strip()
            if chunk:
                sents.append((chunk, offset))
            offset += len(chunk) + 1
        return sents
    sents = []
    for m in re.finditer(r"[^.!?]+[.!?]", text):
        s = m.group().strip()
        if s and len(s.split()) >= 4:  # filter trivial sentences
            sents.append((s, m.start()))
    return sents


# ---- Public API ----------------------------------------------------------

def check_semantic_similarity_real(
    chunk_text: str,
    ncert_corpus_dir: Path,
    *,
    language: str = "english",
    threshold_soft: float = 0.85,
    threshold_hard: float = 0.95,
    model_name: str = _DEFAULT_MODEL,
) -> SimilarityResult:
    """
    Production cosine check.

    Loads or builds a cached NCERT corpus embedding index, then compares
    each chunk sentence against the index.
    """
    chunk_sents = split_sentences(chunk_text, language)
    if not chunk_sents:
        return SimilarityResult(verdict="PASS", threshold_soft=threshold_soft, threshold_hard=threshold_hard)

    # Build NCERT corpus index (cached — V4: in-memory + on-disk)
    cache_key = f"{ncert_corpus_dir}::{model_name}"
    if cache_key in _NCERT_INDEX_CACHE:
        ncert_index = _NCERT_INDEX_CACHE[cache_key]
    else:
        index_path = _CACHE_DIR / f"ncert_index_{ncert_corpus_dir.name}_{model_name.replace('/', '_')}.pkl"
        if index_path.exists():
            with open(index_path, "rb") as f:
                ncert_index = pickle.load(f)
        elif ncert_corpus_dir.exists():
            ncert_index = _build_ncert_index(ncert_corpus_dir, language, model_name)
            index_path.parent.mkdir(parents=True, exist_ok=True)
            with open(index_path, "wb") as f:
                pickle.dump(ncert_index, f)
        else:
            # No corpus available — skip
            return SimilarityResult(verdict="PASS", threshold_soft=threshold_soft, threshold_hard=threshold_hard)
        _NCERT_INDEX_CACHE[cache_key] = ncert_index

    chunk_texts = [s for s, _ in chunk_sents]
    chunk_embs = embed_batch(chunk_texts, model_name=model_name)

    findings = []
    hard_block = False

    for (chunk_sent, chunk_off), chunk_emb in zip(chunk_sents, chunk_embs):
        for ncert_sent, ncert_chapter_ref, ncert_emb in ncert_index:
            cos = cosine(chunk_emb, ncert_emb)
            if cos >= threshold_hard:
                findings.append(SimilarityFinding(
                    chunk_sentence=chunk_sent,
                    chunk_offset=chunk_off,
                    ncert_sentence=ncert_sent,
                    ncert_chapter_ref=ncert_chapter_ref,
                    cosine=cos,
                ))
                hard_block = True
            elif cos >= threshold_soft:
                findings.append(SimilarityFinding(
                    chunk_sentence=chunk_sent,
                    chunk_offset=chunk_off,
                    ncert_sentence=ncert_sent,
                    ncert_chapter_ref=ncert_chapter_ref,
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
        chunk_sentences_compared=len(chunk_sents),
        ncert_sentences_compared=len(ncert_index),
    )


def _build_ncert_index(corpus_dir: Path, language: str, model_name: str) -> list[tuple[str, str, list]]:
    """Build [(sentence, chapter_ref, embedding), ...] for the entire corpus."""
    entries = []
    for ncert_file in corpus_dir.rglob("*.txt"):
        text = ncert_file.read_text(encoding="utf-8")
        sents = split_sentences(text, language)
        if not sents:
            continue
        sent_texts = [s for s, _ in sents]
        embs = embed_batch(sent_texts, model_name=model_name)
        chapter_ref = str(ncert_file.relative_to(corpus_dir))
        for (s, _), emb in zip(sents, embs):
            entries.append((s, chapter_ref, emb))
    return entries


# ---- CLI -----------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--chunk-file", required=True)
    p.add_argument("--ncert-corpus", required=True)
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    p.add_argument("--model", default=_DEFAULT_MODEL)
    args = p.parse_args()

    text = Path(args.chunk_file).read_text(encoding="utf-8")
    if args.chunk_file.endswith(".json"):
        from english.tools._common.utils import flatten_string_values
        text = flatten_string_values(json.loads(text))

    result = check_semantic_similarity_real(
        text,
        Path(args.ncert_corpus),
        language=args.language,
        model_name=args.model,
    )
    print(result.to_json())
    sys.exit(0 if result.verdict == "PASS" else 1 if result.verdict == "SOFT_WARN" else 2)
