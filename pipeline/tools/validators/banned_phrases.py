"""banned_phrases — scan chapter draft for fingerprints + AI-tells.

Reads two spec files per subject:
  subjects/<subject>/spec/fingerprints.md     (NCERT / source phrases)
  subjects/<subject>/spec/banned_phrases.md   (AI-tells + reader-condescension)

Both files use a `<!-- phrases:start -->` / `<!-- phrases:end -->` block. One
phrase per line, lines beginning with `#` ignored. Phrases are matched
case-insensitively against paragraph text in 05_clean_room_author.json.

A FINGERPRINT hit is FAIL (originator voice leak).
A BANNED-PHRASE hit is FAIL (AI tell or condescension).
"""
from __future__ import annotations
import json, re
from pathlib import Path
from . import Verdict


_BLOCK = re.compile(
    r"<!--\s*phrases:start\s*-->(.*?)<!--\s*phrases:end\s*-->",
    re.DOTALL | re.IGNORECASE,
)


def _load_phrases(spec_path: Path) -> list[str]:
    if not spec_path.exists():
        return []
    text = spec_path.read_text(encoding="utf-8")
    m = _BLOCK.search(text)
    if not m:
        return []
    out: list[str] = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        out.append(line.lower())
    return out


def _walk_paragraphs(draft: dict):
    for j, p in enumerate(draft.get("hook", {}).get("paragraphs", [])):
        yield f"hook/p{j}", p.get("text", "")
    for j, p in enumerate(draft.get("introduction", {}).get("paragraphs", [])):
        yield f"introduction/p{j}", p.get("text", "")
    for blk in draft.get("blocks", []):
        bid = blk.get("id", "?")
        for ph in blk.get("phases", []):
            pname = ph.get("phase", "?")
            for j, p in enumerate(ph.get("paragraphs", [])):
                yield f"{bid}/{pname}/p{j}", p.get("text", "")
    for j, p in enumerate(draft.get("summary", {}).get("paragraphs", [])):
        yield f"summary/p{j}", p.get("text", "")


def _spec_dir_for(run_dir: Path, cfg: dict) -> Path | None:
    """Resolve subjects/<subject>/spec/ from the run path."""
    parts = run_dir.parts
    for i, p in enumerate(parts):
        if p == "subjects" and i + 1 < len(parts):
            return Path(*parts[: i + 2]) / "spec"
    # fallback: walk upward
    for cand in run_dir.parents:
        if (cand / "spec").is_dir() and (cand / "runs").exists():
            return cand / "spec"
    return None


def check(run_dir: Path, cfg: dict, *_args, **_kw) -> Verdict:
    draft_p = run_dir / "05_clean_room_author.json"
    if not draft_p.exists():
        return Verdict("banned_phrases", "PASS", "no draft")

    spec_dir = _spec_dir_for(run_dir, cfg)
    if not spec_dir:
        return Verdict("banned_phrases", "WARN", "could not resolve spec dir")

    fingerprints = _load_phrases(spec_dir / "fingerprints.md")
    banned = _load_phrases(spec_dir / "banned_phrases.md")

    if not fingerprints and not banned:
        return Verdict("banned_phrases", "PASS",
                       "no phrase lists loaded (empty fingerprints + banned_phrases)")

    try:
        draft = json.loads(draft_p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        return Verdict("banned_phrases", "FAIL", f"could not read draft: {e}")

    findings: list[dict] = []
    for where, text in _walk_paragraphs(draft):
        low = (text or "").lower()
        for phrase in fingerprints:
            if phrase in low:
                findings.append({
                    "kind": "fingerprint",
                    "where": where,
                    "phrase": phrase,
                    "snippet": text[max(0, low.find(phrase) - 30): low.find(phrase) + len(phrase) + 30].strip(),
                })
        for phrase in banned:
            if phrase in low:
                findings.append({
                    "kind": "banned_ai_tell",
                    "where": where,
                    "phrase": phrase,
                    "snippet": text[max(0, low.find(phrase) - 30): low.find(phrase) + len(phrase) + 30].strip(),
                })

    if findings:
        n_fp = sum(1 for f in findings if f["kind"] == "fingerprint")
        n_ai = sum(1 for f in findings if f["kind"] == "banned_ai_tell")
        return Verdict(
            "banned_phrases", "FAIL",
            f"{n_fp} fingerprint hit(s), {n_ai} banned-phrase hit(s)",
            findings=findings[:50],
        )
    return Verdict(
        "banned_phrases", "PASS",
        f"clean: {len(fingerprints)} fingerprints + {len(banned)} banned phrases checked",
    )
