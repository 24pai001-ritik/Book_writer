"""
Run-index builder.

After every successful chapter pipeline run, this writes an index.json that
lists every output artifact in the run directory, with hashes and schema
references. Editors, downstream consumers, and counsel auditors all read
this single file to understand what's in the run.

Schema: run-index-1.0
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


# Map of artifact → (filename, optional[schema])
EXPECTED_ARTIFACTS = [
    ("chapter_draft", "chapter_draft.json", "prose-chunk-1.0"),
    ("singularity_chunk", "singularity_chunk.json", "singularity-chunk-2.0"),
    ("question_bank", "question_bank.json", "question-instances-1.0"),
    ("light_chunk", "light_chunk.json", "light-chunk-1.0"),
    ("comprehension_passages", "comprehension_passages.json", "comprehension-passages-1.0"),
    ("ncert_book_mapping", "ncert_book_mapping.json", "ncert-book-mapping-1.0"),
    ("audit_report", "audit_report.json", "audit-report-1.0"),
    ("provenance_dossier", "provenance_dossier.json", "provenance-dossier-1.0"),
    ("review_signoff_template", "review_signoff_template.json", "review-signoff-template-1.0"),
    ("chapter_meta", "chapter_meta.json", None),
    ("literary_spec", "literary_spec.json", "lit-spec-1.0"),
    ("pipeline_status", "pipeline_status.json", None),
    ("wall_check_pre", "wall_check_pre.json", None),
    ("wall_check_post", "wall_check_post.json", None),
]

# Variable-count artifacts (delta chunks)
DELTA_PATTERN = "delta_*.json"


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def build_run_index(
    *,
    run_dir: Path,
    chunk_id: str,
    grade: int,
    textbook: str,
    chapter_id: str,
    language: str,
    mode: str,
    ncert_edition: str = "unspecified",
) -> Path:
    """Walk run_dir, list everything, write index.json."""

    artifacts = []

    for name, fname, schema in EXPECTED_ARTIFACTS:
        p = run_dir / fname
        if p.exists():
            artifacts.append({
                "name": name,
                "path": fname,
                "schema": schema,
                "size_bytes": p.stat().st_size,
                "sha256": file_sha256(p),
                "present": True,
            })
        else:
            artifacts.append({
                "name": name,
                "path": fname,
                "schema": schema,
                "present": False,
            })

    # Variable-count: delta chunks
    delta_dir = run_dir / "delta_chunks"
    deltas = []
    if delta_dir.exists() and delta_dir.is_dir():
        for p in sorted(delta_dir.glob(DELTA_PATTERN)):
            deltas.append({
                "path": f"delta_chunks/{p.name}",
                "schema": "delta-chunk-1.0",
                "size_bytes": p.stat().st_size,
                "sha256": file_sha256(p),
            })

    index = {
        "schema": "run-index-1.0",
        "run_metadata": {
            "chunk_id": chunk_id,
            "grade": grade,
            "textbook": textbook,
            "chapter_id": chapter_id,
            "language": language,
            "mode": mode,
            "ncert_edition": ncert_edition,
            "indexed_at": datetime.now(timezone.utc).isoformat(),
        },
        "artifacts": artifacts,
        "delta_chunks": deltas,
        "summary": {
            "expected_count": len(EXPECTED_ARTIFACTS),
            "present_count": sum(1 for a in artifacts if a.get("present")),
            "missing_artifacts": [a["name"] for a in artifacts if not a.get("present")],
            "delta_chunks_count": len(deltas),
        },
    }

    out = run_dir / "index.json"
    out.write_text(
        json.dumps(index, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return out


# ---- CLI ------------------------------------------------------------------

if __name__ == "__main__":
    import argparse, sys

    p = argparse.ArgumentParser(description="Build run-index for a chapter run.")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--chunk-id", required=True)
    p.add_argument("--grade", type=int, required=True)
    p.add_argument("--textbook", required=True)
    p.add_argument("--chapter-id", required=True)
    p.add_argument("--language", required=True, choices=["english", "hindi"])
    p.add_argument("--mode", required=True)
    p.add_argument("--ncert-edition", default="unspecified")
    args = p.parse_args()

    out = build_run_index(
        run_dir=Path(args.run_dir),
        chunk_id=args.chunk_id,
        grade=args.grade,
        textbook=args.textbook,
        chapter_id=args.chapter_id,
        language=args.language,
        mode=args.mode,
        ncert_edition=args.ncert_edition,
    )
    print(f"Wrote: {out}")
    sys.exit(0)
