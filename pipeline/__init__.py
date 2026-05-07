"""Unified chapter pipeline. Math, Science, Social Science share this core."""
from __future__ import annotations
import os
from pathlib import Path


def _load_env_once() -> None:
    env = Path(__file__).resolve().parent.parent / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k = k.strip(); v = v.strip().strip('"').strip("'")
        if k == "GOOGLE_APPLICATION_CREDENTIALS" and v:
            p = Path(v)
            if not p.is_absolute():
                p = Path(__file__).resolve().parent.parent / v
            if p.exists():
                v = str(p)
        os.environ.setdefault(k, v)


_load_env_once()

