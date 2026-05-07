"""
Hindi production orchestrator. Same as English with these Hindi-specific
deltas wired:

- Agent 5b (Bhaavarth Generator) invoked AFTER Agent 5 if PD poetry
- Agent 9 (Devanagari Validator) runs after Agent 5
- Bhaavarth eligibility gate before Agent 5
- §57 moral-rights distortion check after Agent 5
- Translation-suspect check if English chunk for same chapter exists

Use REASONIFY_USE_MOCK=1 for dry-run testing.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from hindi.tools.chinese_wall.verifier import verify_agent5_context_hindi, verify_post_generation_hindi
from hindi.tools.bhaavarth_gate.gate import evaluate_bhaavarth_eligibility
from hindi.tools.devanagari.validator import validate_devanagari
from hindi.tools.moral_rights.distortion_check import check_moral_rights_distortion
from hindi.tools.translation_check.parallel_check import check_translation_suspect
from hindi.tools.provenance.dossier import (
    ProvenanceDossier, AgentInvocation, sha256_file, write_dossier,
)

from english.tools._common.pdf_extractor import extract_pdf
from english.tools._common.utils import flatten_string_values
from english.runtime.agents.agent_01_ingestion import IngestionAgent
from english.runtime.agents.agent_02_spec_extractor import SpecExtractorAgent
from english.runtime.agents.agent_03_pd_fetcher import fetch_for_chunk_real
from english.runtime.agents.agent_04_image_mapper import ImageConceptMapperAgent
from english.runtime.agents.agent_05_author import CleanRoomAuthorAgent
from english.runtime.agents.agent_05c_singularity_transformer import SingularityTransformerAgent
from english.runtime.agents.agent_06_comprehension import ComprehensionPassageAgent
from english.runtime.agents.agent_06b_question_generator import QuestionInstanceGeneratorAgent
from english.runtime.agents.agent_07_auditor import run_audit
from english.runtime.agents.agent_08_ncert_mapper import NCERTBookMapperAgent
from english.runtime.agents.agent_delta_generator import DeltaChunkGeneratorAgent
from hindi.runtime.agents.agent_05b_bhaavarth import BhaavarthAgent
from _shared.light_chunk.extractor import extract_light_chunk
from _shared.review_ui.template_builder import build_review_template
from _shared.run_index.builder import build_run_index


MAX_AGENT5_RETRIES = 2

VOICE_DOC_PATH = ROOT / "hindi" / "spec" / "voice" / "hindi_voice_v1.md"
FINGERPRINTS_PATH = ROOT / "hindi" / "spec" / "fingerprints" / "ncert_hindi_fingerprints.json"
PLAYBOOK_PATH = ROOT / "hindi" / "spec" / "playbook" / "index.md"
MORAL_RIGHTS_PATH = ROOT / "hindi" / "spec" / "moral_rights_guard" / "forbidden_distortions.md"
PD_MANIFEST_PATH = ROOT / "_shared" / "pd_manifest" / "pd_authors.json"
CHAPTER_STATUS_PATH = ROOT / "_shared" / "chapter_audit" / "chapter_status.json"
NGRAM_INDEX_DIR = ROOT / "hindi" / "ngram_index"
NCERT_CORPUS_DIR = ROOT / "hindi" / "ncert_corpus"


def log(msg: str):
    print(f"[{datetime.now(timezone.utc).isoformat()}] {msg}", flush=True)


def determine_mode(grade, textbook, chapter_id):
    status = json.loads(CHAPTER_STATUS_PATH.read_text(encoding="utf-8"))
    for entry in status.get("chapters", []):
        if (entry.get("grade") == grade and entry.get("textbook") == textbook
                and entry.get("chapter_id") == chapter_id):
            return status.get("mode_routing", {}).get(entry.get("status", "FLAGGED"), "HUMAN_REVIEW"), entry
    return "HUMAN_REVIEW", None


def write_status(out_dir, status, message):
    (out_dir / "pipeline_status.json").write_text(
        json.dumps({"status": status, "message": message,
                    "timestamp": datetime.now(timezone.utc).isoformat()},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def run_pipeline_production_hindi(
    *,
    grade: int,
    textbook: str,
    chapter_id: str,
    ncert_pdf: Path,
    image_folder: Path,
    output_dir: Path,
    ncert_edition: str = "unspecified",
    english_chunk_path: Path | None = None,
) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    chunk_id = f"{textbook}_cl{grade}_{chapter_id}_{uuid.uuid4().hex[:8]}"

    log(f"Starting Hindi production pipeline for {chunk_id}")
    mode, _ = determine_mode(grade, textbook, chapter_id)
    log(f"Mode: {mode}")
    if mode == "HUMAN_REVIEW":
        write_status(output_dir, "HUMAN_REVIEW", "Per chapter_status.json")
        return 2

    dossier = ProvenanceDossier.new(chunk_id, "hindi", mode)
    dossier.ncert_edition = ncert_edition
    dossier.ncert_chapter_ref = {"grade": grade, "textbook": textbook, "chapter_id": chapter_id}

    # Pre-extract NCERT PDF
    log("Pre-extracting NCERT Hindi PDF text...")
    extracted = extract_pdf(ncert_pdf, language_hint="hin")
    ncert_full_text = extracted.full_text
    (output_dir / "ncert_extracted.txt").write_text(ncert_full_text, encoding="utf-8")

    # ---- Agent 1 --------------------------------------------------------
    log("Agent 1: Ingestion")
    chapter_meta_path = output_dir / "chapter_meta.json"
    question_bank_path = output_dir / "question_bank.json"

    agent1 = IngestionAgent(language="hindi")
    out1, log1 = agent1.run(
        ncert_pdf=ncert_pdf, image_folder=image_folder,
        grade=grade, textbook=textbook, chapter_id=chapter_id,
        ncert_edition=ncert_edition,
    )
    chapter_meta_path.write_text(json.dumps(out1["chapter_meta"], ensure_ascii=False, indent=2), encoding="utf-8")
    question_bank_path.write_text(json.dumps(out1["question_bank"], ensure_ascii=False, indent=2), encoding="utf-8")
    dossier.agents.append(AgentInvocation(
        agent_id=log1.agent_id, model=log1.model, input_hash=log1.input_hash,
        output_hash=log1.output_hash, timestamp=log1.timestamp,
        duration_seconds=log1.elapsed_seconds,
    ))

    # ---- Agent 2 --------------------------------------------------------
    log("Agent 2: Spec Extractor")
    literary_spec_path = output_dir / "literary_spec.json"
    agent2 = SpecExtractorAgent(language="hindi")
    out2, log2 = agent2.run(
        chapter_meta_path=chapter_meta_path,
        ncert_chapter_text=ncert_full_text, mode=mode,
    )
    literary_spec_path.write_text(json.dumps(out2, ensure_ascii=False, indent=2), encoding="utf-8")
    dossier.agents.append(AgentInvocation(
        agent_id=log2.agent_id, model=log2.model, input_hash=log2.input_hash,
        output_hash=log2.output_hash, timestamp=log2.timestamp,
        duration_seconds=log2.elapsed_seconds,
    ))

    # ---- Bhaavarth eligibility gate (Hindi) -----------------------------
    chapter_meta = out1["chapter_meta"]
    spec = out2
    author = chapter_meta.get("author", "Unknown")
    genre = spec.get("genre", "prose")
    death_year = chapter_meta.get("author_death_year")

    bhaavarth_result = evaluate_bhaavarth_eligibility(
        author=author, genre=genre, death_year=death_year,
    )
    log(f"Bhaavarth gate: {bhaavarth_result.verdict} ({bhaavarth_result.reason})")

    if bhaavarth_result.verdict == "FORBID_FLAG_FOR_REVIEW":
        write_status(output_dir, "HUMAN_REVIEW", f"Bhaavarth gate flagged: {bhaavarth_result.reason}")
        return 2

    # ---- Agent 3 (PD only) ----------------------------------------------
    pd_source_path = None
    if mode == "PD":
        log("Agent 3: PD Source Fetcher (Hindi)")
        title = chapter_meta.get("title", "Unknown")
        pd_result = fetch_for_chunk_real(
            chunk_id=chunk_id, author=author, work_title=title,
            language="hindi", out_dir=output_dir / "pd_source",
            pd_manifest_path=PD_MANIFEST_PATH,
        )
        if pd_result.success:
            pd_source_path = Path(pd_result.source_text_path)
            dossier.pd_source = {
                "path": str(pd_source_path), "sha256": pd_result.sha256,
                "url": pd_result.source_url,
            }
            log(f"  PD fetched: {pd_result.word_count} words")
        else:
            log(f"  PD fetch FAILED: {pd_result.failures}")

    # ---- Agent 4 --------------------------------------------------------
    log("Agent 4: Image-Concept Mapper")
    image_bindings_path = output_dir / "image_bindings.json"
    if image_folder.exists():
        agent4 = ImageConceptMapperAgent(language="hindi")
        out4, log4 = agent4.run(spec_path=literary_spec_path, image_folder=image_folder)
        image_bindings_path.write_text(json.dumps(out4, ensure_ascii=False, indent=2), encoding="utf-8")
        dossier.agents.append(AgentInvocation(
            agent_id=log4.agent_id, model=log4.model,
            input_hash=log4.input_hash, output_hash=log4.output_hash,
            timestamp=log4.timestamp, duration_seconds=log4.elapsed_seconds,
        ))
    else:
        image_bindings_path.write_text(
            json.dumps({"schema": "image-bindings-1.0", "bindings": []}, indent=2),
            encoding="utf-8",
        )

    # ---- Agent 5 --------------------------------------------------------
    chunk_draft_path = output_dir / "chapter_draft.json"
    final_audit_report = None

    for attempt in range(MAX_AGENT5_RETRIES + 1):
        log(f"Agent 5 (Hindi clean-room): attempt {attempt + 1}")

        context_files = [
            literary_spec_path, VOICE_DOC_PATH, question_bank_path,
            FINGERPRINTS_PATH, MORAL_RIGHTS_PATH,
        ]
        if pd_source_path is not None:
            context_files.append(pd_source_path)

        # Hindi-specific wall check
        wall_result = verify_agent5_context_hindi(
            context_files, mode=mode, english_chunk_path=english_chunk_path,
        )
        if not wall_result.passed:
            log(f"Hindi wall FAILED: {wall_result.failures}")
            write_status(output_dir, "WALL_VERIFICATION_FAILED", str(wall_result.failures))
            return 3
        log(f"Hindi wall: PASSED (context_hash={wall_result.context_hash[:16]}...)")

        agent5 = CleanRoomAuthorAgent(language="hindi")
        out5, log5 = agent5.run(
            spec_path=literary_spec_path, voice_doc_path=VOICE_DOC_PATH,
            question_bank_path=question_bank_path, fingerprints_path=FINGERPRINTS_PATH,
            mode=mode, pd_source_path=pd_source_path,
            playbook_path=PLAYBOOK_PATH if PLAYBOOK_PATH.exists() else None,
        )
        chunk_draft_path.write_text(json.dumps(out5, ensure_ascii=False, indent=2), encoding="utf-8")

        dossier.agents.append(AgentInvocation(
            agent_id=log5.agent_id, model=log5.model,
            input_hash=wall_result.context_hash, output_hash=log5.output_hash,
            context_window_hash=wall_result.context_hash,
            context_contains_ncert_text=False,
            timestamp=log5.timestamp, duration_seconds=log5.elapsed_seconds,
        ))

        # ---- Agent 5b (PD poetry only) ----------------------------------
        if bhaavarth_result.verdict == "PERMIT_FULL" and genre == "poetry" and pd_source_path is not None:
            log("Agent 5b: Bhaavarth Generator")
            agent5b = BhaavarthAgent()
            out5b, log5b = agent5b.run(
                spec_path=literary_spec_path,
                pd_source_path=pd_source_path,
                chapter_draft_path=chunk_draft_path,
                moral_rights_guard_path=MORAL_RIGHTS_PATH,
            )
            (output_dir / "bhaavarth.json").write_text(
                json.dumps(out5b, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            # Append to chunk's craft_analysis
            chunk = json.loads(chunk_draft_path.read_text(encoding="utf-8"))
            ca = chunk.get("craft_analysis")
            if isinstance(ca, dict):
                ca["4a_bhaavarth"] = out5b
            else:
                chunk["craft_analysis"] = {"main_analysis": ca or "", "4a_bhaavarth": out5b}
            chunk_draft_path.write_text(json.dumps(chunk, ensure_ascii=False, indent=2), encoding="utf-8")
            dossier.agents.append(AgentInvocation(
                agent_id=log5b.agent_id, model=log5b.model,
                input_hash=log5b.input_hash, output_hash=log5b.output_hash,
                timestamp=log5b.timestamp, duration_seconds=log5b.elapsed_seconds,
            ))

        # ---- Post-Generation: Hindi-specific safety checks --------------

        # (a) Hindi-specific banner + post smoke check
        post_failures = verify_post_generation_hindi(chunk_draft_path, chapter_meta=chapter_meta, mode=mode)
        if post_failures:
            log(f"Post-generation smoke FAILED: {post_failures}")
            if attempt == MAX_AGENT5_RETRIES:
                write_status(output_dir, "AGENT5_POST_CHECK_FAILED", str(post_failures))
                return 4
            continue

        # (b) Devanagari typography validator (Agent 9)
        log("Agent 9: Devanagari Validator")
        chunk_text_flat = flatten_string_values(json.loads(chunk_draft_path.read_text(encoding="utf-8")))
        deva_result = validate_devanagari(chunk_text_flat)
        (output_dir / "devanagari_report.json").write_text(deva_result.to_json(), encoding="utf-8")
        if not deva_result.passed:
            fails = [f.code for f in deva_result.findings if f.severity == "FAIL"]
            log(f"Devanagari FAILED: {fails}")
            if attempt == MAX_AGENT5_RETRIES:
                write_status(output_dir, "DEVANAGARI_FAIL_MAX_RETRIES", str(fails))
                return 6
            continue
        log("Agent 9: PASS")

        # (c) §57 moral-rights distortion check
        if spec.get("moral_rights_critical", False):
            log("§57 Moral-Rights Distortion Check")
            mr_result = check_moral_rights_distortion(chunk_text_flat)
            (output_dir / "moral_rights_report.json").write_text(mr_result.to_json(), encoding="utf-8")
            if not mr_result.passed:
                log(f"§57 FAIL: {[f.distortion_type for f in mr_result.findings]}")
                write_status(output_dir, "MORAL_RIGHTS_FAIL",
                           "Distortion detected; senior editor + Hindi scholar review required")
                return 7
            log("§57: PASS")

        # (d) Translation-suspect check (if English chunk exists)
        if english_chunk_path is not None and english_chunk_path.exists():
            log("Translation-Suspect Check (en ↔ hi)")
            en_chunk = json.loads(english_chunk_path.read_text(encoding="utf-8"))
            hi_chunk = json.loads(chunk_draft_path.read_text(encoding="utf-8"))
            tr_result = check_translation_suspect(en_chunk, hi_chunk)
            (output_dir / "translation_check_report.json").write_text(tr_result.to_json(), encoding="utf-8")
            if not tr_result.passed and tr_result.verdict == "FAIL_TRANSLATION_SUSPECTED":
                if attempt == MAX_AGENT5_RETRIES:
                    write_status(output_dir, "TRANSLATION_DETECTED", tr_result.reasoning)
                    return 8
                log(f"Translation suspect: regenerating Hindi independently")
                continue
            log("Translation check: PASS")

        # ---- Agent 7: Compliance Auditor (full 10 checks) ---------------
        log("Agent 7: Compliance Auditor")
        audit_report_path = output_dir / "audit_report.json"
        audit_report = run_audit(
            chapter_draft_path=chunk_draft_path,
            chapter_meta_path=chapter_meta_path,
            spec_path=literary_spec_path,
            fingerprints_path=FINGERPRINTS_PATH,
            voice_doc_path=VOICE_DOC_PATH,
            ngram_index_dir=NGRAM_INDEX_DIR,
            ncert_corpus_dir=NCERT_CORPUS_DIR,
            chunk_id=chunk_id,
            language="hindi",
        )
        audit_report_path.write_text(
            json.dumps(audit_report.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        dossier.agents.append(AgentInvocation(
            agent_id="07_literary_compliance_auditor",
            input_hash=sha256_file(chunk_draft_path),
            output_hash=sha256_file(audit_report_path),
            timestamp=datetime.now(timezone.utc).isoformat(),
        ))
        dossier.audit_report_hash = sha256_file(audit_report_path)
        final_audit_report = audit_report

        log(f"  Audit verdict: {audit_report.overall_verdict}")
        for c in audit_report.checks:
            log(f"    {c.name}: {c.verdict}")

        if audit_report.overall_verdict == "PASS":
            log("Agent 7: PASS")
            break
        elif audit_report.overall_verdict == "BORDERLINE":
            log("Agent 7: BORDERLINE")
            break
        else:
            if attempt == MAX_AGENT5_RETRIES:
                write_status(output_dir, "AGENT7_FAIL_MAX_RETRIES", "Exceeded max retries")
                return 5
            continue

    # ---- Agent 6 + Agent 8 ----------------------------------------------
    log("Agent 6: Comprehension Passage Generator")
    agent6 = ComprehensionPassageAgent(language="hindi")
    out6, log6 = agent6.run(spec_path=literary_spec_path, voice_doc_path=VOICE_DOC_PATH,
                            grade=grade, count=2)
    (output_dir / "comprehension_passages.json").write_text(
        json.dumps(out6, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    dossier.agents.append(AgentInvocation(
        agent_id=log6.agent_id, model=log6.model,
        input_hash=log6.input_hash, output_hash=log6.output_hash,
        timestamp=log6.timestamp, duration_seconds=log6.elapsed_seconds,
    ))

    log("Agent 8: NCERT↔Book Mapper")
    agent8 = NCERTBookMapperAgent(language="hindi")
    out8, log8 = agent8.run(chapter_meta_path=chapter_meta_path, chapter_draft_path=chunk_draft_path)
    (output_dir / "ncert_book_mapping.json").write_text(
        json.dumps(out8, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    dossier.agents.append(AgentInvocation(
        agent_id=log8.agent_id, model=log8.model,
        input_hash=log8.input_hash, output_hash=log8.output_hash,
        timestamp=log8.timestamp, duration_seconds=log8.elapsed_seconds,
    ))

    # ---- V4 Stage A: Agent 5c — Singularity Chunk 2.0 transformer ------
    log("Agent 5c: Singularity Chunk 2.0 Transformer")
    singularity_path = output_dir / "singularity_chunk.json"
    try:
        agent5c = SingularityTransformerAgent(language="hindi")
        out5c, log5c = agent5c.run(
            prose_chunk_path=chunk_draft_path,
            literary_spec_path=literary_spec_path,
        )
        out5c.setdefault("transformer_metadata", {})["transformed_from"] = sha256_file(chunk_draft_path)
        singularity_path.write_text(json.dumps(out5c, ensure_ascii=False, indent=2), encoding="utf-8")
        dossier.agents.append(AgentInvocation(
            agent_id=log5c.agent_id, model=log5c.model,
            input_hash=log5c.input_hash, output_hash=log5c.output_hash,
            timestamp=log5c.timestamp, duration_seconds=log5c.elapsed_seconds,
        ))
        log(f"  Singularity chunk: {singularity_path.name}")
    except Exception as e:
        log(f"  Agent 5c FAILED (non-fatal): {e}")
        singularity_path.write_text(
            json.dumps({"schema": "singularity-chunk-2.0", "_error": str(e)},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # ---- V4 Stage B: Agent 6b — Question Instance Generator ------------
    log("Agent 6b: Question Instance Generator")
    question_bank_path_out = output_dir / "question_bank.json"
    try:
        agent6b = QuestionInstanceGeneratorAgent(language="hindi")
        out6b, log6b = agent6b.run(
            chunk_path=chunk_draft_path,
            voice_doc_path=VOICE_DOC_PATH,
            grade=grade,
            count=12,
        )
        question_bank_path_out.write_text(json.dumps(out6b, ensure_ascii=False, indent=2), encoding="utf-8")
        dossier.agents.append(AgentInvocation(
            agent_id=log6b.agent_id, model=log6b.model,
            input_hash=log6b.input_hash, output_hash=log6b.output_hash,
            timestamp=log6b.timestamp, duration_seconds=log6b.elapsed_seconds,
        ))
        log(f"  Question bank: {question_bank_path_out.name}")
    except Exception as e:
        log(f"  Agent 6b FAILED (non-fatal): {e}")
        question_bank_path_out.write_text(
            json.dumps({"schema": "question-instances-1.0", "questions": [], "_error": str(e)},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # ---- V4 Stage C: Delta chunks for adaptive teaching ----------------
    log("Agent Delta: producing struggling / advanced / esl overlays")
    delta_dir = output_dir / "delta_chunks"
    delta_dir.mkdir(exist_ok=True)
    for profile in ("struggling", "advanced", "esl"):
        try:
            agent_delta = DeltaChunkGeneratorAgent(language="hindi")
            outd, logd = agent_delta.run(
                base_chunk_path=chunk_draft_path,
                voice_doc_path=VOICE_DOC_PATH,
                target_audience=profile,
            )
            (delta_dir / f"delta_{profile}.json").write_text(
                json.dumps(outd, ensure_ascii=False, indent=2), encoding="utf-8")
            dossier.agents.append(AgentInvocation(
                agent_id=f"{logd.agent_id}_{profile}", model=logd.model,
                input_hash=logd.input_hash, output_hash=logd.output_hash,
                timestamp=logd.timestamp, duration_seconds=logd.elapsed_seconds,
            ))
            log(f"  delta_{profile}.json")
        except Exception as e:
            log(f"  Delta ({profile}) FAILED (non-fatal): {e}")
            (delta_dir / f"delta_{profile}.json").write_text(
                json.dumps({"schema": "delta-chunk-1.0", "learner_profile": profile,
                            "_error": str(e)}, ensure_ascii=False, indent=2),
                encoding="utf-8")

    # ---- V4 Stage D: Light chunk (deterministic, no LLM) ---------------
    log("Light Chunk Extractor (deterministic)")
    try:
        chunk_dict = json.loads(chunk_draft_path.read_text(encoding="utf-8"))
        light_dict = extract_light_chunk(chunk_dict)
        (output_dir / "light_chunk.json").write_text(
            json.dumps(light_dict, ensure_ascii=False, indent=2), encoding="utf-8")
        log(f"  light_chunk.json")
    except Exception as e:
        log(f"  Light chunk FAILED (non-fatal): {e}")
        (output_dir / "light_chunk.json").write_text(
            json.dumps({"schema": "light-chunk-1.0", "_error": str(e)},
                       ensure_ascii=False, indent=2),
            encoding="utf-8")

    # ---- V4 Stage E: Review signoff template (deterministic) -----------
    log("Review Signoff Template Builder")
    try:
        audit_report_path = output_dir / "audit_report.json"
        if audit_report_path.exists():
            template_path = build_review_template(
                chunk_id=chunk_id,
                chapter_draft_path=chunk_draft_path,
                audit_report_path=audit_report_path,
                output_path=output_dir / "review_signoff_template.json",
            )
            log(f"  {template_path.name}")
        else:
            log(f"  audit_report.json missing; skipping review template")
    except Exception as e:
        log(f"  Review template FAILED (non-fatal): {e}")

    dossier.chunk_hash = sha256_file(chunk_draft_path)
    dossier_path = write_dossier(dossier, output_dir)
    log(f"Provenance dossier: {dossier_path}")

    final_status = "READY_FOR_REVIEW"
    if final_audit_report and final_audit_report.overall_verdict == "BORDERLINE":
        final_status = "READY_FOR_REVIEW_BORDERLINE"
    write_status(output_dir, final_status, "Hindi pipeline complete.")

    # ---- V4 Stage F: Run-index — single source of truth listing -------
    try:
        index_path = build_run_index(
            run_dir=output_dir,
            chunk_id=chunk_id,
            grade=grade,
            textbook=textbook,
            chapter_id=chapter_id,
            language="hindi",
            mode=mode,
            ncert_edition=ncert_edition,
        )
        log(f"Run-index: {index_path.name}")
    except Exception as e:
        log(f"Run-index FAILED (non-fatal): {e}")

    log(f"DONE. Chunk at {chunk_draft_path}")
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--grade", type=int, required=True)
    p.add_argument("--textbook", required=True)
    p.add_argument("--chapter-id", required=True)
    p.add_argument("--ncert-pdf", required=True)
    p.add_argument("--image-folder", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--ncert-edition", default="unspecified")
    p.add_argument("--english-chunk", default=None,
                   help="Path to corresponding English chunk if exists")
    args = p.parse_args()

    rc = run_pipeline_production_hindi(
        grade=args.grade, textbook=args.textbook, chapter_id=args.chapter_id,
        ncert_pdf=Path(args.ncert_pdf), image_folder=Path(args.image_folder),
        output_dir=Path(args.output), ncert_edition=args.ncert_edition,
        english_chunk_path=Path(args.english_chunk) if args.english_chunk else None,
    )
    sys.exit(rc)
