"""
Hindi Chinese-wall verifier.

Same logic as english/tools/chinese_wall/verifier.py — invoked with
language='hindi'. This file exists for symmetry and so the Hindi tools
directory has the import path that orchestrator scripts can find.

Hindi-specific additions:
- Forbidden English-chunk presence (translation-suspect prevention)
- Bhaavarth eligibility check (poetry only — see bhaavarth_gate)

Use:
    from hindi.tools.chinese_wall.verifier import verify_agent5_context_hindi
"""

from __future__ import annotations

import sys
from pathlib import Path

# Reuse English verifier — same algorithm, different file allow-list
sys.path.insert(0, str(Path(__file__).parents[3]))

from english.tools.chinese_wall.verifier import (  # noqa: E402
    verify_agent5_context as _verify_english,
    verify_post_generation as _verify_post_english,
    WallCheckResult,
)


def verify_agent5_context_hindi(
    context_files: list[Path],
    *,
    mode: str,
    english_chunk_path: Path | None = None,
) -> WallCheckResult:
    """
    Hindi version: invokes English verifier with language='hindi' and adds
    the English-chunk forbidden-presence check.
    """
    result = _verify_english(context_files, mode=mode, language="hindi")

    # Additional Hindi check: English chunk must NEVER be in Hindi Agent 5 context
    if english_chunk_path is not None and english_chunk_path.exists():
        eng_basename = english_chunk_path.name
        if any(eng_basename in p.name for p in context_files):
            result.failures.append(
                "ENGLISH_CHUNK_IN_HINDI_CONTEXT: translation-prohibited; "
                "Hindi Agent 5 must generate from spec, not translate from English"
            )
            result.passed = False

    return result


def verify_post_generation_hindi(
    chunk_draft_path: Path,
    *,
    chapter_meta: dict,
    mode: str,
) -> list[str]:
    """Post-generation check including Hindi-specific banner."""
    failures = _verify_post_english(chunk_draft_path, chapter_meta=chapter_meta, mode=mode)

    # Hindi banner check
    if mode == "IN_COPYRIGHT":
        import json
        chunk = json.loads(chunk_draft_path.read_text(encoding="utf-8"))
        banner = chunk.get("banner", "")
        expected_hindi = "अपनी NCERT पाठ्यपुस्तक में मूल अध्याय पढ़ें"
        if expected_hindi not in banner:
            failures.append(f"MISSING_HINDI_INCOPYRIGHT_BANNER: expected to contain '{expected_hindi}'")

    return failures


if __name__ == "__main__":
    import argparse, json
    p = argparse.ArgumentParser(description="Verify Hindi Chinese wall.")
    p.add_argument("--phase", choices=["pre", "post"], required=True)
    p.add_argument("--mode", required=True, choices=["PD", "IN_COPYRIGHT", "HUMAN_REVIEW"])
    p.add_argument("--context-files", nargs="+")
    p.add_argument("--chunk-draft")
    p.add_argument("--chapter-meta")
    p.add_argument("--english-chunk", help="Path to English chunk if exists (pre-phase, for forbidden-presence check)")
    args = p.parse_args()

    if args.phase == "pre":
        files = [Path(f) for f in args.context_files or []]
        eng = Path(args.english_chunk) if args.english_chunk else None
        result = verify_agent5_context_hindi(files, mode=args.mode, english_chunk_path=eng)
        print(result.to_json())
        sys.exit(0 if result.passed else 1)
    else:
        meta = json.loads(Path(args.chapter_meta).read_text(encoding="utf-8")) if args.chapter_meta else {}
        failures = verify_post_generation_hindi(Path(args.chunk_draft), chapter_meta=meta, mode=args.mode)
        print(json.dumps({"passed": len(failures) == 0, "failures": failures}, ensure_ascii=False, indent=2))
        sys.exit(0 if not failures else 1)
