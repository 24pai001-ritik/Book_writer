"""RunState — the durable record of one chapter run."""
from __future__ import annotations
import json, time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

STAGES = [
    "01_ingestion",
    "02_concept_extractor",
    "03_asset_cataloger",
    "04_asset_concept_mapper",
    "04_5_asset_reconciler",
    "05_clean_room_author",
    "06_example_generator",
    "07_compliance_auditor",
    "07_5_designer",
    "07_8_ncert_mapper",
    "08_designer",
]


@dataclass
class RunState:
    run_id: str
    subject: str
    class_num: int
    chapter_num: int
    run_dir: Path
    started_at: float = field(default_factory=time.time)
    stage_status: dict[str, str] = field(default_factory=dict)
    stage_outputs: dict[str, str] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    @property
    def metadata_path(self) -> Path:
        return self.run_dir / "provenance" / "run_metadata.json"

    def mark(self, stage: str, status: str, output: str | None = None) -> None:
        self.stage_status[stage] = status
        if output:
            self.stage_outputs[stage] = output
        self.save()

    def save(self) -> None:
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        d = asdict(self)
        d["run_dir"] = str(self.run_dir)
        self.metadata_path.write_text(json.dumps(d, indent=2))

    @classmethod
    def load(cls, run_dir: Path) -> "RunState":
        meta = json.loads((run_dir / "provenance" / "run_metadata.json").read_text())
        meta["run_dir"] = Path(meta["run_dir"])
        return cls(**meta)
