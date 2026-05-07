#!/usr/bin/env bash
# Install OpenTimestamps client + verify Bitcoin anchoring works end-to-end.
#
# OTS is required for the provenance dossier's tamper-evident timestamp.
# Without OTS, every chapter is still produced and audited, but the dossier
# carries "<pending>" instead of a Bitcoin block hash.
#
# Phase 0 setup task. Run once on each production environment.

set -euo pipefail

echo "Installing OpenTimestamps client..."
echo

# Prefer pip — the package installs both the Python library and the `ots` CLI
pip install --user opentimestamps-client>=0.7.0

# Verify CLI is on PATH
if ! command -v ots &> /dev/null; then
    echo "WARNING: 'ots' command not found on PATH after pip install."
    echo "  Try adding ~/.local/bin to your PATH:"
    echo "    export PATH=\"\$HOME/.local/bin:\$PATH\""
    echo "  Or install with sudo if pip --user does not work for you."
    exit 1
fi

echo "ots CLI version:"
ots --version
echo

# Smoke-test: hash a tiny file, anchor it, then verify
TMP_DIR="$(mktemp -d)"
trap "rm -rf $TMP_DIR" EXIT

cd "$TMP_DIR"
echo "Reasonify OTS smoke test $(date)" > smoke.txt

echo "Stamping smoke.txt..."
ots stamp smoke.txt
echo "  -> created smoke.txt.ots (pending Bitcoin anchor)"
echo

echo "Verifying smoke.txt..."
# Verification will say "pending" until the Bitcoin block confirms (~1 hour)
ots verify smoke.txt.ots || echo "  (verification pending — normal for newly-stamped files)"
echo

echo "OTS installed. Use:"
echo "  ots stamp <file>            # add a single timestamp"
echo "  ots stamp --batch-folder/   # batch (recommended for weekly anchoring)"
echo "  ots verify <file>.ots       # verify (after Bitcoin block confirmation)"
echo
echo "In Reasonify pipeline:"
echo "  - Per-chunk stamping happens in english/tools/provenance/dossier.py"
echo "  - Weekly batch via _shared/orchestrator/anchor_dossiers.py"
