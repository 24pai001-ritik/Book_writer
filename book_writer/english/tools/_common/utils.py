"""
Common utilities shared across pipeline tools.

This module is imported by both English and Hindi tools for:
  - Schema validation
  - Hash computation
  - Timestamp formatting
  - JSON loading with NFC normalization
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path


# ---- Hashing ---------------------------------------------------------------

def sha256_string(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_json_canonical(obj) -> str:
    """Stable canonical JSON hash."""
    s = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256_string(s)


# ---- Timestamps ------------------------------------------------------------

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---- JSON I/O with NFC normalization ---------------------------------------

def load_json(path: Path, *, normalize_strings: bool = True) -> dict:
    """Load JSON. By default, NFC-normalises all string values."""
    text = path.read_text(encoding="utf-8")
    if normalize_strings:
        text = unicodedata.normalize("NFC", text)
    return json.loads(text)


def write_json(obj, path: Path, *, indent: int = 2) -> None:
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=indent),
        encoding="utf-8",
    )


# ---- Schema validation -----------------------------------------------------

def validate_against_schema(obj: dict, schema_path: Path) -> tuple[bool, list[str]]:
    """
    Validate `obj` against the JSON Schema at `schema_path`.

    Production: pip install jsonschema; use jsonschema.validate. This stub
    does a minimal "required-keys present" check.
    """
    schema = load_json(schema_path, normalize_strings=False)
    failures: list[str] = []

    required = schema.get("required", [])
    for key in required:
        if key not in obj:
            failures.append(f"MISSING_REQUIRED_KEY: {key}")

    schema_version = schema.get("$id") or schema.get("schema") or schema.get("title")
    obj_schema = obj.get("schema")
    if schema_version and obj_schema and schema_version != obj_schema:
        # Be lenient; many of our specs use shortened version strings
        if schema_version.split("-")[0] != (obj_schema.split("-")[0] if obj_schema else ""):
            failures.append(f"SCHEMA_VERSION_MISMATCH: object {obj_schema} vs schema {schema_version}")

    return len(failures) == 0, failures


# ---- File flatten helper ---------------------------------------------------

def flatten_string_values(obj) -> str:
    """Recursively flatten a JSON object to a single string for n-gram scanning."""
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        return "\n".join(flatten_string_values(v) for v in obj.values())
    if isinstance(obj, list):
        return "\n".join(flatten_string_values(item) for item in obj)
    return ""
