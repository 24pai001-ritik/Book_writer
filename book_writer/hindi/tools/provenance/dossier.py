"""
Hindi provenance — same module as English. Imports from english/tools/provenance/dossier.py.

This file exists so the Hindi orchestrator can do:
    from hindi.tools.provenance.dossier import ProvenanceDossier
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3]))

from english.tools.provenance.dossier import (  # noqa: E402, F401
    ProvenanceDossier,
    AgentInvocation,
    HumanReviewer,
    sha256_file,
    sha256_string,
    sha256_json,
    write_dossier,
    load_dossier,
    compute_weekly_merkle_root,
    anchor_to_opentimestamps,
    verify_ots_proof,
)
