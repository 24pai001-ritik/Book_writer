"""Compliance validators. Each module exports `check(run_dir, cfg) -> Verdict`."""
from dataclasses import dataclass, field


@dataclass
class Verdict:
    name: str
    status: str                 # PASS | WARN | FAIL
    detail: str = ""
    findings: list = field(default_factory=list)
