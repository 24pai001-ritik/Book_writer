"""
Edition-diff regeneration trigger (V4).

Consumes an edition-diff report (output of _shared/edition_diff/diff.py)
and dispatches the orchestrator to regenerate / remap / re-audit chunks
based on each chunk's verdict:

  UNAFFECTED   → tag the chunk with the new edition; no regeneration
  REMAP        → re-run Agent 8 (NCERT-Book Mapper) only; cheaper than full regen
  REGENERATE   → run the full orchestrator pipeline against the new NCERT
  HUMAN_REVIEW → flag for editor; do not regenerate automatically

Run via cron after a new NCERT edition release, or on demand:

    python -m _shared.edition_diff.regenerate \\
        --diff-report runs/edition_diff_2026.json \\
        --runs-root runs/ \\
        --new-pdf-root /corpora/ncf-se-2026/ \\
        --max-parallel 4

Outputs a regeneration report listing what was triggered and the new run paths.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class RegenAction:
    chunk_id: str
    chapter_id: str
    grade: int
    textbook: str
    language: str
    verdict: str           # UNAFFECTED | REMAP | REGENERATE | HUMAN_REVIEW
    decision: str          # what we did: TAGGED | REMAPPED | REGENERATED | FLAGGED
    new_run_dir: str = ""
    error: str = ""
    timestamp: str = ""


@dataclass
class RegenReport:
    schema: str = "edition-regen-report-1.0"
    diff_report_path: str = ""
    new_edition: str = ""
    started_at: str = ""
    finished_at: str = ""
    actions: list[RegenAction] = field(default_factory=list)
    summary: dict = field(default_factory=dict)

    def to_dict(self):
        d = asdict(self)
        d["actions"] = [asdict(a) for a in self.actions]
        return d


async def _run_orchestrator(
    *,
    grade: int,
    textbook: str,
    chapter_id: str,
    ncert_pdf: Path,
    image_folder: Path,
    output_dir: Path,
    ncert_edition: str,
    language: str,
) -> tuple[int, str]:
    """Spawn the orchestrator subprocess for one chapter regeneration."""
    cmd = [
        sys.executable,
        "-m",
        ("english.runtime.orchestrator.run_chapter_production"
         if language == "english"
         else "hindi.runtime.orchestrator.run_chapter_production"),
        "--grade", str(grade),
        "--textbook", textbook,
        "--chapter-id", chapter_id,
        "--ncert-pdf", str(ncert_pdf),
        "--image-folder", str(image_folder),
        "--output", str(output_dir),
        "--ncert-edition", ncert_edition,
        "--language", language,
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    return proc.returncode or 0, (stderr.decode("utf-8", errors="replace")
                                   if proc.returncode else "")


async def _run_remap_only(*, chapter_id: str, language: str,
                           runs_root: Path, ncert_edition: str) -> RegenAction:
    """For REMAP verdict: re-run Agent 8 only against the new edition.

    Phase 1 implementation: just tag the existing chunk. A future iteration
    can re-invoke Agent 8 standalone.
    """
    # Find the most recent run for this chapter
    matches = sorted(runs_root.glob(f"*{chapter_id}*"), reverse=True)
    if not matches:
        return RegenAction(
            chunk_id=chapter_id, chapter_id=chapter_id,
            grade=0, textbook="?", language=language,
            verdict="REMAP", decision="REMAP_FAILED",
            error=f"No existing run found for {chapter_id}",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    run_dir = matches[0]
    # Tag the index.json with new-edition mapping
    index_path = run_dir / "index.json"
    if index_path.exists():
        idx = json.loads(index_path.read_text(encoding="utf-8"))
        idx.setdefault("edition_remaps", []).append({
            "to_edition": ncert_edition,
            "remapped_at": datetime.now(timezone.utc).isoformat(),
            "remap_type": "section_only",
        })
        index_path.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")
    return RegenAction(
        chunk_id=chapter_id, chapter_id=chapter_id,
        grade=0, textbook="?", language=language,
        verdict="REMAP", decision="REMAPPED",
        new_run_dir=str(run_dir),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


async def regenerate_from_diff(
    *,
    diff_report_path: Path,
    runs_root: Path,
    new_pdf_root: Path,
    output_root: Path,
    new_edition: str,
    max_parallel: int = 4,
    dry_run: bool = False,
) -> RegenReport:
    """Main entry — consume diff report and dispatch actions."""
    report = RegenReport(
        diff_report_path=str(diff_report_path),
        new_edition=new_edition,
        started_at=datetime.now(timezone.utc).isoformat(),
    )

    diff = json.loads(diff_report_path.read_text(encoding="utf-8"))
    affected = diff.get("affected_chunks", [])

    sem = asyncio.Semaphore(max_parallel)

    async def handle_one(item: dict):
        chunk_id = item.get("chunk_id", "")
        chapter_id = item.get("chapter_id", chunk_id)
        verdict = (item.get("verdict") or item.get("decision") or "HUMAN_REVIEW").upper()
        grade = item.get("grade", 0)
        textbook = item.get("textbook", "?")
        language = item.get("language", "english")

        if dry_run:
            report.actions.append(RegenAction(
                chunk_id=chunk_id, chapter_id=chapter_id,
                grade=grade, textbook=textbook, language=language,
                verdict=verdict, decision="DRY_RUN",
                timestamp=datetime.now(timezone.utc).isoformat(),
            ))
            return

        async with sem:
            if verdict == "UNAFFECTED":
                report.actions.append(RegenAction(
                    chunk_id=chunk_id, chapter_id=chapter_id,
                    grade=grade, textbook=textbook, language=language,
                    verdict=verdict, decision="TAGGED",
                    timestamp=datetime.now(timezone.utc).isoformat(),
                ))
            elif verdict == "REMAP":
                action = await _run_remap_only(
                    chapter_id=chapter_id, language=language,
                    runs_root=runs_root, ncert_edition=new_edition,
                )
                action.grade = grade
                action.textbook = textbook
                report.actions.append(action)
            elif verdict == "REGENERATE":
                # Build a new run dir
                run_dir = output_root / f"{textbook}_{chapter_id}_regen_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
                # Find the new PDF
                new_pdf_candidates = list(new_pdf_root.rglob(f"*{chapter_id}*.pdf"))
                if not new_pdf_candidates:
                    report.actions.append(RegenAction(
                        chunk_id=chunk_id, chapter_id=chapter_id,
                        grade=grade, textbook=textbook, language=language,
                        verdict=verdict, decision="REGEN_FAILED",
                        error=f"No new-edition PDF found for {chapter_id} in {new_pdf_root}",
                        timestamp=datetime.now(timezone.utc).isoformat(),
                    ))
                    return
                rc, err = await _run_orchestrator(
                    grade=grade, textbook=textbook, chapter_id=chapter_id,
                    ncert_pdf=new_pdf_candidates[0],
                    image_folder=new_pdf_candidates[0].parent,
                    output_dir=run_dir,
                    ncert_edition=new_edition,
                    language=language,
                )
                report.actions.append(RegenAction(
                    chunk_id=chunk_id, chapter_id=chapter_id,
                    grade=grade, textbook=textbook, language=language,
                    verdict=verdict,
                    decision="REGENERATED" if rc == 0 else "REGEN_FAILED",
                    new_run_dir=str(run_dir),
                    error=err if rc else "",
                    timestamp=datetime.now(timezone.utc).isoformat(),
                ))
            else:  # HUMAN_REVIEW
                report.actions.append(RegenAction(
                    chunk_id=chunk_id, chapter_id=chapter_id,
                    grade=grade, textbook=textbook, language=language,
                    verdict=verdict, decision="FLAGGED",
                    timestamp=datetime.now(timezone.utc).isoformat(),
                ))

    await asyncio.gather(*(handle_one(a) for a in affected))

    report.finished_at = datetime.now(timezone.utc).isoformat()
    report.summary = {
        "total": len(report.actions),
        "tagged": sum(1 for a in report.actions if a.decision == "TAGGED"),
        "remapped": sum(1 for a in report.actions if a.decision == "REMAPPED"),
        "regenerated": sum(1 for a in report.actions if a.decision == "REGENERATED"),
        "flagged": sum(1 for a in report.actions if a.decision == "FLAGGED"),
        "failed": sum(1 for a in report.actions if a.decision.endswith("_FAILED")),
    }
    return report


def main():
    p = argparse.ArgumentParser(description="Edition-diff regeneration trigger.")
    p.add_argument("--diff-report", required=True)
    p.add_argument("--runs-root", required=True)
    p.add_argument("--new-pdf-root", required=True)
    p.add_argument("--output-root", required=True)
    p.add_argument("--new-edition", required=True)
    p.add_argument("--max-parallel", type=int, default=4)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    report = asyncio.run(regenerate_from_diff(
        diff_report_path=Path(args.diff_report),
        runs_root=Path(args.runs_root),
        new_pdf_root=Path(args.new_pdf_root),
        output_root=Path(args.output_root),
        new_edition=args.new_edition,
        max_parallel=args.max_parallel,
        dry_run=args.dry_run,
    ))

    Path(args.output_root).mkdir(parents=True, exist_ok=True)
    out = Path(args.output_root) / "regen_report.json"
    out.write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote: {out}")
    print(f"Summary: {report.summary}")


if __name__ == "__main__":
    main()
