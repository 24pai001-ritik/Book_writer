"""
Hindi chapter pipeline orchestrator.

Same as english/runtime/orchestrator/run_chapter.py with Hindi-specific deltas:
  - Agent 5b (Bhaavarth Generator) invoked AFTER Agent 5 if PD poetry
  - Agent 9 (Devanagari Validator) runs in parallel with Agent 7
  - Bhaavarth eligibility gate evaluated before Agent 5
  - §57 moral-rights distortion check in Agent 7
  - Translation-suspect check if English chunk for same chapter exists
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT))

from hindi.tools.chinese_wall.verifier import verify_agent5_context_hindi, verify_post_generation_hindi
from hindi.tools.bhaavarth_gate.gate import evaluate_bhaavarth_eligibility
from hindi.tools.devanagari.validator import validate_devanagari
from hindi.tools.moral_rights.distortion_check import check_moral_rights_distortion
from hindi.tools.translation_check.parallel_check import check_translation_suspect
from hindi.tools.provenance.dossier import (
    ProvenanceDossier, AgentInvocation, sha256_file, write_dossier,
)


MAX_AGENT5_RETRIES = 2

VOICE_DOC_PATH = ROOT / "hindi" / "spec" / "voice" / "hindi_voice_v1.md"
FINGERPRINTS_PATH = ROOT / "hindi" / "spec" / "fingerprints" / "ncert_hindi_fingerprints.json"
MORAL_RIGHTS_PATH = ROOT / "hindi" / "spec" / "moral_rights_guard" / "forbidden_distortions.md"
BHAAVARTH_GATE_PATH = ROOT / "hindi" / "spec" / "bhaavarth_eligibility" / "gate_logic.md"
TYPOGRAPHY_PATH = ROOT / "hindi" / "spec" / "typography" / "devanagari_pipeline.md"
PD_MANIFEST_PATH = ROOT / "_shared" / "pd_manifest" / "pd_authors.json"
CHAPTER_STATUS_PATH = ROOT / "_shared" / "chapter_audit" / "chapter_status.json"


def run_pipeline(
    *,
    grade: int,
    textbook: str,
    chapter_id: str,
    ncert_pdf: Path,
    image_folder: Path,
    output_dir: Path,
    english_chunk_path: Path | None = None,
) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    chunk_id = f"{textbook}_cl{grade}_{chapter_id}_{uuid.uuid4().hex[:8]}"

    log = lambda msg: print(f"[{datetime.now(timezone.utc).isoformat()}] {msg}", flush=True)
    log(f"Starting Hindi pipeline for {chunk_id}")

    chapter_status = json.loads(CHAPTER_STATUS_PATH.read_text(encoding="utf-8"))
    mode = _determine_mode(chapter_status, grade=grade, textbook=textbook, chapter_id=chapter_id)
    log(f"Mode: {mode}")

    if mode == "HUMAN_REVIEW":
        log("HUMAN_REVIEW required. Halting.")
        _write_status(output_dir, "HUMAN_REVIEW", "Per chapter_status.json")
        return 2

    dossier = ProvenanceDossier.new(chunk_id, "hindi", mode)

    # ---- Agent 1: Ingestion ---------------------------------------------
    log("Agent 1: Ingestion")
    chapter_meta_path = output_dir / "chapter_meta.json"
    question_bank_path = output_dir / "question_bank.json"
    _todo_agent_1(ncert_pdf, image_folder, mode, chapter_meta_path, question_bank_path)
    dossier.agents.append(AgentInvocation(
        agent_id="01_literary_ingestion",
        output_hash=sha256_file(chapter_meta_path),
        timestamp=datetime.now(timezone.utc).isoformat(),
    ))

    # ---- Agent 2: Spec extractor ----------------------------------------
    log("Agent 2: Literary Spec Extractor")
    literary_spec_path = output_dir / "literary_spec.json"
    _todo_agent_2(ncert_pdf, chapter_meta_path, mode, literary_spec_path)
    dossier.agents.append(AgentInvocation(
        agent_id="02_literary_spec_extractor",
        input_hash=sha256_file(chapter_meta_path),
        output_hash=sha256_file(literary_spec_path),
        timestamp=datetime.now(timezone.utc).isoformat(),
    ))

    # ---- Bhaavarth eligibility gate (Hindi-specific) --------------------
    chapter_meta = json.loads(chapter_meta_path.read_text(encoding="utf-8"))
    spec = json.loads(literary_spec_path.read_text(encoding="utf-8"))
    author = chapter_meta.get("author", "Unknown")
    genre = spec.get("genre", "prose")
    death_year = chapter_meta.get("author_death_year")

    bhaavarth_result = evaluate_bhaavarth_eligibility(
        author=author,
        genre=genre,
        death_year=death_year,
    )
    log(f"Bhaavarth gate: {bhaavarth_result.verdict} ({bhaavarth_result.reason})")

    if bhaavarth_result.verdict == "FORBID_FLAG_FOR_REVIEW":
        _write_status(output_dir, "HUMAN_REVIEW", f"Bhaavarth gate flagged: {bhaavarth_result.reason}")
        return 2

    # ---- Agent 3: PD source fetch (PD mode only) ------------------------
    pd_source_path = None
    if mode == "PD":
        log("Agent 3: PD Source Fetcher (Hindi)")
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
        log(f"Agent 5 (Hindi): attempt {attempt + 1}")

        context_files = [
            literary_spec_path,
            VOICE_DOC_PATH,
            question_bank_path,
            FINGERPRINTS_PATH,
            MORAL_RIGHTS_PATH,
            TYPOGRAPHY_PATH,
        ]
        if pd_source_path is not None:
            context_files.append(pd_source_path)

        # Hindi-specific wall check (rejects English chunk in context)
        wall_result = verify_agent5_context_hindi(
            context_files,
            mode=mode,
            english_chunk_path=english_chunk_path,
        )
        if not wall_result.passed:
            log(f"Hindi Chinese wall FAILED: {wall_result.failures}")
            _write_status(output_dir, "WALL_VERIFICATION_FAILED", str(wall_result.failures))
            return 3

        log(f"Hindi Chinese wall: PASSED (context_hash={wall_result.context_hash[:16]}...)")

        _todo_agent_5(context_files, mode, bhaavarth_result.verdict, chunk_draft_path)
        dossier.agents.append(AgentInvocation(
            agent_id="05_clean_room_literary_author",
            input_hash=wall_result.context_hash,
            output_hash=sha256_file(chunk_draft_path),
            context_window_hash=wall_result.context_hash,
            context_contains_ncert_text=False,
            timestamp=datetime.now(timezone.utc).isoformat(),
        ))

        # ---- Agent 5b: Bhaavarth (only if PERMIT_FULL + poetry) ---------
        if bhaavarth_result.verdict == "PERMIT_FULL" and genre == "poetry":
            log("Agent 5b: Bhaavarth Generator")
            bhaavarth_path = output_dir / "bhaavarth.json"
            _todo_agent_5b(literary_spec_path, pd_source_path, chunk_draft_path, bhaavarth_path)
            dossier.agents.append(AgentInvocation(
                agent_id="05b_bhaavarth_generator",
                output_hash=sha256_file(bhaavarth_path),
                timestamp=datetime.now(timezone.utc).isoformat(),
            ))
            # Append bhaavarth to chunk's craft_analysis section
            chunk = json.loads(chunk_draft_path.read_text(encoding="utf-8"))
            bhaavarth = json.loads(bhaavarth_path.read_text(encoding="utf-8"))
            ca = chunk.get("craft_analysis")
            if isinstance(ca, dict):
                ca["4a_bhaavarth"] = bhaavarth
            else:
                chunk["craft_analysis"] = {
                    "main_analysis": ca or "",
                    "4a_bhaavarth": bhaavarth,
                }
            chunk_draft_path.write_text(json.dumps(chunk, ensure_ascii=False, indent=2), encoding="utf-8")

        # ---- Post-generation smoke checks -------------------------------
        chapter_meta_d = json.loads(chapter_meta_path.read_text(encoding="utf-8"))
        post_failures = verify_post_generation_hindi(chunk_draft_path, chapter_meta=chapter_meta_d, mode=mode)
        if post_failures:
            log(f"Post-generation smoke FAILED: {post_failures}")
            if attempt == MAX_AGENT5_RETRIES:
                _write_status(output_dir, "AGENT5_POST_CHECK_FAILED", str(post_failures))
                return 4
            continue

        # ---- Devanagari validation (Agent 9) ----------------------------
        log("Agent 9: Devanagari Validator")
        chunk_text_flat = _flatten_chunk_text(chunk_draft_path)
        deva_result = validate_devanagari(chunk_text_flat)
        if not deva_result.passed:
            log(f"Devanagari validation FAILED: {[f.code for f in deva_result.findings if f.severity == 'FAIL']}")
            (output_dir / "devanagari_report.json").write_text(deva_result.to_json(), encoding="utf-8")
            if attempt == MAX_AGENT5_RETRIES:
                _write_status(output_dir, "DEVANAGARI_FAIL_MAX_RETRIES", "Typography errors persisted")
                return 6
            continue
        (output_dir / "devanagari_report.json").write_text(deva_result.to_json(), encoding="utf-8")
        log("Agent 9: PASS")

        # ---- §57 moral-rights distortion check --------------------------
        if spec.get("moral_rights_critical", False):
            log("§57 moral-rights distortion check")
            mr_result = check_moral_rights_distortion(chunk_text_flat)
            if not mr_result.passed:
                log(f"§57 FAIL: {[f.distortion_type for f in mr_result.findings]}")
                (output_dir / "moral_rights_report.json").write_text(mr_result.to_json(), encoding="utf-8")
                _write_status(output_dir, "MORAL_RIGHTS_FAIL", "Distortion detected; senior editor + Hindi scholar review required")
                return 7
            (output_dir / "moral_rights_report.json").write_text(mr_result.to_json(), encoding="utf-8")
            log("§57: PASS")

        # ---- Translation-suspect check (if English chunk exists) --------
        if english_chunk_path is not None and english_chunk_path.exists():
            log("Translation-suspect check (en ↔ hi)")
            en_chunk = json.loads(english_chunk_path.read_text(encoding="utf-8"))
            hi_chunk = json.loads(chunk_draft_path.read_text(encoding="utf-8"))
            tr_result = check_translation_suspect(en_chunk, hi_chunk)
            (output_dir / "translation_check_report.json").write_text(tr_result.to_json(), encoding="utf-8")
            if not tr_result.passed:
                log(f"Translation suspect: {tr_result.verdict} — {tr_result.reasoning}")
                if tr_result.verdict == "FAIL_TRANSLATION_SUSPECTED":
                    if attempt == MAX_AGENT5_RETRIES:
                        _write_status(output_dir, "TRANSLATION_DETECTED", tr_result.reasoning)
                        return 8
                    log("Regenerating Hindi chunk independently")
                    continue
            log("Translation check: PASS")

        # ---- Agent 7: Compliance Auditor --------------------------------
        log("Agent 7: Compliance Auditor (Hindi)")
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
            log("Agent 7: BORDERLINE — flagging for human review")
            break
        else:
            log(f"Agent 7: FAIL on attempt {attempt + 1}")
            if attempt == MAX_AGENT5_RETRIES:
                _write_status(output_dir, "AGENT7_FAIL_MAX_RETRIES", "Exceeded max retries")
                return 5
            continue

    # ---- Agent 6 + Agent 8 ----------------------------------------------
    log("Agent 6: Comprehension Passage Generator")
    comprehension_path = output_dir / "comprehension_passages.json"
    _todo_agent_6(literary_spec_path, comprehension_path)
    dossier.agents.append(AgentInvocation(
        agent_id="06_comprehension_passage_generator",
        output_hash=sha256_file(comprehension_path),
        timestamp=datetime.now(timezone.utc).isoformat(),
    ))

    log("Agent 8: NCERT↔Book Mapper")
    mapping_path = output_dir / "ncert_book_mapping.json"
    _todo_agent_8(chapter_meta_path, chunk_draft_path, mapping_path)
    dossier.agents.append(AgentInvocation(
        agent_id="08_ncert_book_mapper",
        output_hash=sha256_file(mapping_path),
        timestamp=datetime.now(timezone.utc).isoformat(),
    ))

    dossier.chunk_hash = sha256_file(chunk_draft_path)
    dossier_path = write_dossier(dossier, output_dir)
    log(f"Provenance dossier: {dossier_path}")
    _write_status(output_dir, "READY_FOR_REVIEW", "Pipeline complete. Awaiting reviewers + OTS anchor.")
    return 0


# ---- Helpers ---------------------------------------------------------------

def _determine_mode(chapter_status, *, grade, textbook, chapter_id):
    for entry in chapter_status.get("chapters", []):
        if (entry.get("grade") == grade
            and entry.get("textbook") == textbook
            and entry.get("chapter_id") == chapter_id):
            status = entry.get("status", "FLAGGED")
            return chapter_status.get("mode_routing", {}).get(status, "HUMAN_REVIEW")
    return "HUMAN_REVIEW"


def _write_status(output_dir, status, message):
    (output_dir / "pipeline_status.json").write_text(
        json.dumps({"status": status, "message": message,
                    "timestamp": datetime.now(timezone.utc).isoformat()},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _flatten_chunk_text(chunk_path: Path) -> str:
    chunk = json.loads(chunk_path.read_text(encoding="utf-8"))
    def flat(o):
        if isinstance(o, str): return o
        if isinstance(o, dict): return "\n".join(flat(v) for v in o.values())
        if isinstance(o, list): return "\n".join(flat(x) for x in o)
        return ""
    return flat(chunk)


# ---- Agent stubs (TODO for impl team) --------------------------------------

def _todo_agent_1(ncert_pdf, image_folder, mode, meta_out, qbank_out):
    meta_out.write_text(json.dumps({
        "schema": "lit-ingest-1.0",
        "title": "TODO",
        "author": "TODO",
        "author_death_year": None,
        "approx_wordcount": 1000,
        "TODO": True,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    qbank_out.write_text(json.dumps({"schema": "lit-qbank-1.0", "questions": [], "TODO": True}, indent=2), encoding="utf-8")


def _todo_agent_2(ncert_pdf, meta_path, mode, spec_out):
    spec_out.write_text(json.dumps({
        "schema": "lit-spec-1.0",
        "genre": "prose",
        "moral_rights_critical": False,
        "bhaavarth_eligibility": "FORBID_USE_THEMATIC",
        "_self_check": {
            "contains_ncert_prose": False,
            "contains_chapter_summary": False,
            "contains_quoted_dialogue": False,
            "contains_plot_sequence": False,
        },
        "TODO": True,
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def _todo_agent_3(spec_path, pd_source_out):
    pd_source_out.write_text("TODO: Hindi PD source fetch (Hindi Samay / Kavita Kosh)", encoding="utf-8")


def _todo_agent_4(image_folder, spec_path, bindings_out):
    bindings_out.write_text(json.dumps({"bindings": [], "TODO": True}, indent=2), encoding="utf-8")


def _todo_agent_5(context_files, mode, bhaavarth_verdict, chunk_out):
    banner = ("अपनी NCERT पाठ्यपुस्तक में मूल अध्याय पढ़ें। यह पृष्ठ "
              "व्याख्या, विश्लेषण और परीक्षा-तैयारी प्रदान करता है।") if mode == "IN_COPYRIGHT" else ""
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


def _todo_agent_5b(spec_path, pd_source_path, chunk_path, bhaavarth_out):
    bhaavarth_out.write_text(json.dumps({
        "schema": "bhaavarth-1.0",
        "shabdaarth": "TODO",
        "anvay": "TODO",
        "bhaavarth": "TODO",
        "vishesh": "TODO",
        "TODO": True,
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def _todo_agent_6(spec_path, comp_out):
    comp_out.write_text(json.dumps({"passages": [], "TODO": True}, indent=2), encoding="utf-8")


def _todo_agent_7(chunk_path, meta_path, spec_path, audit_out) -> str:
    audit_out.write_text(json.dumps({
        "schema": "audit-report-1.0",
        "verdict": "PASS",
        "checks": {f"C{i}": "PASS" for i in range(1, 12)},
        "TODO": True,
    }, indent=2), encoding="utf-8")
    return "PASS"


def _todo_agent_8(meta_path, chunk_path, mapping_out):
    mapping_out.write_text(json.dumps({"mapping": [], "TODO": True}, indent=2), encoding="utf-8")


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Run a chapter through the Hindi pipeline.")
    p.add_argument("--grade", type=int, required=True)
    p.add_argument("--textbook", required=True)
    p.add_argument("--chapter-id", required=True)
    p.add_argument("--ncert-pdf", required=True)
    p.add_argument("--image-folder", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--english-chunk", default=None,
                   help="Path to corresponding English chunk if exists (for translation-suspect check)")
    args = p.parse_args()

    rc = run_pipeline(
        grade=args.grade,
        textbook=args.textbook,
        chapter_id=args.chapter_id,
        ncert_pdf=Path(args.ncert_pdf),
        image_folder=Path(args.image_folder),
        output_dir=Path(args.output),
        english_chunk_path=Path(args.english_chunk) if args.english_chunk else None,
    )
    sys.exit(rc)
