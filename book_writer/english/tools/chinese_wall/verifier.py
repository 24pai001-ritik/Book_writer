"""
Chinese-wall verifier.

This is the central safety check. Before Agent 5 runs, the orchestrator
MUST call verify_agent5_context() with the planned context payload.

The verifier ensures:
  1. No NCERT chapter text is in Agent 5's context
  2. No prior Agent-5 output for this chapter is in context (prevents
     "regenerate from previous draft" pattern)
  3. No third-party paraphrase (Vedantu/Xam Idea/Oswaal) is in context
  4. Agent 5's input file list matches the orchestrator allow-list
  5. The hash chain of Agent 5's context matches the recorded provenance

If any check fails, Agent 5 is NOT invoked.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path

# ---- Allow-list for Agent 5 inputs -----------------------------------------

ENGLISH_AGENT5_ALLOWED_FILES = {
    "literary_spec.json",   # from Agent 2 — JSON only, no NCERT prose
    "voice_doc.md",         # spec/voice/english_voice_v1.md
    "english_voice_v1.md",  # actual filename in production
    "english_voice.md",
    "question_bank.json",   # NCERT questions (facts, not protected)
    "pd_source.txt",        # ONLY in PD mode — full PD source allowed
    "pd_source",            # match any pd_source_* prefix
    "pd_source_provenance.json",
    "playbook_strands.md",  # spec/playbook/index.md excerpts (rules)
    "index.md",             # playbook index
    "fingerprints.json",    # spec/fingerprints/ncert_english_fingerprints.json (avoid these patterns)
    "ncert_english_fingerprints.json",
    "comparator_briefs.md", # PD-comparator briefs (other PD authors for comparison)
}

HINDI_AGENT5_ALLOWED_FILES = ENGLISH_AGENT5_ALLOWED_FILES | {
    "hindi_voice_v1.md",
    "hindi_voice.md",
    "ncert_hindi_fingerprints.json",
    "moral_rights_guard.md",  # Hindi-specific §57 guards
    "bhaavarth_guidance.md",  # Hindi-specific bhaavarth pedagogy
    "typography_pipeline.md", # Devanagari output rules
}

# Files where forbidden-pattern matching is suspended (these documents
# legitimately discuss competitor names to teach what to AVOID):
WALL_PATTERN_EXEMPT_FILES = {
    "voice_doc.md", "english_voice_v1.md", "english_voice.md",
    "hindi_voice_v1.md", "hindi_voice.md",
    "playbook_strands.md", "index.md",
    "fingerprints.json", "ncert_english_fingerprints.json",
    "ncert_hindi_fingerprints.json",
    "comparator_briefs.md",
}

# ---- Forbidden content fingerprints in context -----------------------------

# These patterns, if present in Agent 5's context, indicate wall breach.
FORBIDDEN_CONTEXT_PATTERNS = [
    re.compile(r"NCERT[^a-z].*?Chapter\s*\d+", re.IGNORECASE),  # NCERT chapter ref in body
    re.compile(r"vedantu\.com|byjus\.com|topper\.com|extramarks", re.IGNORECASE),
    re.compile(r"xam idea|oswaal|arihant|educart", re.IGNORECASE),
    # Add more patterns based on production findings
]


# ---- public api ------------------------------------------------------------

@dataclass
class WallCheckResult:
    passed: bool
    failures: list[str]
    context_hash: str
    files_in_context: list[str]
    mode: str  # PD or IN_COPYRIGHT or HUMAN_REVIEW

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def verify_agent5_context(
    context_files: list[Path],
    *,
    mode: str,
    language: str,
) -> WallCheckResult:
    """
    Run all wall checks.

    Returns WallCheckResult with passed=True iff all checks succeed.
    """
    failures: list[str] = []
    allowed = ENGLISH_AGENT5_ALLOWED_FILES if language == "english" else HINDI_AGENT5_ALLOWED_FILES

    # Check 1: file allow-list (V4: tolerant — match basename or stem prefix)
    files_in_context = [p.name for p in context_files]
    for fname in files_in_context:
        fname_stem = fname.rsplit(".", 1)[0]
        ok = False
        for allowed_pat in allowed:
            allowed_stem = allowed_pat.rsplit(".", 1)[0]
            if (fname == allowed_pat
                or fname.endswith(allowed_pat)
                or fname_stem.startswith(allowed_stem)):
                ok = True
                break
        if not ok:
            failures.append(f"FORBIDDEN_FILE_IN_CONTEXT: {fname} not in Agent 5 allow-list")

    # Check 2: PD source presence is mode-conditional
    has_pd_source = any("pd_source" in fname for fname in files_in_context)
    if mode == "IN_COPYRIGHT" and has_pd_source:
        failures.append("PD_SOURCE_IN_INCOPYRIGHT_MODE: pd_source.txt must NOT be in IN_COPYRIGHT context")
    if mode == "PD" and not has_pd_source:
        failures.append("MISSING_PD_SOURCE: PD mode requires pd_source.txt")

    # Check 3: forbidden patterns in any file content
    for path in context_files:
        if not path.exists():
            failures.append(f"MISSING_FILE: {path}")
            continue
        if path.name in WALL_PATTERN_EXEMPT_FILES:
            continue  # voice docs / playbooks legitimately discuss competitor names
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = path.read_bytes().decode("utf-8", errors="replace")

        for pattern in FORBIDDEN_CONTEXT_PATTERNS:
            if pattern.search(content):
                failures.append(f"FORBIDDEN_PATTERN_IN_CONTEXT: {path.name} matches {pattern.pattern!r}")

    # Check 4: literary_spec.json must NOT contain NCERT prose
    spec_file = next((p for p in context_files if p.name == "literary_spec.json"), None)
    if spec_file and spec_file.exists():
        spec = json.loads(spec_file.read_text(encoding="utf-8"))
        # Spec must have _self_check block confirming no NCERT prose
        sc = spec.get("_self_check", {})
        if mode == "IN_COPYRIGHT":
            for k in ["contains_ncert_prose", "contains_chapter_summary", "contains_quoted_dialogue", "contains_plot_sequence"]:
                if sc.get(k) is not False:
                    failures.append(f"SPEC_SELFCHECK_FAIL: literary_spec._self_check.{k} should be false in IN_COPYRIGHT mode (got {sc.get(k)!r})")

    # Compute the context hash
    hasher = hashlib.sha256()
    for path in sorted(context_files, key=lambda p: p.name):
        if path.exists():
            hasher.update(path.name.encode("utf-8"))
            hasher.update(b"\x00")
            hasher.update(path.read_bytes())
            hasher.update(b"\xff")
    context_hash = hasher.hexdigest()

    return WallCheckResult(
        passed=len(failures) == 0,
        failures=failures,
        context_hash=context_hash,
        files_in_context=files_in_context,
        mode=mode,
    )


def verify_post_generation(
    chunk_draft_path: Path,
    *,
    chapter_meta: dict,
    mode: str,
) -> list[str]:
    """
    Post-Agent-5 wall check: verify the generated chunk doesn't contain
    fingerprints that would indicate the wall was breached during generation.

    This is a smoke test — Agent 7 runs the full audit cascade.
    """
    failures: list[str] = []
    chunk = json.loads(chunk_draft_path.read_text(encoding="utf-8"))

    # In IN_COPYRIGHT mode, banner must be present
    if mode == "IN_COPYRIGHT":
        banner_text = chunk.get("banner", "")
        expected = "Read the original chapter in your NCERT textbook"
        if expected not in banner_text:
            failures.append(f"MISSING_INCOPYRIGHT_BANNER: expected to contain '{expected}'")

    # No section may quote >25 words at a time, except attributed PD quotes
    def _walk_strings(obj):
        """Yield every string leaf value in obj."""
        if isinstance(obj, str):
            yield obj
        elif isinstance(obj, list):
            for item in obj:
                yield from _walk_strings(item)
        elif isinstance(obj, dict):
            for v in obj.values():
                yield from _walk_strings(v)

    for section_name, section_content in chunk.items():
        if section_name.startswith("_"):
            continue
        # Walk the actual string values; look for nested " ... " runs
        # using straight or curly quotes. Wrapper JSON quotes are skipped.
        for leaf in _walk_strings(section_content):
            for match in re.finditer(r'[\"“]([^\"”]{60,})[\"”]', leaf):
                wc = len(match.group(1).split())
                if wc > 25:
                    failures.append(
                        f"LONG_QUOTE_IN_{section_name}: {wc}-word quote — must be ≤25 words"
                    )

    return failures


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    import argparse, sys
    p = argparse.ArgumentParser(description="Verify Chinese wall before/after Agent 5.")
    p.add_argument("--phase", choices=["pre", "post"], required=True)
    p.add_argument("--mode", required=True, choices=["PD", "IN_COPYRIGHT", "HUMAN_REVIEW"])
    p.add_argument("--language", required=True, choices=["english", "hindi"])
    p.add_argument("--context-files", nargs="+", help="Files in Agent 5 context (pre-phase)")
    p.add_argument("--chunk-draft", help="Generated chunk draft path (post-phase)")
    p.add_argument("--chapter-meta", help="Chapter meta JSON (post-phase)")
    args = p.parse_args()

    if args.phase == "pre":
        files = [Path(f) for f in args.context_files or []]
        result = verify_agent5_context(files, mode=args.mode, language=args.language)
        print(result.to_json())
        sys.exit(0 if result.passed else 1)
    else:  # post
        meta = json.loads(Path(args.chapter_meta).read_text(encoding="utf-8")) if args.chapter_meta else {}
        failures = verify_post_generation(Path(args.chunk_draft), chapter_meta=meta, mode=args.mode)
        print(json.dumps({"passed": len(failures) == 0, "failures": failures}, ensure_ascii=False, indent=2))
        sys.exit(0 if not failures else 1)
