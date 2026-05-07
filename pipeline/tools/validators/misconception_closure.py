"""misconception_closure — codes referenced in practice must be introduced in prose.

Reads:
  05_clean_room_author.json  → introduced codes (in misconception_glossary[].code
                                and any code mentions in paragraph text).
  06_example_generator.json  → referenced codes (MCQ option misconception_code,
                                worked-example common_wrong_answer.misconception_code).

Fails when a code is referenced in 06 but not introduced in 05 — students
encounter the misconception in a question without ever having seen it named in
the chapter. Warns when a code is introduced in 05 but never referenced in 06
(orphan glossary entry).
"""
from __future__ import annotations
import json, re
from pathlib import Path
from . import Verdict


_CODE = re.compile(r"\bM\.[A-Z]+(?:\.[A-Z0-9]+)*\.\d+\b")


def _collect_introduced(draft: dict) -> set[str]:
    intro: set[str] = set()
    for m in draft.get("misconception_glossary") or []:
        code = (m or {}).get("code")
        if code:
            intro.add(code.strip())
    # Also pick up codes mentioned inline in body text.
    def _scan_text(text: str):
        for m in _CODE.findall(text or ""):
            intro.add(m)
    for p in draft.get("hook", {}).get("paragraphs", []):
        _scan_text(p.get("text", ""))
    for blk in draft.get("blocks", []):
        for ph in blk.get("phases", []):
            for p in ph.get("paragraphs", []):
                _scan_text(p.get("text", ""))
    for p in draft.get("summary", {}).get("paragraphs", []):
        _scan_text(p.get("text", ""))
    return intro


def _collect_referenced(practice: dict) -> dict[str, list[dict]]:
    """Return {code: [{location, snippet}, ...]} for codes in 06."""
    refs: dict[str, list[dict]] = {}
    for we in practice.get("worked_examples") or []:
        cw = (we.get("common_wrong_answer") or {}) if we else {}
        code = cw.get("misconception_code")
        if code:
            refs.setdefault(code, []).append({
                "location": f"worked_example/{we.get('id', '?')}",
                "context": "common_wrong_answer",
            })
    for q in practice.get("practice") or []:
        for opt in q.get("options") or []:
            code = opt.get("misconception_code")
            if code:
                refs.setdefault(code, []).append({
                    "location": f"practice/{q.get('id', '?')}",
                    "context": "mcq_distractor",
                })
    return refs


def check(run_dir: Path, cfg: dict, *_args, **_kw) -> Verdict:
    draft_p = run_dir / "05_clean_room_author.json"
    prac_p = run_dir / "06_example_generator.json"
    if not draft_p.exists() or not prac_p.exists():
        return Verdict("misconception_closure", "PASS", "missing 05 or 06; nothing to check")

    try:
        draft = json.loads(draft_p.read_text(encoding="utf-8"))
        practice = json.loads(prac_p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        return Verdict("misconception_closure", "FAIL", f"could not read inputs: {e}")

    introduced = _collect_introduced(draft)
    referenced = _collect_referenced(practice)

    dangling = {code: locs for code, locs in referenced.items() if code not in introduced}
    orphans = sorted(introduced - set(referenced.keys()))

    findings: list[dict] = []
    for code, locs in dangling.items():
        findings.append({
            "rule": "closure",
            "code": code,
            "issue": f"referenced in {len(locs)} practice item(s) but never introduced in chapter",
            "locations": locs[:5],
        })

    if dangling:
        return Verdict(
            "misconception_closure", "FAIL",
            f"{len(dangling)} dangling code(s) referenced in practice without prior introduction",
            findings=findings,
        )
    if orphans:
        return Verdict(
            "misconception_closure", "WARN",
            f"{len(orphans)} orphan code(s) in glossary but never tested in practice",
            findings=[{"rule": "orphan", "codes": orphans}],
        )
    return Verdict(
        "misconception_closure", "PASS",
        f"{len(introduced)} introduced, {len(referenced)} referenced, all closed",
    )
