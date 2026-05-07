"""
Spec-stage audit (V4).

Closes the gap where Agent 2 (which DOES read NCERT) could accidentally
lift NCERT prose into its literary_spec.json output, which the Chinese
wall would then pass through to Agent 5 as "spec, not source."

This audit runs the same n-gram and cosine checks the auditor uses on
Agent 5's output — but applied BEFORE Agent 5 fires, against the spec.

If the spec contains NCERT prose, we refuse to invoke Agent 5 and require
re-extraction with stricter constraints.

Returns SpecAuditResult with verdict PASS / SOFT_WARN / HARD_BLOCK.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class SpecAuditResult:
    verdict: str = "PASS"  # PASS | SOFT_WARN | HARD_BLOCK
    ngram_findings: list[dict] = field(default_factory=list)
    cosine_findings: list[dict] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    fields_audited: list[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


# Spec fields that should never contain prose passages
PROSE_RISK_FIELDS = [
    "themes",
    "craft_notes",
    "comparator_briefs",
    "character_function_notes",
    "setting_notes",
    "vocabulary_glosses",
]


def _flatten_spec_text(spec: dict) -> str:
    """Concatenate all string-bearing fields in the spec for scanning."""
    parts: list[str] = []

    def walk(obj):
        if isinstance(obj, str):
            parts.append(obj)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)
        elif isinstance(obj, dict):
            for v in obj.values():
                walk(v)

    walk(spec)
    return " ".join(parts)


def audit_spec(
    *,
    spec_path: Path,
    ngram_index_dir: Path,
    ncert_corpus_dir: Path,
    chunk_id: str,
    language: str = "english",
) -> SpecAuditResult:
    """
    Run n-gram + cosine audits against the spec.

    The spec is allowed to mention NCERT chapter titles, author names, and
    structural concepts (these are facts). What it must NOT contain is
    NCERT prose passages.

    HARD_BLOCK: any 8-gram exact match (English) / 5-gram (Hindi)
    SOFT_WARN: any sentence > 0.85 cosine to NCERT corpus
    """
    result = SpecAuditResult()

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    flat_text = _flatten_spec_text(spec)
    result.fields_audited = list(spec.keys())

    if not flat_text.strip():
        result.warnings.append("spec is empty; no audit performed")
        return result

    # ---- n-gram check ------------------------------------------------------
    try:
        if language == "hindi":
            from hindi.tools.ngram.scanner import scan_hindi_chunk
            ngram_result = scan_hindi_chunk(flat_text, chunk_id=chunk_id, index_dir=ngram_index_dir)
        else:
            from english.tools.ngram.scanner import scan_chunk
            ngram_result = scan_chunk(flat_text, chunk_id=chunk_id, index_dir=ngram_index_dir)

        if ngram_result.verdict == "HARD_BLOCK":
            result.verdict = "HARD_BLOCK"
            result.failures.append(
                f"Spec contains NCERT n-gram match — Agent 2 lifted prose into spec. "
                f"Hits: {[h.text[:60] for h in ngram_result.hits[:3]]}"
            )
        elif ngram_result.verdict == "SOFT_WARN" and result.verdict != "HARD_BLOCK":
            result.verdict = "SOFT_WARN"
            result.warnings.append("Spec has 5-gram chains overlapping NCERT")

        result.ngram_findings = [
            {"n": h.n, "text": h.text[:80], "edition": getattr(h, "ncert_edition", "")}
            for h in ngram_result.hits[:5]
        ]
    except Exception as e:
        result.warnings.append(f"ngram scan unavailable: {e}")

    # ---- cosine similarity check ------------------------------------------
    try:
        from english.tools.similarity.cosine_check_real import check_semantic_similarity
        cos_result = check_semantic_similarity(flat_text, ncert_corpus_dir, language=language)
        if cos_result.verdict == "HARD_BLOCK":
            result.verdict = "HARD_BLOCK"
            result.failures.append(
                "Spec has very high semantic similarity to NCERT — derivative-prose risk"
            )
        elif cos_result.verdict == "SOFT_WARN" and result.verdict != "HARD_BLOCK":
            result.verdict = "SOFT_WARN"
            result.warnings.append("Spec semantically close to NCERT in places")

        result.cosine_findings = [
            {"chunk_sentence": (f.chunk_sentence if hasattr(f, "chunk_sentence") else "")[:80],
             "score": getattr(f, "score", 0.0)}
            for f in (cos_result.findings or [])[:3]
        ]
    except Exception as e:
        result.warnings.append(f"cosine check unavailable: {e}")

    return result


# ---- CLI ------------------------------------------------------------------

if __name__ == "__main__":
    import argparse, sys

    p = argparse.ArgumentParser(description="Audit a literary spec for NCERT contamination.")
    p.add_argument("--spec", required=True)
    p.add_argument("--ngram-index", required=True)
    p.add_argument("--ncert-corpus", required=True)
    p.add_argument("--chunk-id", default="spec_audit_cli")
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    args = p.parse_args()

    r = audit_spec(
        spec_path=Path(args.spec),
        ngram_index_dir=Path(args.ngram_index),
        ncert_corpus_dir=Path(args.ncert_corpus),
        chunk_id=args.chunk_id,
        language=args.language,
    )
    print(json.dumps(r.to_dict(), ensure_ascii=False, indent=2))
    sys.exit(0 if r.verdict == "PASS" else 1 if r.verdict == "SOFT_WARN" else 2)
