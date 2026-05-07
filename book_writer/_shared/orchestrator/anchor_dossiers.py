"""
OpenTimestamps weekly anchoring batch (V4).

Collects all provenance_dossier.json files written within a week, computes
a Merkle root over their hashes, submits the root to OTS for Bitcoin
anchoring. The single anchor proves the existence-and-state of every
dossier under that week without paying per-chunk Bitcoin fees.

Run weekly via cron:
    0 6 * * 1 cd /opt/reasonify && python -m _shared.orchestrator.anchor_dossiers \\
        --runs-root runs/ --output anchors/

Output:
    anchors/<YYYY-Www>_merkle_root.txt          (the Merkle root, anchored)
    anchors/<YYYY-Www>_merkle_root.txt.ots      (OTS proof — verifiable later)
    anchors/<YYYY-Www>_anchor_manifest.json     (which dossiers, what hashes)

The OTS proof is "pending" for ~1-3 hours until Bitcoin confirms; afterwards
verification is permanent and tamper-evident.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def merkle_root(leaves: list[str]) -> str:
    """Compute simple SHA-256 binary Merkle root over a list of hex hashes."""
    if not leaves:
        return ""
    layer = [bytes.fromhex(h) for h in leaves]
    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])  # duplicate last for odd count
        layer = [
            hashlib.sha256(layer[i] + layer[i + 1]).digest()
            for i in range(0, len(layer), 2)
        ]
    return layer[0].hex()


def collect_dossiers(runs_root: Path, since: datetime, until: datetime) -> list[Path]:
    """Walk runs_root for provenance_dossier.json modified within window."""
    dossiers = []
    for dossier_path in runs_root.rglob("provenance_dossier.json"):
        try:
            mtime = datetime.fromtimestamp(
                dossier_path.stat().st_mtime, tz=timezone.utc
            )
            if since <= mtime < until:
                dossiers.append(dossier_path)
        except OSError:
            continue
    return sorted(dossiers)


def ots_stamp(file_path: Path) -> dict:
    """Run `ots stamp <file>` and return status dict."""
    try:
        result = subprocess.run(
            ["ots", "stamp", str(file_path)],
            capture_output=True, text=True, timeout=180,
        )
        if result.returncode == 0:
            return {"status": "OTS_SUBMITTED", "stdout": result.stdout.strip()}
        return {"status": "OTS_SUBMISSION_FAILED",
                "stderr": result.stderr.strip(),
                "returncode": result.returncode}
    except FileNotFoundError:
        return {"status": "OTS_CLI_NOT_INSTALLED",
                "note": "Install: pip install opentimestamps-client"}
    except subprocess.TimeoutExpired:
        return {"status": "OTS_TIMEOUT"}


def anchor_week(
    runs_root: Path,
    output_dir: Path,
    *,
    week_offset: int = 0,
    skip_ots: bool = False,
) -> Path:
    """Anchor one week's dossiers."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # Compute week window
    now = datetime.now(timezone.utc)
    monday = now - timedelta(days=now.weekday())
    week_start = (monday.replace(hour=0, minute=0, second=0, microsecond=0)
                  - timedelta(weeks=week_offset))
    week_end = week_start + timedelta(weeks=1)
    week_id = week_start.strftime("%Y-W%V")

    # Collect dossiers
    dossiers = collect_dossiers(runs_root, week_start, week_end)
    if not dossiers:
        print(f"[anchor_dossiers] No dossiers in week {week_id} — nothing to anchor.")
        return output_dir / f"{week_id}_anchor_manifest.json"

    # Hash each dossier
    leaves = []
    leaf_records = []
    for d in dossiers:
        h = file_sha256(d)
        leaves.append(h)
        leaf_records.append({
            "path": str(d.relative_to(runs_root) if d.is_relative_to(runs_root) else d),
            "sha256": h,
            "size_bytes": d.stat().st_size,
            "mtime": datetime.fromtimestamp(d.stat().st_mtime, tz=timezone.utc).isoformat(),
        })

    # Compute Merkle root
    root = merkle_root(leaves)

    # Write Merkle root file (this is what OTS stamps)
    root_file = output_dir / f"{week_id}_merkle_root.txt"
    root_file.write_text(root, encoding="utf-8")

    # Run ots stamp unless skipped
    if skip_ots:
        ots_status = {"status": "SKIPPED_BY_FLAG"}
    else:
        ots_status = ots_stamp(root_file)
    proof_file = output_dir / f"{week_id}_merkle_root.txt.ots"

    # Write manifest
    manifest = {
        "schema": "ots-anchor-manifest-1.0",
        "week_id": week_id,
        "week_start": week_start.isoformat(),
        "week_end": week_end.isoformat(),
        "anchored_at": datetime.now(timezone.utc).isoformat(),
        "dossier_count": len(dossiers),
        "leaves": leaf_records,
        "merkle_root": root,
        "merkle_root_path": str(root_file.relative_to(output_dir)),
        "ots_proof_path": (str(proof_file.relative_to(output_dir))
                           if proof_file.exists() else None),
        "ots_status": ots_status,
    }
    manifest_path = output_dir / f"{week_id}_anchor_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"[anchor_dossiers] Anchored {len(dossiers)} dossier(s) for week {week_id}.")
    print(f"  Merkle root: {root}")
    print(f"  Manifest:    {manifest_path}")
    print(f"  OTS status:  {ots_status.get('status')}")
    return manifest_path


# ---- CLI ------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(description="OpenTimestamps weekly dossier anchoring.")
    p.add_argument("--runs-root", required=True, help="Root of all runs/ directories")
    p.add_argument("--output", required=True, help="Output directory for anchor artifacts")
    p.add_argument("--week-offset", type=int, default=0,
                   help="0=current week, 1=last week, etc.")
    p.add_argument("--skip-ots", action="store_true",
                   help="Compute Merkle root only, skip OTS submission")
    args = p.parse_args()

    manifest = anchor_week(
        runs_root=Path(args.runs_root),
        output_dir=Path(args.output),
        week_offset=args.week_offset,
        skip_ots=args.skip_ots,
    )
    if not manifest.exists():
        sys.exit(0)  # Empty week — not an error
    sys.exit(0)


if __name__ == "__main__":
    main()
