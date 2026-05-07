"""Hindi common utils — same as English."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3]))

from english.tools._common.utils import (  # noqa: E402, F401
    sha256_string,
    sha256_bytes,
    sha256_file,
    sha256_json_canonical,
    now_iso,
    load_json,
    write_json,
    validate_against_schema,
    flatten_string_values,
)
