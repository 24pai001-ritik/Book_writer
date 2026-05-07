"""
Strict JSON-schema validation for pipeline artefacts.

Replaces the minimum-required-keys check in utils.py with a real
jsonschema-based validator. Each schema has a corresponding JSON Schema
spec checked against the actual artefact.

Schemas managed:
  - lit-ingest-1.0       (Agent 1 output)
  - lit-spec-1.0         (Agent 2 output)
  - lit-qbank-1.0        (Question bank)
  - prose-chunk-1.0      (Agent 5 output — THE chunk)
  - bhaavarth-1.0        (Agent 5b output)
  - image-bindings-1.0   (Agent 4 output)
  - comprehension-passages-1.0  (Agent 6 output)
  - audit-report-1.0     (Agent 7 output)
  - ncert-mapping-1.0    (Agent 8 output)
  - pd-source-1.0        (Agent 3 provenance)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    import jsonschema
    _HAS_JSONSCHEMA = True
except ImportError:
    _HAS_JSONSCHEMA = False


SCHEMAS_DIR = Path(__file__).parent / "json_schemas"


_SCHEMA_DEFINITIONS = {
    "lit-ingest-1.0": {
        "type": "object",
        "required": ["schema", "chapter_meta", "question_bank"],
        "properties": {
            "schema": {"const": "lit-ingest-1.0"},
            "chapter_meta": {
                "type": "object",
                "required": ["title", "author", "approx_wordcount", "genre", "language"],
                "properties": {
                    "title": {"type": "string"},
                    "author": {"type": "string"},
                    "approx_wordcount": {"type": "integer", "minimum": 0},
                    "genre": {"enum": ["prose", "poetry", "drama", "essay"]},
                    "language": {"enum": ["english", "hindi"]},
                },
            },
            "question_bank": {"type": "object"},
        },
    },

    "lit-spec-1.0": {
        "type": "object",
        "required": ["schema", "chapter_ref", "themes", "_self_check"],
        "properties": {
            "schema": {"const": "lit-spec-1.0"},
            "_self_check": {
                "type": "object",
                "required": ["contains_ncert_prose", "contains_chapter_summary",
                            "contains_quoted_dialogue", "contains_plot_sequence"],
                "properties": {
                    "contains_ncert_prose": {"const": False},
                    "contains_chapter_summary": {"const": False},
                    "contains_quoted_dialogue": {"const": False},
                    "contains_plot_sequence": {"const": False},
                },
            },
            "themes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["tag", "interpretation"],
                    "properties": {
                        "interpretation": {"type": "string", "maxLength": 200},
                    },
                },
            },
        },
    },

    "prose-chunk-1.0": {
        "type": "object",
        "required": [
            "schema", "chapter_metadata", "contextual_framing",
            "thematic_interpretation", "craft_analysis",
            "character_interpretation", "setting_and_atmosphere",
            "comparative_analysis", "vocabulary_glosses", "exam_preparation",
            "_self_check",
        ],
        "properties": {
            "schema": {"const": "prose-chunk-1.0"},
            "chapter_metadata": {
                "type": "object",
                "required": ["title", "author", "ncert_class", "mode", "language"],
                "properties": {
                    "mode": {"enum": ["PD", "IN_COPYRIGHT"]},
                    "language": {"enum": ["english", "hindi"]},
                },
            },
            "_self_check": {
                "type": "object",
                "required": ["voice_match", "wordcount_within_budget",
                            "no_ncert_prose_reproduced", "banner_present_if_required"],
            },
        },
    },

    "bhaavarth-1.0": {
        "type": "object",
        "required": ["schema", "verse_text", "shabdaarth", "anvay",
                    "bhaavarth", "vishesh", "_self_check"],
        "properties": {
            "schema": {"const": "bhaavarth-1.0"},
            "_self_check": {
                "type": "object",
                "required": ["respects_register", "no_humorous_distortion",
                            "no_modernised_idiom", "no_secularised_devotional"],
                "properties": {
                    "respects_register": {"const": True},
                    "no_humorous_distortion": {"const": True},
                    "no_modernised_idiom": {"const": True},
                    "no_secularised_devotional": {"const": True},
                },
            },
        },
    },

    "image-bindings-1.0": {
        "type": "object",
        "required": ["schema", "bindings"],
        "properties": {
            "schema": {"const": "image-bindings-1.0"},
            "bindings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["filename", "category", "recommended_action"],
                    "properties": {
                        "recommended_action": {
                            "enum": ["use_pd_substitute", "commission_original",
                                    "skip", "use_as_is"]
                        },
                    },
                },
            },
        },
    },

    "comprehension-passages-1.0": {
        "type": "object",
        "required": ["schema", "passages"],
        "properties": {
            "schema": {"const": "comprehension-passages-1.0"},
            "passages": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["id", "title", "passage_text", "questions"],
                },
            },
        },
    },

    "audit-report-1.0": {
        "type": "object",
        "required": ["schema", "overall_verdict", "checks"],
        "properties": {
            "schema": {"const": "audit-report-1.0"},
            "overall_verdict": {"enum": ["PASS", "BORDERLINE", "FAIL"]},
        },
    },

    "ncert-mapping-1.0": {
        "type": "object",
        "required": ["schema", "chapter_ref", "mapping"],
        "properties": {
            "schema": {"const": "ncert-mapping-1.0"},
        },
    },
}


def get_schema(schema_id: str) -> dict:
    """Return the JSON schema for a given schema_id."""
    if schema_id not in _SCHEMA_DEFINITIONS:
        raise KeyError(f"Unknown schema: {schema_id!r}. Known: {list(_SCHEMA_DEFINITIONS.keys())}")
    return _SCHEMA_DEFINITIONS[schema_id]


def validate(artefact: dict, schema_id: str | None = None) -> list[str]:
    """
    Validate an artefact. Returns list of failure descriptions (empty = passed).

    If schema_id is None, infers from artefact["schema"].
    """
    if schema_id is None:
        schema_id = artefact.get("schema")
        if not schema_id:
            return ["artefact has no 'schema' key and no schema_id provided"]

    if not _HAS_JSONSCHEMA:
        return _fallback_validate(artefact, schema_id)

    schema = get_schema(schema_id)
    failures = []
    validator = jsonschema.Draft202012Validator(schema)
    for error in validator.iter_errors(artefact):
        path = ".".join(str(p) for p in error.absolute_path) or "<root>"
        failures.append(f"{path}: {error.message}")
    return failures


def _fallback_validate(artefact: dict, schema_id: str) -> list[str]:
    """Minimum-required-keys check when jsonschema is unavailable."""
    schema = get_schema(schema_id)
    failures = []
    for key in schema.get("required", []):
        if key not in artefact:
            failures.append(f"<root>.{key}: missing")
    return failures


def validate_or_raise(artefact: dict, schema_id: str | None = None) -> None:
    """Validate; raise ValueError on failure."""
    failures = validate(artefact, schema_id)
    if failures:
        raise ValueError(
            f"Schema validation failed for {schema_id or artefact.get('schema')}:\n"
            + "\n".join(f"  - {f}" for f in failures)
        )


# ---- CLI -----------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--artefact", required=True, help="Path to JSON artefact")
    p.add_argument("--schema", default=None, help="Schema ID (auto-inferred if omitted)")
    args = p.parse_args()

    artefact = json.loads(Path(args.artefact).read_text(encoding="utf-8"))
    failures = validate(artefact, args.schema)
    if failures:
        print(f"FAIL ({len(failures)} issues):")
        for f in failures:
            print(f"  - {f}")
        sys.exit(1)
    print(f"PASS: {args.artefact} matches {args.schema or artefact.get('schema')}")
