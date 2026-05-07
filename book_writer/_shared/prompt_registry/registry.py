"""
Prompt-template registry (V4).

Stores agent prompts as version-tagged template files instead of inline
constants in agent_*.py. This enables:

  - Rollback: revert to a previous version when a tuned prompt regresses
  - A/B testing: run agent_id="05_clean_room_author" with two prompt versions
    in parallel batches, compare audit pass-rates
  - Audit trail: provenance dossier records which prompt version produced
    each chunk
  - Prompt diff: see exactly what changed between two versions

Storage layout:
    _shared/prompt_registry/
      agent_05_clean_room_author/
        v1.0.0.md                # The template; double curly braces for literal {}
        v1.1.0.md
        v1.2.0-experiment-tighter-voice.md
        manifest.json             # version registry + active version + history

Usage from an agent:
    from _shared.prompt_registry.registry import get_prompt
    prompt_text = get_prompt(agent_id="05_clean_room_author", version="active")

Or for an experiment:
    prompt_text = get_prompt(agent_id="05_clean_room_author",
                              version="v1.2.0-experiment-tighter-voice")

The prompt template uses .format()-style placeholders. Agents prepare
their inputs dict and call prompt_text.format(**inputs) as usual.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

REGISTRY_ROOT = Path(__file__).parent
ENV_VERSION_OVERRIDE = "REASONIFY_PROMPT_VERSION"  # e.g. REASONIFY_PROMPT_VERSION_05_CLEAN_ROOM_AUTHOR=v1.1.0


def _agent_dir(agent_id: str) -> Path:
    return REGISTRY_ROOT / agent_id


def _manifest_path(agent_id: str) -> Path:
    return _agent_dir(agent_id) / "manifest.json"


def _load_manifest(agent_id: str) -> dict:
    p = _manifest_path(agent_id)
    if not p.exists():
        return {"agent_id": agent_id, "active_version": None, "versions": [],
                "history": []}
    return json.loads(p.read_text(encoding="utf-8"))


def _save_manifest(agent_id: str, manifest: dict):
    p = _manifest_path(agent_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def list_versions(agent_id: str) -> list[str]:
    """All versions registered for this agent."""
    return _load_manifest(agent_id).get("versions", [])


def get_active_version(agent_id: str) -> str | None:
    """The currently-active version. Env override wins over manifest."""
    env_key = f"{ENV_VERSION_OVERRIDE}_{agent_id.upper()}"
    if env_key in os.environ:
        return os.environ[env_key]
    return _load_manifest(agent_id).get("active_version")


def get_prompt(*, agent_id: str, version: str = "active") -> str:
    """Return the raw prompt template text. Caller does the .format()."""
    if version == "active":
        v = get_active_version(agent_id)
        if v is None:
            raise FileNotFoundError(
                f"No active version registered for agent_id={agent_id!r}. "
                f"Use register_version() first or set {ENV_VERSION_OVERRIDE}_{agent_id.upper()}."
            )
        version = v
    p = _agent_dir(agent_id) / f"{version}.md"
    if not p.exists():
        raise FileNotFoundError(f"Prompt version not found: {p}")
    return p.read_text(encoding="utf-8")


def register_version(
    *,
    agent_id: str,
    version: str,
    prompt_text: str,
    notes: str = "",
    set_active: bool = False,
) -> dict:
    """Add a new version to the registry."""
    _agent_dir(agent_id).mkdir(parents=True, exist_ok=True)
    (_agent_dir(agent_id) / f"{version}.md").write_text(prompt_text, encoding="utf-8")

    manifest = _load_manifest(agent_id)
    if version not in manifest["versions"]:
        manifest["versions"].append(version)
    history_entry = {
        "version": version,
        "registered_at": datetime.now(timezone.utc).isoformat(),
        "notes": notes,
        "char_count": len(prompt_text),
    }
    manifest.setdefault("history", []).append(history_entry)
    if set_active:
        prev_active = manifest.get("active_version")
        manifest["active_version"] = version
        manifest["history"].append({
            "event": "active_changed",
            "from": prev_active,
            "to": version,
            "at": datetime.now(timezone.utc).isoformat(),
        })
    _save_manifest(agent_id, manifest)
    return manifest


def set_active(*, agent_id: str, version: str) -> dict:
    """Switch the active version."""
    manifest = _load_manifest(agent_id)
    if version not in manifest.get("versions", []):
        raise ValueError(f"version {version!r} not registered for {agent_id!r}")
    prev = manifest.get("active_version")
    manifest["active_version"] = version
    manifest.setdefault("history", []).append({
        "event": "active_changed",
        "from": prev,
        "to": version,
        "at": datetime.now(timezone.utc).isoformat(),
    })
    _save_manifest(agent_id, manifest)
    return manifest


def diff_versions(*, agent_id: str, version_a: str, version_b: str) -> dict:
    """Return a structural diff between two versions."""
    import difflib
    a = get_prompt(agent_id=agent_id, version=version_a).splitlines(keepends=True)
    b = get_prompt(agent_id=agent_id, version=version_b).splitlines(keepends=True)
    diff = list(difflib.unified_diff(a, b, fromfile=version_a, tofile=version_b))
    return {
        "agent_id": agent_id,
        "version_a": version_a,
        "version_b": version_b,
        "char_count_a": sum(len(line) for line in a),
        "char_count_b": sum(len(line) for line in b),
        "lines_added": sum(1 for d in diff if d.startswith("+") and not d.startswith("+++")),
        "lines_removed": sum(1 for d in diff if d.startswith("-") and not d.startswith("---")),
        "unified_diff": "".join(diff),
    }


# ---- CLI ------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Prompt registry CLI.")
    sub = p.add_subparsers(dest="command", required=True)

    pl = sub.add_parser("list", help="List versions for an agent")
    pl.add_argument("--agent-id", required=True)

    pa = sub.add_parser("active", help="Show active version")
    pa.add_argument("--agent-id", required=True)

    ps = sub.add_parser("show", help="Print a prompt")
    ps.add_argument("--agent-id", required=True)
    ps.add_argument("--version", default="active")

    pd = sub.add_parser("diff", help="Diff two versions")
    pd.add_argument("--agent-id", required=True)
    pd.add_argument("--version-a", required=True)
    pd.add_argument("--version-b", required=True)

    pr = sub.add_parser("register", help="Register a new version from a file")
    pr.add_argument("--agent-id", required=True)
    pr.add_argument("--version", required=True)
    pr.add_argument("--from-file", required=True)
    pr.add_argument("--notes", default="")
    pr.add_argument("--set-active", action="store_true")

    psa = sub.add_parser("set-active", help="Set active version")
    psa.add_argument("--agent-id", required=True)
    psa.add_argument("--version", required=True)

    args = p.parse_args()

    if args.command == "list":
        for v in list_versions(args.agent_id):
            print(v)
    elif args.command == "active":
        print(get_active_version(args.agent_id) or "(none)")
    elif args.command == "show":
        print(get_prompt(agent_id=args.agent_id, version=args.version))
    elif args.command == "diff":
        d = diff_versions(agent_id=args.agent_id,
                          version_a=args.version_a,
                          version_b=args.version_b)
        print(d["unified_diff"])
    elif args.command == "register":
        text = Path(args.from_file).read_text(encoding="utf-8")
        register_version(agent_id=args.agent_id, version=args.version,
                         prompt_text=text, notes=args.notes, set_active=args.set_active)
        print(f"Registered {args.agent_id}/{args.version}")
    elif args.command == "set-active":
        set_active(agent_id=args.agent_id, version=args.version)
        print(f"Active version for {args.agent_id} set to {args.version}")
