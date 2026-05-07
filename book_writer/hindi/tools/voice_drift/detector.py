"""Hindi voice drift detector — wraps English implementation with language='hindi'."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from english.tools.voice_drift.detector import (  # noqa: F401, E402
    detect_voice_drift,
    VoiceDriftReport,
    parse_exemplars,
    compute_stylometric_features,
)
