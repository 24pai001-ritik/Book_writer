"""
English chapter pipeline orchestrator.

Runs the 8 agents in sequence:
  Agent 1 (Ingestion) → Agent 2 (Spec) → Agent 3 (PD source, if PD)
  → Agent 4 (Image map) → Agent 5 (Author) → Agent 6 (Comprehension)
  → Agent 7 (Auditor) → Agent 8 (NCERT-Book mapper)

Enforces:
  - Chinese wall verification before Agent 5
  - Mode determination from chapter_status.json
  - Schema validation between every stage
  - Provenance dossier accumulation
  - Per-stage retry logic with bounded attempts

The actual LLM invocations are abstracted via clients/llm_client.py.
This stub defines the orchestration logic; the LLM calls are TODO for the
implementation team.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Add tools to path
ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT))

from english.tools.chinese_wall.verifier import verify_agent5_context, verify_post_generation
from english.tools.ngram.scanner import scan_chunk
from english.tools.provenance.dossier import (
    ProvenanceDossier, AgentInvocation, sha256_file, sha256_string, write_dossier,
)


# ---- Pipeline configuration ------------------------------------------------

MAX_AGENT5_RETRIES = 2

VOICE_DOC_PATH = ROOT / "english" / "spec" / "voice" / "english_voice_v1.md"
FINGERPRINTS_PATH = ROOT / "english" / "spec" / "fingerprints" / "ncert_english_fingerprints.json"
PD_MANIFEST_PATH = ROOT / "_shared" / "pd_manifest" / "pd_authors.json"
CHAPTER_STATUS_PATH = ROOT / "_shared" / "chapter_audit" / "chapter_status.json"
NGRAM_INDEX_DIR = ROOT / "english" / "ngram_index"


# ---- Pipeline ---------------------------------------------------------------

def run_pipeline(
    *,
    grade: int,
    textbook: str,
    chapter_id: str,
    ncert_pdf: Path,
    image_folder: Path,
    output_dir: Path,
) -> int:
    """
    Top-level pipeline runner. Returns 0 on success, non-zero on failure.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    chunk_id = f"{textbook}_cl{grade}_{chapter_id}_{uuid.uuid4().hex[:8]}"

    log = lambda msg: print(f"[{datetime.now(timezone.utc).isoformat()}] {msg}", flush=True)
    log(f"Starting pipeline for {chunk_id}")

    # ---- Mode determination from chapter_status.json --------------------
    chapter_status = json.loads(CHAPTER_STATUS_PATH.read_text(encoding="utf-8"))
    mode = _determine_mode(chapter_status, grade=grade, textbook=textbook, chapter_id=chapter_id)
    log(f"Mode determined: {mode}")

    if mode == "HUMAN_REVIEW":
        log("HUMAN_REVIEW required. Halting automation.")
        _write_status(output_dir, "HUMAN_REVIEW", "Chapter flagged for human review per chapter_status.json")
        return 2

    dossier = ProvenanceDossier.new(chunk_id, "english", mode)

    # ---- Agent 1: Ingestion --------------------------------------------
    log("Agent 1: Ingestion")
    chapter_meta_path = output_dir / "chapter_meta.json"
    question_bank_path = output_dir / "question_bank.json"
    # TODO: invoke Agent 1 LLM with NCERT PDF + image folder
    # For now, write placeholder
    _todo_agent_1(ncert_pdf, image_folder, mode, chapter_meta_path, question_bank_path)
    dossier.agents.append(AgentInvocation(
        agent_id="01_literary_ingestion",
        output_hash=sha256_file(chapter_meta_path),
        timestamp=datetime.now(timezone.utc).isoformat(),
    ))

    # ---- Agent 2: Spec extraction ---------------------------------------
    log("Agent 2: Literary Spec Extractor")
    literary_spec_path = output_dir / "literary_spec.json"
    # TODO: invoke Agent 2 with chapter_meta + (optionally) NCERT PDF in IN_COPYRIGHT mode
    # CRITICAL: Agent 2 is the "contaminated team" — it may read NCERT.
    _todo_agent_2(ncert_pdf, chapter_meta_path, mode, literary_spec_path)
    dossier.agents.append(AgentInvocation(
        agent_id="02_literary_spec_extractor",
        input_hash=sha256_file(chapter_meta_path),
        output_hash=sha256_file(literary_spec_path),
        timestamp=datetime.now(timezone.utc).isoformat(),
    ))

    # ---- Agent 3: PD source fetch (PD mode only) -----------------------
    pd_source_path = None
    if mode == "PD":
        log("Agent 3: PD Source Fetcher")
        pd_source_path = output_dir / "pd_source.txt"
        _todo_agent_3(literary_spec_path, pd_source_path)
        dossier.agents.append(AgentInvocation(
            agent_id="03_pd_source_fetcher",
            output_hash=sha256_file(pd_source_path),
            timestamp=datetime.now(timezone.utc).isoformat(),
        ))
        dossier.pd_source = {"path": str(pd_source_path), "sha256": sha256_file(pd_source_path)}
    else:
        log("Agent 3: SKIPPED (mode != PD)")

    # ---- Agent 4: Image-Concept Mapper ----------------------------------
    log("Agent 4: Image-Concept Mapper")
    image_bindings_path = output_dir / "image_bindings.json"
    _todo_agent_4(image_folder, literary_spec_path, image_bindings_path)
    dossier.agents.append(AgentInvocation(
        agent_id="04_image_concept_mapper",
        output_hash=sha256_file(image_bindings_path),
        timestamp=datetime.now(timezone.utc).isoformat(),
    ))

    # ---- Agent 5: Clean-Room Author -------------------------------------
    chunk_draft_path = output_dir / "chapter_draft.json"
    for attempt in range(MAX_AGENT5_RETRIES + 1):
        log(f"Agent 5: Clean-Room Author (attempt {attempt + 1}/{MAX_AGENT5_RETRIES + 1})")

        # Build allow-list of context files
        context_files = [
            literary_spec_path,
            VOICE_DOC_PATH,
            question_bank_path,
            FINGERPRINTS_PATH,
        ]
        if pd_source_path is not None:
            context_files.append(pd_source_path)

        # PRE-CHECK: Chinese wall verification
        wall_result = verify_agent5_context(context_files, mode=mode, language="english")
        if not wall_result.passed:
            log(f"Chinese wall verification FAILED: {wall_result.failures}")
            _write_status(output_dir, "WALL_VERIFICATION_FAILED", str(wall_result.failures))
            return 3

        log(f"Chinese wall: PASSED (context_hash={wall_result.context_hash[:16]}...)")

        # Invoke Agent 5
        _todo_agent_5(context_files, mode, chunk_draft_path)

        dossier.agents.append(AgentInvocation(
            agent_id="05_clean_room_literary_author",
            input_hash=wall_result.context_hash,
            output_hash=sha256_file(chunk_draft_path),
            context_window_hash=wall_result.context_hash,
            context_contains_ncert_text=False,  # Verified by chinese wall above
            timestamp=datetime.now(timezone.utc).isoformat(),
        ))

        # POST-CHECK: smoke test
        chapter_meta = json.loads(chapter_meta_path.read_text(encoding="utf-8"))
        post_failures = verify_post_generation(chunk_draft_path, chapter_meta=chapter_meta, mode=mode)
        if post_failures:
            log(f"Post-generation smoke test FAILED: {post_failures}")
            if attempt == MAX_AGENT5_RETRIES:
                _write_status(output_dir, "AGENT5_POST_CHECK_FAILED", str(post_failures))
                return 4
            continue

        # ---- Agent 7: Compliance Auditor (full audit) -------------------
        log("Agent 7: Compliance Auditor")
        audit_report_path = output_dir / "audit_report.json"
        verdict = _todo_agent_7(chunk_draft_path, chapter_meta_path, literary_spec_path, audit_report_path)
        dossier.agents.append(AgentInvocation(
            agent_id="07_literary_compliance_auditor",
            input_hash=sha256_file(chunk_draft_path),
            output_hash=sha256_file(audit_report_path),
            timestamp=datetime.now(timezone.utc).isoformat(),
        ))
        dossier.audit_report_hash = sha256_file(audit_report_path)

        if verdict == "PASS":
            log("Agent 7: PASS")
            break
        elif verdict == "BORDERLINE":
            log("Agent 7: BORDERLINE — flagging for human review, but proceeding")
            break  # treat as conditional pass
        else:  # FAIL
            log(f"Agent 7: FAIL on attempt {attempt + 1}")
            if attempt == MAX_AGENT5_RETRIES:
                _write_status(output_dir, "AGENT7_FAIL_MAX_RETRIES", "Exceeded max Agent 5 retries")
                return 5
            log("Returning to Agent 5 with trim instructions")
            continue

    # ---- Agent 6: Comprehension passages (parallel-able with 7) ---------
    log("Agent 6: Comprehension Passage Generator")
    comprehension_path = output_dir / "comprehension_passages.json"
    _todo_agent_6(literary_spec_path, comprehension_path)
    dossier.agents.append(AgentInvocation(
        agent_id="06_comprehension_passage_generator",
        output_hash=sha256_file(comprehension_path),
        timestamp=datetime.now(timezone.utc).isoformat(),
    ))

    # ---- Agent 8: NCERT-Book Mapper -------------------------------------
    log("Agent 8: NCERT↔Book Mapper")
    mapping_path = output_dir / "ncert_book_mapping.json"
    _todo_agent_8(chapter_meta_path, chunk_draft_path, mapping_path)
    dossier.agents.append(AgentInvocation(
        agent_id="08_ncert_book_mapper",
        output_hash=sha256_file(mapping_path),
        timestamp=datetime.now(timezone.utc).isoformat(),
    ))

    # ---- Final dossier --------------------------------------------------
    dossier.chunk_hash = sha256_file(chunk_draft_path)
    dossier_path = write_dossier(dossier, output_dir)
    log(f"Provenance dossier written: {dossier_path}")

    _write_status(output_dir, "READY_FOR_REVIEW", "Pipeline complete. Awaiting human reviewers + OTS anchoring.")
    log(f"Done. Chunk ready for human review at {chunk_draft_path}")
    return 0


# ---- Helpers ---------------------------------------------------------------

def _determine_mode(chapter_status: dict, *, grade: int, textbook: str, chapter_id: str) -> str:
    """Look up chapter mode from chapter_status.json."""
    for entry in chapter_status.get("chapters", []):
        if (entry.get("grade") == grade
            and entry.get("textbook") == textbook
            and entry.get("chapter_id") == chapter_id):
            status = entry.get("status", "FLAGGED")
            return chapter_status.get("mode_routing", {}).get(status, "HUMAN_REVIEW")
    return "HUMAN_REVIEW"


def _write_status(output_dir: Path, status: str, message: str) -> None:
    (output_dir / "pipeline_status.json").write_text(
        json.dumps({
            "status": status,
            "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


# ---- Agent invocation stubs (TODO for impl team) ---------------------------

def _todo_agent_1(ncert_pdf, image_folder, mode, meta_out, qbank_out):
    """TODO: invoke Agent 1 LLM with NCERT PDF and image folder."""
    meta_out.write_text(json.dumps({
        "schema": "lit-ingest-1.0",
        "title": "TODO",
        "approx_wordcount": 1000,
        "TODO": "Agent 1 not yet implemented; this is a placeholder",
    }, indent=2), encoding="utf-8")
    qbank_out.write_text(json.dumps({"schema": "lit-qbank-1.0", "questions": [], "TODO": True}, indent=2), encoding="utf-8")


def _todo_agent_2(ncert_pdf, meta_path, mode, spec_out):
    """TODO: invoke Agent 2 with NCERT PDF (Chinese wall: contaminated team)."""
    spec_out.write_text(json.dumps({
        "schema": "lit-spec-1.0",
        "_self_check": {
            "contains_ncert_prose": False,
            "contains_chapter_summary": False,
            "contains_quoted_dialogue": False,
            "contains_plot_sequence": False,
        },
        "TODO": "Agent 2 not yet implemented",
    }, indent=2), encoding="utf-8")


def _todo_agent_3(spec_path, pd_source_out):
    pd_source_out.write_text("TODO: Agent 3 PD source fetch", encoding="utf-8")


def _todo_agent_4(image_folder, spec_path, bindings_out):
    bindings_out.write_text(json.dumps({"bindings": [], "TODO": True}, indent=2), encoding="utf-8")


def _todo_agent_5(context_files, mode, chunk_out):
    """TODO: invoke Agent 5 with ONLY context_files (no NCERT prose)."""
    banner = ("Read the original chapter in your NCERT textbook for the full text. "
              "This page provides interpretation, analysis, and exam preparation.") if mode == "IN_COPYRIGHT" else ""
    chunk_out.write_text(json.dumps({
        "schema": "prose-chunk-1.0",
        "banner": banner,
        "contextual_framing": "TODO",
        "thematic_interpretation": "TODO",
        "craft_analysis": "TODO",
        "character_interpretation": "TODO",
        "setting_and_atmosphere": "TODO",
        "comparative_analysis": "TODO",
        "vocabulary_glosses": [],
        "exam_preparation": "TODO",
        "_self_check": {"voice_match": False, "TODO": True},
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def _todo_agent_6(spec_path, comprehension_out):
    comprehension_out.write_text(json.dumps({"passages": [], "TODO": True}, indent=2), encoding="utf-8")


def _todo_agent_7(chunk_path, meta_path, spec_path, audit_out) -> str:
    """TODO: run all 10 checks. Return PASS|BORDERLINE|FAIL."""
    audit_out.write_text(json.dumps({
        "schema": "audit-report-1.0",
        "verdict": "PASS",  # stub default
        "checks": {f"C{i}": "PASS" for i in range(1, 11)},
        "TODO": True,
    }, indent=2), encoding="utf-8")
    return "PASS"


def _todo_agent_8(meta_path, chunk_path, mapping_out):
    mapping_out.write_text(json.dumps({"mapping": [], "TODO": True}, indent=2), encoding="utf-8")


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Run a chapter through the English pipeline.")
    p.add_argument("--grade", type=int, required=True)
    p.add_argument("--textbook", required=True, help="e.g., Santoor, Poorvi, First-Flight, Beehive")
    p.add_argument("--chapter-id", required=True, help="Chapter ID per chapter_status.json")
    p.add_argument("--ncert-pdf", required=True)
    p.add_argument("--image-folder", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()

    rc = run_pipeline(
        grade=args.grade,
        textbook=args.textbook,
        chapter_id=args.chapter_id,
        ncert_pdf=Path(args.ncert_pdf),
        image_folder=Path(args.image_folder),
        output_dir=Path(args.output),
    )
    sys.exit(rc)
