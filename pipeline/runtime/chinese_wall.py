"""Chinese-wall enforcement.

The clean-room author (stage 5) must not see source-textbook prose. Three layers:
  1) input plumbing — orchestrator constructs the Stage 5 input from a fixed allow-list.
  2) prompt instruction — the prompt opens with a refusal directive.
  3) runtime check — this module scans the Stage 5 input bundle for source 5-grams.

A breach raises WallBreachError and halts the pipeline.
"""
from __future__ import annotations
import hashlib, json, sqlite3, re
from pathlib import Path
from typing import Iterable


class WallBreachError(RuntimeError):
    pass


STAGE5_ALLOWED_KEYS = {
    "02_concept_graph", "04_5_reconciliation",
    "voice_core", "voice", "playbook", "cultural_context", "values",
    "fingerprints", "humanized_writing", "config",
    "title_metadata", "run_metadata",
}

STAGE5_FORBIDDEN_PATH_FRAGMENTS = ("01_ingestion", "/corpus/", "\\corpus\\", "source_pdf")


def assert_inputs_clean(stage5_input: dict, source_paths: Iterable[Path] = ()) -> None:
    """Refuse any key not on the allow-list, and any value that points at the source."""
    bad_keys = set(stage5_input) - STAGE5_ALLOWED_KEYS
    if bad_keys:
        raise WallBreachError(f"Stage 5 input contains forbidden keys: {sorted(bad_keys)}")
    flat = json.dumps(stage5_input, default=str)
    for frag in STAGE5_FORBIDDEN_PATH_FRAGMENTS:
        if frag in flat:
            raise WallBreachError(f"Stage 5 input references forbidden path fragment: {frag!r}")
    for sp in source_paths:
        if str(sp) in flat:
            raise WallBreachError(f"Stage 5 input references source path: {sp}")


def hash_inputs(stage5_input: dict) -> dict[str, str]:
    """SHA-256 each input value. Recorded to provenance for legal evidence."""
    out = {}
    for k, v in stage5_input.items():
        payload = v if isinstance(v, (str, bytes)) else json.dumps(v, sort_keys=True, default=str)
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        out[k] = hashlib.sha256(payload).hexdigest()
    return out


_TOK = re.compile(r"\w+")


def _ngrams(text: str, n: int) -> set[tuple[str, ...]]:
    toks = [t.lower() for t in _TOK.findall(text)]
    return {tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)}


def scan_for_source_overlap(
    stage5_input: dict,
    ngram_db: Path,
    n: int = 5,
    carve_outs: Iterable[str] = (),
) -> dict:
    """Scan stage 5's input for n-grams that exist in the source corpus.

    Returns a report; non-carve-out matches are violations.
    """
    blob = json.dumps(stage5_input, default=str)
    candidates = _ngrams(blob, n)
    if not candidates:
        return {"violations": [], "carve_outs": [], "checked_ngrams": 0}

    carve = {tuple(c.lower().split()) for c in carve_outs if len(c.split()) == n}
    matches: list[tuple[str, ...]] = []
    if ngram_db.exists():
        conn = sqlite3.connect(ngram_db)
        cur = conn.cursor()
        for cand in candidates:
            row = cur.execute("SELECT 1 FROM ngrams WHERE n=? AND text=? LIMIT 1",
                              (n, " ".join(cand))).fetchone()
            if row:
                matches.append(cand)
        conn.close()

    violations = [m for m in matches if m not in carve]
    carve_outs_hit = [m for m in matches if m in carve]
    return {
        "violations": [" ".join(m) for m in violations],
        "carve_outs":  [" ".join(m) for m in carve_outs_hit],
        "checked_ngrams": len(candidates),
        "ngram_db": str(ngram_db),
    }


def write_wall_report(run_dir: Path, report: dict, input_hashes: dict) -> Path:
    p = run_dir / "provenance" / "chinese_wall_report.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"report": report, "input_hashes": input_hashes}, indent=2))
    return p
