"""
Agent 7 — Literary Compliance Auditor.

THE gate. Runs all 10 checks (C1–C10) + the 5-stage detection cascade.

Verdict: PASS | BORDERLINE | FAIL.

Unlike other agents, Agent 7 is mostly Python (deterministic checks) with
LLM-as-judge calls for stages 3-5 of the detection cascade. The orchestrator
invokes this directly; it does NOT subclass BaseAgent because most of its
work is deterministic.
"""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from english.runtime.clients.llm_client import get_client, extract_json
from english.tools.ngram.scanner import scan_chunk
from english.tools.similarity.cosine_check import check_semantic_similarity
from english.tools.plot_judge.judge import build_prompt as build_plot_prompt, parse_llm_response as parse_plot
from english.tools.character_judge.judge import build_prompt as build_char_prompt, parse_llm_response as parse_char
from english.tools.triple_overlap.detector import build_prompt as build_triple_prompt, parse_llm_response as parse_triple
from english.tools._common.utils import load_json, flatten_string_values


Verdict = Literal["PASS", "BORDERLINE", "FAIL"]


@dataclass
class CheckResult:
    name: str
    verdict: Verdict
    severity: str  # HARD | SOFT | INFO
    details: dict = field(default_factory=dict)
    failures: list[str] = field(default_factory=list)


@dataclass
class AuditReport:
    schema: str = "audit-report-1.0"
    chunk_id: str = ""
    overall_verdict: Verdict = "PASS"
    checks: list[CheckResult] = field(default_factory=list)
    cascade_results: dict = field(default_factory=dict)
    timestamp: str = ""

    def to_dict(self) -> dict:
        return {
            "schema": self.schema,
            "chunk_id": self.chunk_id,
            "overall_verdict": self.overall_verdict,
            "checks": [
                {"name": c.name, "verdict": c.verdict, "severity": c.severity,
                 "details": c.details, "failures": c.failures}
                for c in self.checks
            ],
            "cascade_results": self.cascade_results,
            "timestamp": self.timestamp,
        }


# ---- Individual checks ----------------------------------------------------

def C1_schema(chunk: dict) -> CheckResult:
    failures = []
    if chunk.get("schema") != "prose-chunk-1.0":
        failures.append(f"Schema mismatch: {chunk.get('schema')!r}")
    required = ["chapter_metadata", "contextual_framing", "thematic_interpretation",
                "craft_analysis", "character_interpretation", "setting_and_atmosphere",
                "comparative_analysis", "vocabulary_glosses", "exam_preparation"]
    for key in required:
        if key not in chunk:
            failures.append(f"Missing required section: {key}")
    return CheckResult(
        name="C1_schema",
        verdict="FAIL" if failures else "PASS",
        severity="HARD",
        failures=failures,
    )


def C2_wordcount(chunk: dict, ncert_wordcount: int) -> CheckResult:
    flat_text = flatten_string_values(chunk)
    chunk_wc = len(flat_text.split())
    ratio = chunk_wc / max(ncert_wordcount, 1)

    failures = []
    if ratio > 1.20:
        failures.append(f"Wordcount ratio {ratio:.2f} > 1.20 (chunk={chunk_wc}, ncert={ncert_wordcount})")

    return CheckResult(
        name="C2_wordcount",
        verdict="FAIL" if failures else "PASS",
        severity="HARD",
        details={"chunk_wordcount": chunk_wc, "ncert_wordcount": ncert_wordcount, "ratio": ratio},
        failures=failures,
    )


def C3_ngram(chunk: dict, chunk_id: str, ngram_index_dir: Path,
             language: str = "english") -> CheckResult:
    flat_text = flatten_string_values(chunk)

    if language == "hindi":
        from hindi.tools.ngram.scanner import scan_hindi_chunk
        result = scan_hindi_chunk(flat_text, chunk_id=chunk_id, index_dir=ngram_index_dir)
    else:
        result = scan_chunk(flat_text, chunk_id=chunk_id, index_dir=ngram_index_dir)

    return CheckResult(
        name="C3_ngram",
        verdict={"PASS": "PASS",
                 "SOFT_WARN": "BORDERLINE",
                 "HARD_BLOCK": "FAIL",
                 "INDEX_MISSING": "BORDERLINE"}.get(result.verdict, "FAIL"),
        severity=("HARD" if result.verdict == "HARD_BLOCK"
                  else "INFO" if result.verdict == "INDEX_MISSING"
                  else "SOFT"),
        details={"verdict": result.verdict,
                 "notes": result.notes,
                 "hits": [{"n": h.n, "text": h.text} for h in result.hits[:5]]},
    )


def C4_cosine(chunk: dict, ncert_corpus_dir: Path,
              language: str = "english") -> CheckResult:
    flat_text = flatten_string_values(chunk)
    result = check_semantic_similarity(flat_text, ncert_corpus_dir, language=language)
    return CheckResult(
        name="C4_cosine",
        verdict={"PASS": "PASS", "SOFT_WARN": "BORDERLINE", "HARD_BLOCK": "FAIL"}.get(result.verdict, "FAIL"),
        severity="HARD" if result.verdict == "HARD_BLOCK" else "SOFT",
        details={"verdict": result.verdict, "finding_count": len(result.findings)},
    )


def C5_plot_judge(chunk: dict, chapter_meta: dict) -> CheckResult:
    flat_text = flatten_string_values(chunk)
    prompt = build_plot_prompt(flat_text, chapter_meta)
    client = get_client()
    response = client.generate(prompt, agent_id="plot_judge", max_tokens=2000, json_mode=True)
    result = parse_plot(response.text)
    return CheckResult(
        name="C5_plot_judge",
        verdict="PASS" if result.verdict == "PASS" else "FAIL",
        severity="HARD",
        details={
            "verdict": result.verdict,
            "matched_beats": result.matched_beats,
            "evidence": result.evidence,
            "confidence": result.confidence,
        },
    )


def C6_character_judge(chunk: dict, chapter_meta: dict, mode: str) -> CheckResult:
    if mode != "IN_COPYRIGHT":
        return CheckResult(name="C6_character_judge", verdict="PASS", severity="INFO",
                          details={"skipped_reason": "PD mode (arc tracking allowed for PD)"})
    section = chunk.get("character_interpretation", "")
    if isinstance(section, dict):
        section = json.dumps(section, ensure_ascii=False, indent=2)
    prompt = build_char_prompt(section, chapter_meta)
    client = get_client()
    response = client.generate(prompt, agent_id="character_judge", max_tokens=1500, json_mode=True)
    result = parse_char(response.text)
    return CheckResult(
        name="C6_character_judge",
        verdict="PASS" if result.verdict == "PASS" else "FAIL",
        severity="HARD",
        details={
            "verdict": result.verdict,
            "violations": result.violations,
            "evidence": result.evidence,
        },
    )


def C7_triple_overlap(chunk: dict, chapter_meta: dict) -> CheckResult:
    sections_to_check = []
    for section in ["comparative_analysis", "comprehension_passages", "setting_and_atmosphere"]:
        v = chunk.get(section)
        if v:
            sections_to_check.append(json.dumps({section: v}, ensure_ascii=False, indent=2))
    passages_text = "\n\n".join(sections_to_check)

    if not passages_text.strip():
        return CheckResult(name="C7_triple_overlap", verdict="PASS", severity="INFO",
                          details={"skipped_reason": "no comparative/comprehension content to check"})

    prompt = build_triple_prompt(passages_text, chapter_meta)
    client = get_client()
    response = client.generate(prompt, agent_id="triple_overlap", max_tokens=2000, json_mode=True)
    result = parse_triple(response.text)

    verdict = {"PASS": "PASS", "SOFT_WARN": "BORDERLINE", "HARD_BLOCK": "FAIL"}.get(result.verdict, "FAIL")
    return CheckResult(
        name="C7_triple_overlap",
        verdict=verdict,
        severity="HARD" if result.verdict == "HARD_BLOCK" else "SOFT",
        details={
            "overlap_count": result.overlap_count,
            "axes": {"character": result.axis_1_character, "setting": result.axis_2_setting,
                    "plot_beat": result.axis_3_plot_beat},
            "evidence": result.evidence,
        },
    )


def C8_voice_match(chunk: dict, voice_doc_path: Path | str, language: str = "english") -> CheckResult:
    """
    Voice consistency check.

    Uses the voice_drift detector (stylometric distance + banned-phrase
    frequency + sentence-length distribution) as the PRIMARY signal.
    Falls back to LLM-as-judge as a tie-breaker only when the
    quantitative signal is ambiguous.

    This replaces the V2 LLM-only check. Reason: at 10K-chunk scale,
    LLM-based voice judgement on a 3000-char excerpt is too noisy to
    catch slow drift across writers.
    """
    from english.tools.voice_drift.detector import detect_voice_drift

    flat_text = flatten_string_values(chunk)
    voice_doc_path = Path(voice_doc_path) if not isinstance(voice_doc_path, Path) else voice_doc_path

    drift_report = detect_voice_drift(flat_text, voice_doc_path, language=language)

    # V4-final: in MOCK mode, the mock embedder returns arbitrary vectors —
    # cosine values are meaningless. Skip the cosine signal; banned-phrase
    # and sentence-length signals are deterministic and still meaningful.
    if os.environ.get("REASONIFY_USE_MOCK") == "1":
        # Re-derive verdict from non-cosine signals only
        cosine_failures = [f for f in (drift_report.failures or [])
                           if "centroid_cosine" in f]
        cosine_warnings = [w for w in (drift_report.warnings or [])
                           if "centroid_cosine" in w]
        non_cosine_failures = [f for f in (drift_report.failures or [])
                               if "centroid_cosine" not in f]
        non_cosine_warnings = [w for w in (drift_report.warnings or [])
                               if "centroid_cosine" not in w]
        if non_cosine_failures:
            mock_verdict = "DRIFT_FAIL"
        elif non_cosine_warnings:
            mock_verdict = "DRIFT_WARN"
        else:
            mock_verdict = "PASS"
        # Override report fields
        drift_report.verdict = mock_verdict
        drift_report.failures = non_cosine_failures
        drift_report.warnings = (non_cosine_warnings
                                 + ["MOCK mode: cosine signal skipped"])

    # Map drift verdict → check verdict
    if drift_report.verdict == "DRIFT_FAIL":
        return CheckResult(
            name="C8_voice_match",
            verdict="FAIL",
            severity="HARD",
            details={
                "drift_verdict": drift_report.verdict,
                "centroid_cosine": drift_report.centroid_cosine,
                "banned_phrase_per_1k": drift_report.banned_phrase_count_per_1000_words,
                "sentence_dist_l1": drift_report.sentence_dist_l1,
                "failures": drift_report.failures,
                "warnings": drift_report.warnings,
            },
            failures=drift_report.failures,
        )

    if drift_report.verdict == "DRIFT_WARN":
        # Quantitative signals warn — call LLM tie-breaker
        sample = flat_text[:3000]
        voice_doc = voice_doc_path.read_text(encoding="utf-8")
        prompt = f"""\
You are a Reasonify voice editor. Quantitative voice-drift signals have
flagged potential drift in this chunk. Confirm or override.

Voice document:
---
{voice_doc[:5000]}
---

Chunk excerpt:
---
{sample}
---

Drift signals:
- centroid_cosine: {drift_report.centroid_cosine:.3f}
- banned_phrase_per_1k_words: {drift_report.banned_phrase_count_per_1000_words:.2f}
- sentence_dist_l1: {drift_report.sentence_dist_l1:.2f}

Respond JSON only:
{{
  "tiebreaker_verdict": "CONFIRM_DRIFT" | "OVERRIDE_PASS",
  "specific_violations": [string],
  "confidence": "high" | "medium" | "low"
}}
"""
        client = get_client()
        try:
            response = client.generate(prompt, agent_id="voice_judge", max_tokens=1000, json_mode=True)
            llm_result = extract_json(response.text)
        except (ValueError, Exception) as e:
            return CheckResult(
                name="C8_voice_match", verdict="BORDERLINE", severity="SOFT",
                details={
                    "drift_verdict": drift_report.verdict,
                    "centroid_cosine": drift_report.centroid_cosine,
                    "banned_phrase_per_1k": drift_report.banned_phrase_count_per_1000_words,
                    "tiebreaker_error": str(e),
                },
            )

        if llm_result.get("tiebreaker_verdict") == "CONFIRM_DRIFT":
            verdict = "BORDERLINE"
        else:
            verdict = "PASS"
        return CheckResult(
            name="C8_voice_match",
            verdict=verdict,
            severity="SOFT",
            details={
                "drift_verdict": drift_report.verdict,
                "centroid_cosine": drift_report.centroid_cosine,
                "banned_phrase_per_1k": drift_report.banned_phrase_count_per_1000_words,
                "sentence_dist_l1": drift_report.sentence_dist_l1,
                "warnings": drift_report.warnings,
                "llm_tiebreaker": llm_result,
            },
        )

    # PASS quantitatively — accept without LLM call (saves tokens at scale)
    return CheckResult(
        name="C8_voice_match",
        verdict="PASS",
        severity="SOFT",
        details={
            "drift_verdict": drift_report.verdict,
            "centroid_cosine": drift_report.centroid_cosine,
            "banned_phrase_per_1k": drift_report.banned_phrase_count_per_1000_words,
            "sentence_dist_l1": drift_report.sentence_dist_l1,
        },
    )


def C9_fingerprints(chunk: dict, fingerprints: dict) -> CheckResult:
    flat_text = flatten_string_values(chunk)
    failures = []
    soft_warns = []
    for fp in fingerprints.get("fingerprints", []):
        regex = fp.get("regex")
        if not regex:
            continue
        try:
            if re.search(regex, flat_text, re.IGNORECASE):
                if fp.get("action") == "HARD_BLOCK":
                    failures.append(f"{fp['id']}: {fp['label']}")
                elif fp.get("action") == "SOFT_WARN":
                    soft_warns.append(f"{fp['id']}: {fp['label']}")
        except re.error:
            continue
    if failures:
        verdict = "FAIL"
    elif soft_warns:
        verdict = "BORDERLINE"
    else:
        verdict = "PASS"
    return CheckResult(
        name="C9_fingerprints",
        verdict=verdict,
        severity="HARD" if failures else "SOFT",
        details={"hard_block": failures, "soft_warn": soft_warns},
        failures=failures,
    )


def C10_banner_and_quotes(chunk: dict, mode: str) -> CheckResult:
    failures = []
    if mode == "IN_COPYRIGHT":
        banner = chunk.get("banner", "")
        expected_en = "Read the original chapter in your NCERT textbook"
        expected_hi = "अपनी NCERT पाठ्यपुस्तक में मूल अध्याय पढ़ें"
        if expected_en not in banner and expected_hi not in banner:
            failures.append("IN_COPYRIGHT mode: banner missing")

    # Quote length check
    flat_text = flatten_string_values(chunk)
    long_quotes = []
    for m in re.finditer(r'"([^"]{120,})"', flat_text):
        wc = len(m.group(1).split())
        if wc > 25:
            long_quotes.append({"length_words": wc, "preview": m.group(1)[:80]})
    if long_quotes:
        failures.append(f"{len(long_quotes)} quotes exceed 25 words")

    return CheckResult(
        name="C10_banner_and_quotes",
        verdict="FAIL" if failures else "PASS",
        severity="HARD",
        details={"long_quotes": long_quotes},
        failures=failures,
    )


# ---- Top-level audit ------------------------------------------------------

def run_audit(
    *,
    chapter_draft_path: Path,
    chapter_meta_path: Path,
    spec_path: Path,
    fingerprints_path: Path,
    voice_doc_path: Path,
    ngram_index_dir: Path,
    ncert_corpus_dir: Path,
    chunk_id: str = "",
    language: str = "english",
) -> AuditReport:
    """Run all 10 checks. Return audit report."""
    from english.tools._common.utils import now_iso

    chunk = load_json(chapter_draft_path)
    chapter_meta = load_json(chapter_meta_path)
    fingerprints = load_json(fingerprints_path)
    # voice_doc_path is passed directly to C8_voice_match (which uses both
    # the voice doc and the drift detector together).

    mode = chunk.get("chapter_metadata", {}).get("mode", "PD")
    ncert_wordcount = chapter_meta.get("approx_wordcount", 1000)

    report = AuditReport(chunk_id=chunk_id, timestamp=now_iso())

    # Sequential — order matters because failed schema means later checks
    # have nothing to validate.
    report.checks.append(C1_schema(chunk))
    if any(c.verdict == "FAIL" for c in report.checks):
        report.overall_verdict = "FAIL"
        return report

    report.checks.append(C2_wordcount(chunk, ncert_wordcount))
    report.checks.append(C3_ngram(chunk, chunk_id, ngram_index_dir, language=language))
    report.checks.append(C4_cosine(chunk, ncert_corpus_dir, language=language))

    # LLM-as-judge stages — these are the expensive ones
    try:
        report.checks.append(C5_plot_judge(chunk, chapter_meta))
    except Exception as e:
        report.checks.append(CheckResult(name="C5_plot_judge", verdict="BORDERLINE",
                                        severity="SOFT", failures=[f"LLM error: {e}"]))
    try:
        report.checks.append(C6_character_judge(chunk, chapter_meta, mode))
    except Exception as e:
        report.checks.append(CheckResult(name="C6_character_judge", verdict="BORDERLINE",
                                        severity="SOFT", failures=[f"LLM error: {e}"]))
    try:
        report.checks.append(C7_triple_overlap(chunk, chapter_meta))
    except Exception as e:
        report.checks.append(CheckResult(name="C7_triple_overlap", verdict="BORDERLINE",
                                        severity="SOFT", failures=[f"LLM error: {e}"]))
    try:
        report.checks.append(C8_voice_match(chunk, voice_doc_path, language=language))
    except Exception as e:
        report.checks.append(CheckResult(name="C8_voice_match", verdict="BORDERLINE",
                                        severity="SOFT", failures=[f"LLM error: {e}"]))
    report.checks.append(C9_fingerprints(chunk, fingerprints))
    report.checks.append(C10_banner_and_quotes(chunk, mode))

    # Roll up overall verdict
    if any(c.verdict == "FAIL" for c in report.checks):
        report.overall_verdict = "FAIL"
    elif any(c.verdict == "BORDERLINE" for c in report.checks):
        report.overall_verdict = "BORDERLINE"
    else:
        report.overall_verdict = "PASS"

    return report


# ---- CLI ------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--chunk", required=True)
    p.add_argument("--meta", required=True)
    p.add_argument("--spec", required=True)
    p.add_argument("--fingerprints", required=True)
    p.add_argument("--voice-doc", required=True)
    p.add_argument("--ngram-index", required=True)
    p.add_argument("--ncert-corpus", required=True)
    p.add_argument("--chunk-id", default="")
    p.add_argument("--language", default="english")
    p.add_argument("--output", required=True)
    args = p.parse_args()

    report = run_audit(
        chapter_draft_path=Path(args.chunk),
        chapter_meta_path=Path(args.meta),
        spec_path=Path(args.spec),
        fingerprints_path=Path(args.fingerprints),
        voice_doc_path=Path(args.voice_doc),
        ngram_index_dir=Path(args.ngram_index),
        ncert_corpus_dir=Path(args.ncert_corpus),
        chunk_id=args.chunk_id,
        language=args.language,
    )
    Path(args.output).write_text(
        json.dumps(report.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Verdict: {report.overall_verdict}")
    for c in report.checks:
        print(f"  {c.name}: {c.verdict}")
    sys.exit(0 if report.overall_verdict == "PASS" else 1 if report.overall_verdict == "BORDERLINE" else 2)
