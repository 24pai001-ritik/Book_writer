"""
Provenance dossier + OpenTimestamps anchoring (shared by English + Hindi).

Per-chunk provenance creates the legal audit trail. Every chunk shipped
must have a complete dossier including:
  - Per-agent input/output hashes
  - Model versions, params, seeds
  - Context-window hashes (proves no NCERT prose in Agent 5 context)
  - Reviewer signatures
  - OpenTimestamps Bitcoin anchor proof

OpenTimestamps anchoring runs weekly as a batch, not per-chunk (Bitcoin
anchoring is rate-limited and batching is fine for legal purposes).
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from pathlib import Path


# ---- Hashing ---------------------------------------------------------------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_string(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha256_json(obj) -> str:
    """Stable JSON hash (sorted keys, deterministic separators)."""
    serialized = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256_string(serialized)


# ---- Provenance schema -----------------------------------------------------

@dataclass
class AgentInvocation:
    agent_id: str  # "01_literary_ingestion", "05_clean_room_literary_author", etc.
    model: str = ""  # "claude-opus-4-7", "gemini-2.5-pro", etc.
    params: dict = field(default_factory=dict)  # temperature, top_p, seed
    input_hash: str = ""  # sha256 of all input file contents concatenated
    output_hash: str = ""  # sha256 of generated output
    context_window_hash: str = ""  # sha256 of full LLM context (proves wall integrity)
    context_contains_ncert_text: bool = False  # MUST be false for Agent 5 IN_COPYRIGHT
    timestamp: str = ""
    duration_seconds: float = 0.0


@dataclass
class HumanReviewer:
    reviewer_id: str
    role: str  # "subject_expert" | "pedagogue" | "voice_editor" | "cultural_sensitivity" | "senior_editor" | "moral_rights_specialist"
    signed_at: str
    signature_hash: str  # sha256 of (reviewer_id + chunk_hash + signed_at)


@dataclass
class ProvenanceDossier:
    schema: str = "provenance-1.0"
    chunk_id: str = ""
    chunk_hash: str = ""
    ncert_chapter_ref: dict = field(default_factory=dict)
    ncert_edition: str = ""
    mode: str = ""  # PD | IN_COPYRIGHT | HUMAN_REVIEW
    language: str = ""  # english | hindi

    agents: list[AgentInvocation] = field(default_factory=list)
    audit_report_hash: str = ""

    pd_source: dict = field(default_factory=dict)  # for PD mode: source URL, sha256, OTS proof
    human_reviewers: list[HumanReviewer] = field(default_factory=list)

    weekly_ots_anchor: dict = field(default_factory=dict)  # batch reference

    created_at: str = ""
    shipped_at: str | None = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @classmethod
    def new(cls, chunk_id: str, language: str, mode: str) -> "ProvenanceDossier":
        return cls(
            chunk_id=chunk_id,
            language=language,
            mode=mode,
            created_at=datetime.now(timezone.utc).isoformat(),
        )


# ---- Per-chunk dossier writing ---------------------------------------------

def write_dossier(dossier: ProvenanceDossier, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"provenance_{dossier.chunk_id}.json"
    out_path.write_text(dossier.to_json(), encoding="utf-8")
    return out_path


def load_dossier(path: Path) -> ProvenanceDossier:
    data = json.loads(path.read_text(encoding="utf-8"))
    # Deserialize nested dataclasses
    agents = [AgentInvocation(**a) for a in data.get("agents", [])]
    reviewers = [HumanReviewer(**r) for r in data.get("human_reviewers", [])]
    data["agents"] = agents
    data["human_reviewers"] = reviewers
    return ProvenanceDossier(**data)


# ---- Weekly OpenTimestamps anchoring ---------------------------------------

def compute_weekly_merkle_root(dossier_paths: list[Path]) -> str:
    """
    Compute a deterministic merkle-style hash over all dossiers in a week.
    Production: actual merkle tree. For now, sorted concatenation.
    """
    chunk_hashes = []
    for path in sorted(dossier_paths):
        dossier = load_dossier(path)
        chunk_hashes.append(dossier.chunk_hash)
    combined = "\n".join(sorted(chunk_hashes))
    return sha256_string(combined)


def anchor_to_opentimestamps(merkle_root: str, out_dir: Path) -> dict:
    """
    Submit the weekly merkle root to OpenTimestamps for Bitcoin anchoring.

    Requires `ots` CLI (opentimestamps-client) installed:
        pip install opentimestamps-client

    Returns the proof metadata. Bitcoin confirmation takes 1-3 hours; the
    proof can be verified later.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    week_id = datetime.now(timezone.utc).strftime("%Y-W%V")
    root_file = out_dir / f"{week_id}_merkle_root.txt"
    root_file.write_text(merkle_root, encoding="utf-8")

    proof_file = out_dir / f"{week_id}_merkle_root.txt.ots"

    try:
        # Submit to OTS calendar servers
        result = subprocess.run(
            ["ots", "stamp", str(root_file)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0:
            return {
                "status": "OTS_SUBMISSION_FAILED",
                "stderr": result.stderr,
                "merkle_root": merkle_root,
                "week_id": week_id,
            }
    except FileNotFoundError:
        # ots CLI not installed — Phase 0 dev mode
        return {
            "status": "OTS_CLI_NOT_INSTALLED",
            "note": "Install opentimestamps-client. Phase 0 setup item.",
            "merkle_root": merkle_root,
            "week_id": week_id,
        }
    except subprocess.TimeoutExpired:
        return {
            "status": "OTS_TIMEOUT",
            "merkle_root": merkle_root,
            "week_id": week_id,
        }

    return {
        "status": "OTS_SUBMITTED",
        "week_id": week_id,
        "merkle_root": merkle_root,
        "merkle_root_file": str(root_file),
        "proof_file": str(proof_file),
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "calendars": ["alice.btc.calendar.opentimestamps.org",
                      "bob.btc.calendar.opentimestamps.org",
                      "finney.calendar.eternitywall.com"],
        "note": "Bitcoin confirmation takes 1-3 hours. Run `ots verify` later to upgrade proof.",
    }


def verify_ots_proof(proof_file: Path) -> dict:
    """Verify an OTS proof. Run periodically to upgrade unconfirmed proofs."""
    try:
        result = subprocess.run(
            ["ots", "verify", str(proof_file)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        return {
            "status": "VERIFIED" if result.returncode == 0 else "PENDING",
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
    except FileNotFoundError:
        return {"status": "OTS_CLI_NOT_INSTALLED"}


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Provenance and OTS operations.")
    sub = p.add_subparsers(dest="cmd", required=True)

    s_init = sub.add_parser("init", help="Initialize a new provenance dossier")
    s_init.add_argument("--chunk-id", required=True)
    s_init.add_argument("--language", required=True, choices=["english", "hindi"])
    s_init.add_argument("--mode", required=True, choices=["PD", "IN_COPYRIGHT", "HUMAN_REVIEW"])
    s_init.add_argument("--out-dir", required=True)

    s_anchor = sub.add_parser("anchor-weekly", help="Compute merkle root and submit to OTS")
    s_anchor.add_argument("--dossiers-dir", required=True, help="Directory containing this week's provenance JSONs")
    s_anchor.add_argument("--out-dir", required=True, help="Where to write the OTS proof")

    s_verify = sub.add_parser("verify", help="Verify an OTS proof")
    s_verify.add_argument("--proof-file", required=True)

    args = p.parse_args()

    if args.cmd == "init":
        d = ProvenanceDossier.new(args.chunk_id, args.language, args.mode)
        path = write_dossier(d, Path(args.out_dir))
        print(f"Wrote {path}")
    elif args.cmd == "anchor-weekly":
        dossier_paths = sorted(Path(args.dossiers_dir).glob("provenance_*.json"))
        if not dossier_paths:
            print("No dossiers found.")
            exit(1)
        root = compute_weekly_merkle_root(dossier_paths)
        result = anchor_to_opentimestamps(root, Path(args.out_dir))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.cmd == "verify":
        result = verify_ots_proof(Path(args.proof_file))
        print(json.dumps(result, ensure_ascii=False, indent=2))
