"""
Review signoff template generator — deterministic, no LLM call.

Produces a pre-filled review_signoff_template.json that an editor opens
in the review UI. The template carries:

  - Per-section status (one entry per top-level chunk section)
  - Pre-flagged sections that the auditor marked BORDERLINE
  - Empty reviewer-signature fields (name, role, notes, signed_at)
  - Per-section checkboxes that map back to the auditor's checks

Schema: review-signoff-template-1.0

The reviewer fills in name + role + notes, optionally overrides sections,
saves as review_signoff.json (which the review UI does on download).

Layered into the V4 orchestrator so every chapter gets one of these
generated automatically — editors never start from a blank file.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path


SECTION_FIELDS = [
    "chapter_metadata",
    "contextual_framing",
    "thematic_interpretation",
    "craft_analysis",
    "character_interpretation",
    "setting_and_atmosphere",
    "comparative_analysis",
    "vocabulary_glosses",
    "exam_preparation",
]


def _section_initial_status(section_name: str, audit_findings: list[dict]) -> str:
    """Mark a section as 'review_needed' if any audit check flagged it."""
    for f in audit_findings:
        details = f.get("details") or {}
        # Look in details strings for section names
        details_str = json.dumps(details, ensure_ascii=False).lower()
        if section_name.lower() in details_str:
            return "review_needed"
    return "pending"


def build_review_template(
    *,
    chunk_id: str,
    chapter_draft_path: Path,
    audit_report_path: Path,
    output_path: Path,
) -> Path:
    """Build a review_signoff_template.json for one chunk."""

    chunk = json.loads(chapter_draft_path.read_text(encoding="utf-8"))
    audit = json.loads(audit_report_path.read_text(encoding="utf-8"))

    # Pull failed/borderline checks for the editor's attention
    flagged = []
    for c in audit.get("checks", []):
        if c.get("verdict") in ("FAIL", "BORDERLINE"):
            flagged.append({
                "check_name": c.get("name"),
                "verdict": c.get("verdict"),
                "severity": c.get("severity"),
                "details": c.get("details") or {},
                "failures": c.get("failures") or [],
            })

    # Per-section template entries
    section_status = {}
    for sec in SECTION_FIELDS:
        if sec in chunk:
            section_status[sec] = {
                "status": _section_initial_status(sec, flagged),  # "pending" | "review_needed"
                "decision": None,                                  # to be filled: "accept" | "revise" | "reject"
                "reviewer_note": "",
                "wordcount": _flat_wordcount(chunk[sec]),
            }

    template = {
        "schema": "review-signoff-template-1.0",
        "id": f"review_{uuid.uuid4().hex[:12]}",
        "chunk_id": chunk_id,
        "chapter_metadata": chunk.get("chapter_metadata", {}),
        "audit_summary": {
            "overall_verdict": audit.get("overall_verdict"),
            "checks_total": len(audit.get("checks", [])),
            "checks_flagged": len(flagged),
            "flagged_checks": flagged,
        },
        "sections": section_status,
        "reviewer_signature": {
            "name": "",
            "role": "",
            "notes": "",
            "signed_at": "",
            "publication_decision": None,  # "publish" | "publish_with_edits" | "block"
        },
        "template_metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generator": "v4_review_template_builder",
        },
    }

    output_path.write_text(
        json.dumps(template, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output_path


def _flat_wordcount(value) -> int:
    """Recursively count words in any string-bearing structure."""
    if isinstance(value, str):
        return len(value.split())
    if isinstance(value, list):
        return sum(_flat_wordcount(v) for v in value)
    if isinstance(value, dict):
        return sum(_flat_wordcount(v) for v in value.values())
    return 0


# ---- CLI ------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Generate review signoff template.")
    p.add_argument("--chunk-id", required=True)
    p.add_argument("--chapter-draft", required=True)
    p.add_argument("--audit-report", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()

    out = build_review_template(
        chunk_id=args.chunk_id,
        chapter_draft_path=Path(args.chapter_draft),
        audit_report_path=Path(args.audit_report),
        output_path=Path(args.output),
    )
    print(f"Wrote: {out}")
