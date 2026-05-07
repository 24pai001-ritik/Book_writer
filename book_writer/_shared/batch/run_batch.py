"""
Batch orchestrator for processing multiple chapters in parallel.

Reads a manifest (CSV or JSON) listing chapters to process, dispatches
them via asyncio + a worker pool, tracks costs per chapter and in
aggregate, retries failed runs once, writes a final batch report.

Use for Phase 1+ launches when you need to push 60 chapters through
the pipeline in a few days, not a week of one-at-a-time runs.

Manifest format (JSON):
    {
      "manifest_id": "phase_1_hindi_pd_001",
      "language": "hindi",
      "chapters": [
        {
          "grade": 6, "textbook": "Malhar", "chapter_id": "ch3_premchand",
          "ncert_pdf": "/path/to/malhar_ch3.pdf",
          "image_folder": "/path/to/malhar_ch3_images/",
          "ncert_edition": "Malhar-2024-r1",
          "english_chunk_path": null
        },
        ...
      ]
    }

CLI:
    python3 _shared/batch/run_batch.py \\
        --manifest manifests/phase_1_hindi.json \\
        --output-root runs/phase_1/ \\
        --max-parallel 4 \\
        --max-retries 1
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
import traceback
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

# Cost rates per million tokens (Anthropic pricing as of May 2026)
# Update if rates change. These are estimates — check Anthropic console.
COST_RATES_USD = {
    "claude-opus-4-7":          {"input": 15.0, "output": 75.0},
    "claude-sonnet-4-6":        {"input":  3.0, "output": 15.0},
    "claude-haiku-4-5-20251001":{"input":  1.0, "output":  5.0},
    "gemini-2.5-pro":           {"input":  3.5, "output": 10.5},
    "gemini-2.5-flash":         {"input":  0.3, "output":  1.2},
    "mock":                     {"input":  0.0, "output":  0.0},
}


def estimate_cost_usd(model: str, in_tokens: int, out_tokens: int) -> float:
    """Estimate USD cost for an LLM call."""
    if not model:
        return 0.0
    rates = None
    for prefix, r in COST_RATES_USD.items():
        if model.startswith(prefix):
            rates = r
            break
    if rates is None:
        rates = COST_RATES_USD["claude-sonnet-4-6"]  # conservative fallback
    return (in_tokens * rates["input"] / 1_000_000) + (out_tokens * rates["output"] / 1_000_000)


@dataclass
class ChapterRunResult:
    chapter_id: str
    grade: int
    textbook: str
    language: str
    output_dir: str
    started_at: str = ""
    finished_at: str = ""
    duration_seconds: float = 0.0
    exit_code: int = -1
    status: str = "pending"  # pending | running | passed | borderline | failed
    audit_verdict: str = ""
    estimated_cost_usd: float = 0.0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    retry_count: int = 0
    error_message: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class BatchReport:
    schema: str = "batch-report-1.0"
    manifest_id: str = ""
    started_at: str = ""
    finished_at: str = ""
    total_chapters: int = 0
    chapters: list[ChapterRunResult] = field(default_factory=list)

    @property
    def passed_count(self) -> int:
        return sum(1 for c in self.chapters if c.status == "passed")

    @property
    def borderline_count(self) -> int:
        return sum(1 for c in self.chapters if c.status == "borderline")

    @property
    def failed_count(self) -> int:
        return sum(1 for c in self.chapters if c.status == "failed")

    @property
    def total_cost_usd(self) -> float:
        return sum(c.estimated_cost_usd for c in self.chapters)

    @property
    def total_duration_seconds(self) -> float:
        return sum(c.duration_seconds for c in self.chapters)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["passed_count"] = self.passed_count
        d["borderline_count"] = self.borderline_count
        d["failed_count"] = self.failed_count
        d["total_cost_usd"] = self.total_cost_usd
        d["total_duration_seconds"] = self.total_duration_seconds
        return d


def load_manifest(manifest_path: Path) -> dict:
    if manifest_path.suffix.lower() == ".csv":
        import csv
        with open(manifest_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            chapters = [row for row in reader]
        return {
            "manifest_id": manifest_path.stem,
            "language": chapters[0].get("language", "english") if chapters else "english",
            "chapters": chapters,
        }
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def aggregate_run_costs(output_dir: Path) -> tuple[int, int, float]:
    """Read provenance dossier, aggregate token usage + cost."""
    dossier_files = list(output_dir.glob("dossier_*.json"))
    if not dossier_files:
        return 0, 0, 0.0
    dossier = json.loads(dossier_files[0].read_text(encoding="utf-8"))
    total_in = 0
    total_out = 0
    total_cost = 0.0
    for inv in dossier.get("agents", []):
        in_t = inv.get("input_tokens", 0) or 0
        out_t = inv.get("output_tokens", 0) or 0
        model = inv.get("model", "")
        total_in += in_t
        total_out += out_t
        total_cost += estimate_cost_usd(model, in_t, out_t)
    return total_in, total_out, total_cost


async def run_one_chapter(
    chapter: dict,
    *,
    language: str,
    output_root: Path,
    semaphore: asyncio.Semaphore,
    max_retries: int = 1,
) -> ChapterRunResult:
    """Run one chapter through the production pipeline."""

    grade = int(chapter["grade"])
    textbook = chapter["textbook"]
    chapter_id = chapter["chapter_id"]
    ncert_pdf = chapter["ncert_pdf"]
    image_folder = chapter["image_folder"]
    ncert_edition = chapter.get("ncert_edition", "unspecified")
    english_chunk_path = chapter.get("english_chunk_path") or None

    out_dir = output_root / f"{textbook}_cl{grade}_{chapter_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    result = ChapterRunResult(
        chapter_id=chapter_id, grade=grade, textbook=textbook,
        language=language, output_dir=str(out_dir),
        started_at=datetime.now(timezone.utc).isoformat(),
    )

    async with semaphore:
        for attempt in range(max_retries + 1):
            result.retry_count = attempt
            result.status = "running"
            t0 = time.time()
            try:
                # We launch the orchestrator as a subprocess to ensure full
                # isolation (separate Python process per chapter — no shared
                # LLM client state, no memory leak across runs).
                if language == "hindi":
                    cmd = [
                        sys.executable, str(ROOT / "hindi/runtime/orchestrator/run_chapter_production.py"),
                        "--grade", str(grade),
                        "--textbook", textbook,
                        "--chapter-id", chapter_id,
                        "--ncert-pdf", ncert_pdf,
                        "--image-folder", image_folder,
                        "--output", str(out_dir),
                        "--ncert-edition", ncert_edition,
                    ]
                    if english_chunk_path:
                        cmd.extend(["--english-chunk", english_chunk_path])
                else:
                    cmd = [
                        sys.executable, str(ROOT / "english/runtime/orchestrator/run_chapter_production.py"),
                        "--grade", str(grade),
                        "--textbook", textbook,
                        "--chapter-id", chapter_id,
                        "--ncert-pdf", ncert_pdf,
                        "--image-folder", image_folder,
                        "--output", str(out_dir),
                        "--ncert-edition", ncert_edition,
                        "--language", "english",
                    ]

                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await proc.communicate()
                rc = proc.returncode

                result.exit_code = rc
                result.duration_seconds = time.time() - t0
                result.finished_at = datetime.now(timezone.utc).isoformat()

                # Aggregate costs from dossier
                if out_dir.exists():
                    in_t, out_t, cost = aggregate_run_costs(out_dir)
                    result.total_input_tokens = in_t
                    result.total_output_tokens = out_t
                    result.estimated_cost_usd = cost

                # Read audit verdict if present
                audit_path = out_dir / "audit_report.json"
                if audit_path.exists():
                    audit = json.loads(audit_path.read_text(encoding="utf-8"))
                    result.audit_verdict = audit.get("overall_verdict", "")

                if rc == 0:
                    result.status = "passed"
                    return result
                if rc == 1 or result.audit_verdict == "BORDERLINE":
                    result.status = "borderline"
                    return result

                # Failed — retry?
                stderr_text = stderr.decode("utf-8", errors="replace")[:500]
                result.error_message = f"exit {rc}; stderr: {stderr_text}"
                if attempt >= max_retries:
                    result.status = "failed"
                    return result
                # else: loop again

            except Exception as e:
                result.error_message = f"orchestrator exception: {e}\n{traceback.format_exc()[:1000]}"
                result.duration_seconds = time.time() - t0
                if attempt >= max_retries:
                    result.status = "failed"
                    return result

    return result


async def run_batch(
    manifest: dict,
    *,
    output_root: Path,
    max_parallel: int = 4,
    max_retries: int = 1,
) -> BatchReport:
    output_root.mkdir(parents=True, exist_ok=True)
    language = manifest.get("language", "english")

    report = BatchReport(
        manifest_id=manifest.get("manifest_id", ""),
        started_at=datetime.now(timezone.utc).isoformat(),
        total_chapters=len(manifest.get("chapters", [])),
    )

    semaphore = asyncio.Semaphore(max_parallel)
    tasks = []
    for chapter in manifest.get("chapters", []):
        tasks.append(run_one_chapter(
            chapter, language=language, output_root=output_root,
            semaphore=semaphore, max_retries=max_retries,
        ))

    print(f"Dispatching {len(tasks)} chapters with max_parallel={max_parallel}, max_retries={max_retries}")
    results = await asyncio.gather(*tasks)
    report.chapters = results
    report.finished_at = datetime.now(timezone.utc).isoformat()

    # Persist
    report_path = output_root / f"batch_report_{report.manifest_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_path.write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nBatch report: {report_path}")
    print(f"  passed: {report.passed_count}/{report.total_chapters}")
    print(f"  borderline: {report.borderline_count}")
    print(f"  failed: {report.failed_count}")
    print(f"  total cost: ${report.total_cost_usd:.2f}")
    print(f"  total duration: {report.total_duration_seconds:.0f}s ({report.total_duration_seconds/60:.1f}min)")

    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", required=True)
    p.add_argument("--output-root", required=True)
    p.add_argument("--max-parallel", type=int, default=4)
    p.add_argument("--max-retries", type=int, default=1)
    args = p.parse_args()

    manifest = load_manifest(Path(args.manifest))
    report = asyncio.run(run_batch(
        manifest,
        output_root=Path(args.output_root),
        max_parallel=args.max_parallel,
        max_retries=args.max_retries,
    ))
    sys.exit(0 if report.failed_count == 0 else 1)


if __name__ == "__main__":
    main()
