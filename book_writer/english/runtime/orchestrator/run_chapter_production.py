"""
Production orchestrator for English chapter pipeline.

Replaces the stub-based run_chapter.py with real agent invocations.

Use this in production. The original run_chapter.py is kept for development
testing where you want to validate the orchestration flow without invoking
LLMs.

Set environment variables:
    ANTHROPIC_API_KEY      — required for production runs
    REASONIFY_USE_MOCK=1   — to use mock LLM client for dry-run testing

CLI:
    python english/runtime/orchestrator/run_chapter_production.py \\
        --grade 5 --textbook Santoor --chapter-id ch9_vocation \\
        --ncert-pdf /path/to/santoor_cl5_ch9.pdf \\
        --image-folder /path/to/santoor_cl5_ch9_images/ \\
        --output runs/santoor_cl5_ch9_$(date +%Y%m%d_%H%M%S)/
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

from english.tools.chinese_wall.verifier import verify_agent5_context, verify_post_generation
from english.tools._common.pdf_extractor import extract_pdf
from english.tools.provenance.dossier import (
    ProvenanceDossier, AgentInvocation, sha256_file, write_dossier,
)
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
from _shared.light_chunk.extractor import extract_light_chunk
from _shared.review_ui.template_builder import build_review_template
from _shared.run_index.builder import build_run_index


MAX_AGENT5_RETRIES = 2

VOICE_DOC_PATH = ROOT / "english" / "spec" / "voice" / "english_voice_v1.md"
FINGERPRINTS_PATH = ROOT / "english" / "spec" / "fingerprints" / "ncert_english_fingerprints.json"
PLAYBOOK_PATH = ROOT / "english" / "spec" / "playbook" / "index.md"
PD_MANIFEST_PATH = ROOT / "_shared" / "pd_manifest" / "pd_authors.json"
CHAPTER_STATUS_PATH = ROOT / "_shared" / "chapter_audit" / "chapter_status.json"
NGRAM_INDEX_DIR = ROOT / "english" / "ngram_index"
NCERT_CORPUS_DIR = ROOT / "english" / "ncert_corpus"


def log(msg: str):
    print(f"[{datetime.now(timezone.utc).isoformat()}] {msg}", flush=True)


def determine_mode(grade: int, textbook: str, chapter_id: str) -> tuple[str, dict | None]:
    """Look up chapter mode from chapter_status.json.

    Matches by (class, textbook, ch_num) where ch_num is parsed from
    chapter_id like "ch9_vocation" → 9. Falls back to title substring
    if ch_num parse fails.
    """
    import re
    status = json.loads(CHAPTER_STATUS_PATH.read_text(encoding="utf-8"))

    # Parse ch_num from chapter_id like "ch9_vocation" or "ch12_premchand"
    m = re.match(r"ch(\d+)", chapter_id, re.IGNORECASE)
    target_ch_num = int(m.group(1)) if m else None
    # Title hint from the rest of the chapter_id
    title_hint = chapter_id.split("_", 1)[1].lower() if "_" in chapter_id else ""

    for entry in status.get("chapters", []):
        e_class = entry.get("class")
        e_textbook = entry.get("textbook")
        e_ch_num = entry.get("ch_num")
        e_title = (entry.get("title") or "").lower()
        if e_class == grade and e_textbook == textbook:
            if target_ch_num is not None and e_ch_num == target_ch_num:
                pass  # primary match
            elif title_hint and title_hint in e_title:
                pass  # title fallback
            else:
                continue
            chapter_status_str = entry.get("status", "FLAGGED")
            mode = status.get("mode_routing", {}).get(chapter_status_str, "HUMAN_REVIEW")
            return mode, entry
    return "HUMAN_REVIEW", None


def write_status(out_dir: Path, status: str, message: str):
    (out_dir / "pipeline_status.json").write_text(
        json.dumps({
            "status": status, "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def run_pipeline_production(
    *,
    grade: int,
    textbook: str,
    chapter_id: str,
    ncert_pdf: Path,
    image_folder: Path,
    output_dir: Path,
    ncert_edition: str = "unspecified",
    language: str = "english",
) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    chunk_id = f"{textbook}_cl{grade}_{chapter_id}_{uuid.uuid4().hex[:8]}"

    log(f"Starting {language.title()} production pipeline for {chunk_id}")

    # Mode determination
    mode, status_entry = determine_mode(grade, textbook, chapter_id)
    log(f"Mode: {mode}")
    if mode == "HUMAN_REVIEW":
        write_status(output_dir, "HUMAN_REVIEW", "Per chapter_status.json")
        return 2

    dossier = ProvenanceDossier.new(chunk_id, language, mode)
    dossier.ncert_edition = ncert_edition
    dossier.ncert_chapter_ref = {
        "grade": grade, "textbook": textbook, "chapter_id": chapter_id,
    }

    # Extract NCERT text once (used by Agent 1, available for Agent 2 in
    # contaminated mode)
    log("Pre-extracting NCERT PDF text...")
    extracted = extract_pdf(ncert_pdf, language_hint="hin" if language == "hindi" else "eng")
    ncert_full_text = extracted.full_text
    (output_dir / "ncert_extracted.txt").write_text(ncert_full_text, encoding="utf-8")
    log(f"  pages={extracted.page_count}, words={extracted.approx_wordcount}, lang={extracted.language_detected}")

    # ---- Agent 1: Ingestion ---------------------------------------------
    log("Agent 1: Ingestion")
    chapter_meta_path = output_dir / "chapter_meta.json"
    question_bank_path = output_dir / "question_bank.json"

    agent1 = IngestionAgent(language=language)
    out1, log1 = agent1.run(
        ncert_pdf=ncert_pdf,
        image_folder=image_folder,
        grade=grade,
        textbook=textbook,
        chapter_id=chapter_id,
        ncert_edition=ncert_edition,
    )
    chapter_meta_path.write_text(json.dumps(out1["chapter_meta"], ensure_ascii=False, indent=2), encoding="utf-8")
    question_bank_path.write_text(json.dumps(out1["question_bank"], ensure_ascii=False, indent=2), encoding="utf-8")
    dossier.agents.append(AgentInvocation(
        agent_id=log1.agent_id, model=log1.model,
        input_hash=log1.input_hash, output_hash=log1.output_hash,
        context_window_hash=log1.context_window_hash,
        timestamp=log1.timestamp, duration_seconds=log1.elapsed_seconds,
    ))

    # ---- Agent 2: Spec extractor ----------------------------------------
    log("Agent 2: Spec Extractor (contaminated team — reads NCERT)")
    literary_spec_path = output_dir / "literary_spec.json"

    agent2 = SpecExtractorAgent(language=language)
    out2, log2 = agent2.run(
        chapter_meta_path=chapter_meta_path,
        ncert_chapter_text=ncert_full_text,
        mode=mode,
    )
    literary_spec_path.write_text(json.dumps(out2, ensure_ascii=False, indent=2), encoding="utf-8")
    dossier.agents.append(AgentInvocation(
        agent_id=log2.agent_id, model=log2.model,
        input_hash=log2.input_hash, output_hash=log2.output_hash,
        context_window_hash=log2.context_window_hash,
        timestamp=log2.timestamp, duration_seconds=log2.elapsed_seconds,
    ))

    # ---- V4: Spec-stage audit (catch NCERT prose lift in spec) ----------
    log("Spec audit: scanning literary_spec for NCERT contamination")
    try:
        from _shared.spec_audit.audit import audit_spec
        spec_audit_result = audit_spec(
            spec_path=literary_spec_path,
            ngram_index_dir=NGRAM_INDEX_DIR,
            ncert_corpus_dir=NCERT_CORPUS_DIR,
            chunk_id=chunk_id,
            language=language,
        )
        spec_audit_path = output_dir / "spec_audit.json"
        spec_audit_path.write_text(
            json.dumps(spec_audit_result.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        log(f"  Spec audit verdict: {spec_audit_result.verdict}")
        if spec_audit_result.verdict == "HARD_BLOCK":
            log(f"  HARD_BLOCK — Agent 2 contaminated the spec with NCERT prose: {spec_audit_result.failures}")
            write_status(output_dir, "SPEC_AUDIT_HARD_BLOCK",
                         f"Agent 2 lifted NCERT prose into spec: {spec_audit_result.failures}")
            return 9  # New exit code: spec contamination
        if spec_audit_result.verdict == "SOFT_WARN":
            log(f"  SOFT_WARN — proceeding but flagging for review")
    except Exception as e:
        log(f"  Spec audit unavailable: {e}")

    # ---- Agent 3: PD source fetch (PD mode only) ------------------------
    pd_source_path = None
    if mode == "PD":
        log("Agent 3: PD Source Fetcher")
        author = out1["chapter_meta"].get("author", "Unknown")
        title = out1["chapter_meta"].get("title", "Unknown")
        pd_result = fetch_for_chunk_real(
            chunk_id=chunk_id,
            author=author,
            work_title=title,
            language=language,
            out_dir=output_dir / "pd_source",
            pd_manifest_path=PD_MANIFEST_PATH,
        )
        if pd_result.success:
            pd_source_path = Path(pd_result.source_text_path)
            dossier.pd_source = {
                "path": str(pd_source_path), "sha256": pd_result.sha256,
                "url": pd_result.source_url,
            }
            log(f"  PD source fetched: {pd_result.word_count} words, sha256={pd_result.sha256[:16]}...")
        else:
            log(f"  PD fetch FAILED: {pd_result.failures}")
            log("  Continuing without PD source (Agent 5 will work from spec only)")

    # ---- Agent 4: Image-Concept Mapper ----------------------------------
    log("Agent 4: Image-Concept Mapper")
    image_bindings_path = output_dir / "image_bindings.json"
    if image_folder.exists():
        agent4 = ImageConceptMapperAgent(language=language)
        out4, log4 = agent4.run(
            spec_path=literary_spec_path,
            image_folder=image_folder,
        )
        image_bindings_path.write_text(json.dumps(out4, ensure_ascii=False, indent=2), encoding="utf-8")
        dossier.agents.append(AgentInvocation(
            agent_id=log4.agent_id, model=log4.model,
            input_hash=log4.input_hash, output_hash=log4.output_hash,
            timestamp=log4.timestamp, duration_seconds=log4.elapsed_seconds,
        ))
    else:
        image_bindings_path.write_text(json.dumps({"schema": "image-bindings-1.0", "bindings": []}, indent=2), encoding="utf-8")
        log("  No image folder — skipped")

    # ---- Agent 5: Clean-Room Author -------------------------------------
    chunk_draft_path = output_dir / "chapter_draft.json"
    final_audit_report = None
    remediation_hints: list[str] = []  # V4: accumulated across retries

    for attempt in range(MAX_AGENT5_RETRIES + 1):
        log(f"Agent 5 (clean-room): attempt {attempt + 1}")
        if remediation_hints:
            log(f"  Steering with {len(remediation_hints)} remediation hint(s) from prior attempt")

        context_files = [
            literary_spec_path,
            VOICE_DOC_PATH,
            question_bank_path,
            FINGERPRINTS_PATH,
        ]
        if pd_source_path is not None:
            context_files.append(pd_source_path)

        # PRE-CHECK: Chinese wall verification
        wall_result = verify_agent5_context(context_files, mode=mode, language=language)
        if not wall_result.passed:
            log(f"Chinese wall FAILED: {wall_result.failures}")
            write_status(output_dir, "WALL_VERIFICATION_FAILED", str(wall_result.failures))
            return 3
        log(f"Chinese wall: PASSED (context_hash={wall_result.context_hash[:16]}...)")

        # Invoke Agent 5
        agent5 = CleanRoomAuthorAgent(language=language)
        out5, log5 = agent5.run(
            spec_path=literary_spec_path,
            voice_doc_path=VOICE_DOC_PATH,
            question_bank_path=question_bank_path,
            fingerprints_path=FINGERPRINTS_PATH,
            mode=mode,
            pd_source_path=pd_source_path,
            playbook_path=PLAYBOOK_PATH if PLAYBOOK_PATH.exists() else None,
            remediation_hints=remediation_hints,
        )
        chunk_draft_path.write_text(json.dumps(out5, ensure_ascii=False, indent=2), encoding="utf-8")

        dossier.agents.append(AgentInvocation(
            agent_id=log5.agent_id, model=log5.model,
            input_hash=wall_result.context_hash,
            output_hash=log5.output_hash,
            context_window_hash=wall_result.context_hash,
            context_contains_ncert_text=False,
            timestamp=log5.timestamp, duration_seconds=log5.elapsed_seconds,
        ))

        # POST-CHECK: smoke test
        post_failures = verify_post_generation(chunk_draft_path, chapter_meta=out1["chapter_meta"], mode=mode)
        if post_failures:
            log(f"Post-generation smoke FAILED: {post_failures}")
            if attempt == MAX_AGENT5_RETRIES:
                write_status(output_dir, "AGENT5_POST_CHECK_FAILED", str(post_failures))
                return 4
            continue

        # ---- Agent 7: Auditor (full 10 checks + 5-stage cascade) --------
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
            language=language,
        )
        audit_report_path.write_text(
            json.dumps(audit_report.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        log(f"  Audit verdict: {audit_report.overall_verdict}")
        for c in audit_report.checks:
            log(f"    {c.name}: {c.verdict}")

        dossier.agents.append(AgentInvocation(
            agent_id="07_literary_compliance_auditor",
            input_hash=sha256_file(chunk_draft_path),
            output_hash=sha256_file(audit_report_path),
            timestamp=datetime.now(timezone.utc).isoformat(),
        ))
        dossier.audit_report_hash = sha256_file(audit_report_path)
        final_audit_report = audit_report

        if audit_report.overall_verdict == "PASS":
            log("Agent 7: PASS")
            break
        elif audit_report.overall_verdict == "BORDERLINE":
            log("Agent 7: BORDERLINE — flagging for human review (proceeding)")
            break
        else:
            log(f"Agent 7: FAIL on attempt {attempt + 1}")
            if attempt == MAX_AGENT5_RETRIES:
                write_status(output_dir, "AGENT7_FAIL_MAX_RETRIES", "Exceeded max retries")
                return 5

            # V4: distill audit failures into remediation hints for next attempt
            for c in audit_report.checks:
                if c.verdict not in ("FAIL", "BORDERLINE"):
                    continue
                # Build a check-specific hint
                if c.name == "C3_ngram":
                    hits = (c.details or {}).get("hits", [])
                    examples = "; ".join(h.get("text", "")[:60] for h in hits[:3])
                    remediation_hints.append(
                        f"Previous attempt produced n-gram overlap with NCERT (e.g.: {examples}). "
                        f"Rephrase ALL examples and explanations from scratch. Vary sentence structure."
                    )
                elif c.name == "C4_cosine":
                    remediation_hints.append(
                        "Previous attempt had high semantic similarity to NCERT prose. "
                        "Restructure your explanation order and switch to fresh examples — "
                        "do NOT echo NCERT's logical sequence."
                    )
                elif c.name == "C5_plot_judge":
                    remediation_hints.append(
                        "Previous attempt retold the chapter's plot. Replace narrative summary "
                        "with thematic/craft analysis. Do not describe what happens scene-by-scene."
                    )
                elif c.name == "C6_character_judge":
                    remediation_hints.append(
                        "Previous attempt tracked a character arc (transformation over the plot). "
                        "Switch to character function (structural role in the work's meaning) — "
                        "e.g. 'the antagonist tests the protagonist's resolve' not 'she begins fearful, gains courage'."
                    )
                elif c.name == "C7_triple_overlap":
                    remediation_hints.append(
                        "Previous attempt overlapped on character + setting + plot triple. "
                        "Rename or omit specific character/place names; abstract to thematic terms."
                    )
                elif c.name == "C8_voice_match":
                    remediation_hints.append(
                        "Previous attempt drifted from house voice. Re-read the In-Voice exemplars "
                        "and the Banned Phrases section before writing. Avoid academic register."
                    )
                elif c.name == "C9_fingerprints":
                    remediation_hints.append(
                        "Previous attempt matched a known NCERT fingerprint pattern. "
                        f"Specific findings: {(c.details or {})}"
                    )
                elif c.name == "C10_banner_and_quotes":
                    remediation_hints.append(
                        f"Previous attempt failed banner/quote rules: {c.failures or c.details}. "
                        "In IN_COPYRIGHT mode the banner is mandatory and quotes ≤25 words once with attribution."
                    )
                elif c.failures:
                    remediation_hints.append(
                        f"Previous attempt failed {c.name}: {'; '.join(c.failures[:2])}"
                    )
            # Cap hints to keep prompt size sensible
            remediation_hints = remediation_hints[-8:]
            continue

    # ---- Agent 6: Comprehension passages --------------------------------
    log("Agent 6: Comprehension Passage Generator")
    comprehension_path = output_dir / "comprehension_passages.json"
    agent6 = ComprehensionPassageAgent(language=language)
    out6, log6 = agent6.run(
        spec_path=literary_spec_path,
        voice_doc_path=VOICE_DOC_PATH,
        grade=grade,
        count=2,
    )
    comprehension_path.write_text(json.dumps(out6, ensure_ascii=False, indent=2), encoding="utf-8")
    dossier.agents.append(AgentInvocation(
        agent_id=log6.agent_id, model=log6.model,
        input_hash=log6.input_hash, output_hash=log6.output_hash,
        timestamp=log6.timestamp, duration_seconds=log6.elapsed_seconds,
    ))

    # ---- Agent 8: NCERT-Book Mapper -------------------------------------
    log("Agent 8: NCERT↔Book Mapper")
    mapping_path = output_dir / "ncert_book_mapping.json"
    agent8 = NCERTBookMapperAgent(language=language)
    out8, log8 = agent8.run(
        chapter_meta_path=chapter_meta_path,
        chapter_draft_path=chunk_draft_path,
    )
    mapping_path.write_text(json.dumps(out8, ensure_ascii=False, indent=2), encoding="utf-8")
    dossier.agents.append(AgentInvocation(
        agent_id=log8.agent_id, model=log8.model,
        input_hash=log8.input_hash, output_hash=log8.output_hash,
        timestamp=log8.timestamp, duration_seconds=log8.elapsed_seconds,
    ))

    # ---- V4 Stage A: Agent 5c — Singularity Chunk 2.0 transformer ------
    # Produces the AI-tutor-consumable version of the chunk (knowledge graph,
    # tutor metadata, distractor diagnostics, multi-path answers).
    # Same source of truth, second surface.
    log("Agent 5c: Singularity Chunk 2.0 Transformer")
    singularity_path = output_dir / "singularity_chunk.json"
    try:
        agent5c = SingularityTransformerAgent(language=language)
        out5c, log5c = agent5c.run(
            prose_chunk_path=chunk_draft_path,
            literary_spec_path=literary_spec_path,
        )
        # Stamp the actual prose-chunk hash for tamper-evident linkage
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
        # Write a placeholder so downstream stages don't crash
        singularity_path.write_text(
            json.dumps({"schema": "singularity-chunk-2.0", "_error": str(e)},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # ---- V4 Stage B: Agent 6b — Question Instance Generator ------------
    # Parameterised, Bloom-distributed, distractor-diagnostic question bank.
    log("Agent 6b: Question Instance Generator")
    question_bank_path_out = output_dir / "question_bank.json"
    try:
        agent6b = QuestionInstanceGeneratorAgent(language=language)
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
            json.dumps({"schema": "question-bank-1.0", "questions": [], "_error": str(e)},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # ---- V4 Stage C: Delta chunks for adaptive teaching ----------------
    # Three overlays: struggling, advanced, ESL.
    log("Agent Delta: producing struggling / advanced / esl overlays")
    delta_dir = output_dir / "delta_chunks"
    delta_dir.mkdir(exist_ok=True)
    for profile in ("struggling", "advanced", "esl"):
        try:
            agent_delta = DeltaChunkGeneratorAgent(language=language)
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

    # ---- Final dossier --------------------------------------------------
    dossier.chunk_hash = sha256_file(chunk_draft_path)
    dossier_path = write_dossier(dossier, output_dir)
    log(f"Provenance dossier: {dossier_path}")

    final_status = "READY_FOR_REVIEW"
    if final_audit_report and final_audit_report.overall_verdict == "BORDERLINE":
        final_status = "READY_FOR_REVIEW_BORDERLINE"
    write_status(output_dir, final_status, "Pipeline complete. Awaiting human reviewers + OTS anchoring.")

    # ---- V4 Stage F: Run-index — single source of truth listing -------
    try:
        index_path = build_run_index(
            run_dir=output_dir,
            chunk_id=chunk_id,
            grade=grade,
            textbook=textbook,
            chapter_id=chapter_id,
            language=language,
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
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    args = p.parse_args()

    rc = run_pipeline_production(
        grade=args.grade,
        textbook=args.textbook,
        chapter_id=args.chapter_id,
        ncert_pdf=Path(args.ncert_pdf),
        image_folder=Path(args.image_folder),
        output_dir=Path(args.output),
        ncert_edition=args.ncert_edition,
        language=args.language,
    )
    sys.exit(rc)
