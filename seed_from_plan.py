"""Seed a pipeline run from a pre-built chapter plan JSON.

Takes a chapter plan JSON (the kind we author by hand for a curriculum) and
writes the artifacts for stages 01..04.5 directly, marking those stages
completed. The pipeline can then `resume <run_id>` and start from Stage 5
(the clean-room author).

What we keep from the plan
--------------------------
- Curriculum structure: modules -> segments -> topics
- Learning objectives per topic
- Image prompts per objective (passed through as `unmet_needs` so Stage 5
  can write figure-slot references and Stage 8 can render placeholders)
- Key terms (bare strings; we do not invent glosses)

What we DROP (NCERT-copy risk; would breach the Chinese wall at Stage 5)
-----------------------------------------------------------------------
- original_chunk           verbatim source text
- modified_chunk           authored prose paraphrasing source
- summary / brief_summary / detailed_summary
- important_points         often near-verbatim source
- concept_bullets          narrative sentences with dates

Usage
-----
    python seed_from_plan.py <plan.json>
    python seed_from_plan.py <plan.json> --title "After the Mauryas"

The run dir is created under
    subjects/<subject>/runs/c<class>_ch<chapter>_seeded_<timestamp>/

After seeding, run:
    python run_pipeline.py resume <run_id>

Stage 5 (clean-room author) sees only the curriculum skeleton + your
objectives + key terms. It writes everything else fresh.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from pipeline.runtime import state as state_mod  # noqa: E402


# ---------- helpers ----------

def _slug(s: str, max_len: int = 60) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return s[:max_len] or "x"


def _phase_for_objective(idx: int) -> str:
    # heuristic: first objective per topic is the hook; rest are bridge.
    return "hook" if idx == 0 else "bridge"


def _band_for_class(class_num: int) -> str:
    if class_num <= 6:
        return "5-6"
    if class_num <= 8:
        return "7-8"
    return "9-10"


# ---------- builders for each stage's artifact ----------

def build_01_ingestion(plan: dict) -> dict:
    """Minimal Stage 1 artifact. NO source paragraph text."""
    chapter_id = plan["chapter_id"]
    sections = []
    for module in plan.get("modules", []):
        for segment in module.get("segments", []):
            for topic in segment.get("topics", []):
                sections.append({
                    "heading": topic["topic_name"],
                    "subheadings": [],
                })
    return {
        "chapter_id": chapter_id,
        "source_word_count": 0,
        "sections": sections,
        "worked_examples_count": 0,
        "exercises_count": 0,
        "figures": [],
        "images": [],
        "_seeded_from_plan": True,
    }


def build_02_concept_graph(plan: dict, override_title: str | None) -> dict:
    """Concept graph with curriculum structure + learning objectives + key
    terms only. No source-paraphrasing prose, no glosses, no archetypes."""
    chapter_id = plan["chapter_id"]
    title_canonical = override_title or _safe_title(plan)

    concepts: list[dict] = []
    concept_order: list[str] = []
    key_terms_seen: dict[str, None] = {}

    for module in plan.get("modules", []):
        for segment in module.get("segments", []):
            for topic in segment.get("topics", []):
                topic_id = topic["topic_id"]
                concepts.append({
                    "id": topic_id,
                    "name": topic["topic_name"],
                    "definition_as_properties": [],
                    "prerequisites": list(topic.get("depends_on", [])),
                    "common_misconceptions": [],
                    "learning_objectives": [
                        obj["objective_text"]
                        for obj in topic.get("learning_objectives", [])
                    ],
                    "problem_archetypes": [],
                })
                concept_order.append(topic_id)
                for term in topic.get("key_terms", []):
                    key_terms_seen[term] = None

    return {
        "chapter_id": chapter_id,
        "title_canonical": title_canonical,
        "concepts": concepts,
        "concept_order": concept_order,
        "key_terms": [
            {"term": t, "gloss_as_properties": []}
            for t in key_terms_seen
        ],
        "scope_notes": "",
        "_seeded_from_plan": True,
    }


def build_03_asset_catalog(plan: dict) -> dict:
    """Empty asset catalog. We have no real image files."""
    return {
        "chapter_id": plan["chapter_id"],
        "assets": [],
        "stats": {"total": 0, "by_kind": {}},
        "_seeded_from_plan": True,
    }


def build_04_bindings(plan: dict, class_num: int) -> tuple[dict, list[dict]]:
    """No bindings (no real files). Image needs forwarded as unmet_needs with
    severity=preferred so Stage 4.5's gate does not halt the run.

    To keep the wall-scan blob lean, only the short example_title goes into
    the bindings file. The full image_prompt + scene description is stashed
    separately (see write_image_prompts_provenance) so the renderer/operator
    can read it without exposing source-overlapping prose to Stage 5.

    Returns (bindings_dict, image_prompts_list).
    """
    band = _band_for_class(class_num)
    cap_by_band = {"5-6": 18, "7-8": 22, "9-10": 26}
    cap = cap_by_band.get(band, 22)

    unmet_needs: list[dict] = []
    image_prompts: list[dict] = []
    for module in plan.get("modules", []):
        for segment in module.get("segments", []):
            for topic in segment.get("topics", []):
                topic_id = topic["topic_id"]
                for obj_idx, obj in enumerate(topic.get("learning_objectives", [])):
                    for ex in obj.get("image_examples", []):
                        title = ex.get("example_title") or "illustration"
                        unmet_needs.append({
                            "concept_id": topic_id,
                            "phase": _phase_for_objective(obj_idx),
                            "what_we_need": title,
                            "why_no_existing_asset_fits": (
                                "to be commissioned from image_prompt — see "
                                "provenance/image_prompts.json"
                            ),
                            "severity": "preferred",
                            "example_id": ex.get("example_id", ""),
                        })
                        image_prompts.append({
                            "example_id": ex.get("example_id", ""),
                            "concept_id": topic_id,
                            "objective_id": obj.get("objective_id", ""),
                            "title": title,
                            "image_prompt": ex.get("image_prompt", ""),
                            "image_description": ex.get("image_description", ""),
                            "layout_constraints": ex.get("layout_constraints", ""),
                            "background_description": ex.get("background_description", ""),
                            "other_details": ex.get("other_details", {}),
                        })
    bindings = {
        "chapter_id": plan["chapter_id"],
        "bindings": [],
        "rejected": [],
        "figure_budget": {"cap": cap, "used": 0, "remaining": cap},
        "unbound_concepts": [],
        "unmet_needs": unmet_needs,
        "_seeded_from_plan": True,
    }
    return bindings, image_prompts


def build_04_5_reconciliation(plan: dict, bindings: dict) -> dict:
    """Trivial reconciliation: nothing to verify (no bindings, no files);
    forward unmet_needs to Stage 5 so the author plans figure slots."""
    return {
        "chapter_id": plan["chapter_id"],
        "bindings_verified": [],
        "bindings_dropped": [],
        "missing_files": [],
        "unmet_needs": bindings.get("unmet_needs", []),
        "_seeded_from_plan": True,
    }


def _safe_title(plan: dict) -> str:
    """Pick a non-source title. The plan's chapter_name is usually the
    source title; we replace it with a descriptive working title that the
    Stage 5 author may override."""
    return f"After the Mauryas — Class {plan.get('grade', '?')} (working title)"


# ---------- main ----------

def seed(plan_path: Path, override_title: str | None = None) -> Path:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))

    subject = plan["subject"]
    class_num = int(plan["grade"])
    # chapter number: prefer unit_number, else parse from chapter_id
    chapter_num = int(plan.get("unit_number") or _parse_chapter_num(plan["chapter_id"]))

    # build run dir
    cfg = json.loads((ROOT / "pipeline_config.json").read_text(encoding="utf-8"))
    if subject not in cfg["subjects"]:
        raise SystemExit(f"unknown subject: {subject}")
    runs_dir = ROOT / cfg["subjects"][subject]["runs_dir"]
    ts = time.strftime("%Y%m%d_%H%M%S")
    run_id = f"c{class_num:02d}_ch{chapter_num:02d}_seeded_{ts}"
    run_dir = runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "images").mkdir(exist_ok=True)
    (run_dir / "prompts").mkdir(exist_ok=True)
    (run_dir / "responses").mkdir(exist_ok=True)
    (run_dir / "decisions").mkdir(exist_ok=True)

    # write artifacts
    art_01 = run_dir / "01_ingestion.json"
    art_02 = run_dir / "02_concept_extractor.json"
    art_03 = run_dir / "03_asset_cataloger.json"
    art_04 = run_dir / "04_asset_concept_mapper.json"
    art_04_5 = run_dir / "04_5_asset_reconciler.json"

    art_01.write_text(json.dumps(build_01_ingestion(plan), indent=2), encoding="utf-8")
    art_02.write_text(json.dumps(build_02_concept_graph(plan, override_title), indent=2), encoding="utf-8")
    art_03.write_text(json.dumps(build_03_asset_catalog(plan), indent=2), encoding="utf-8")
    bindings, image_prompts = build_04_bindings(plan, class_num)
    art_04.write_text(json.dumps(bindings, indent=2), encoding="utf-8")
    art_04_5.write_text(json.dumps(build_04_5_reconciliation(plan, bindings), indent=2), encoding="utf-8")

    # mark stages completed in run state
    rs = state_mod.RunState(
        run_id=run_id, subject=subject,
        class_num=class_num, chapter_num=chapter_num,
        run_dir=run_dir,
    )
    rs.notes.append(
        f"seeded from plan: {plan_path.name}. Stages 01..04.5 written from plan; "
        "Stage 5 onward will run normally."
    )
    rs.notes.append(
        "DROPPED from plan to protect the Chinese wall: original_chunk, "
        "modified_chunk, summary*, important_points, concept_bullets."
    )
    for stage in (
        "01_ingestion",
        "02_concept_extractor",
        "03_asset_cataloger",
        "04_asset_concept_mapper",
        "04_5_asset_reconciler",
    ):
        artifact_map = {
            "01_ingestion": art_01,
            "02_concept_extractor": art_02,
            "03_asset_cataloger": art_03,
            "04_asset_concept_mapper": art_04,
            "04_5_asset_reconciler": art_04_5,
        }
        rs.mark(stage, "completed", str(artifact_map[stage]))
    rs.save()

    # provenance: seed source + full image prompts (stashed outside the
    # Stage 5 input bundle to keep the wall-scan blob clean).
    prov_dir = run_dir / "provenance"
    prov_dir.mkdir(exist_ok=True)
    (prov_dir / "seed_source.json").write_text(json.dumps({
        "plan_path": str(plan_path),
        "plan_id": plan.get("plan_id"),
        "seeded_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "kept": ["modules->segments->topics", "learning_objectives", "key_terms (bare)", "image titles (as unmet_needs)"],
        "dropped": ["original_chunk", "modified_chunk", "summary", "brief_summary", "detailed_summary", "important_points", "concept_bullets"],
        "stashed_outside_wall": ["full image_prompt + image_description -> provenance/image_prompts.json"],
    }, indent=2), encoding="utf-8")
    (prov_dir / "image_prompts.json").write_text(json.dumps({
        "chapter_id": plan["chapter_id"],
        "prompts": image_prompts,
    }, indent=2), encoding="utf-8")

    return run_dir


def _parse_chapter_num(chapter_id: str) -> int:
    m = re.search(r"ch(\d+)", chapter_id)
    if not m:
        raise ValueError(f"could not parse chapter number from chapter_id: {chapter_id}")
    return int(m.group(1))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan_json", type=Path, help="path to the chapter plan JSON")
    ap.add_argument("--title", default=None, help="override the working title written to 02_concept_extractor.json")
    args = ap.parse_args()

    if not args.plan_json.exists():
        print(f"plan not found: {args.plan_json}", file=sys.stderr)
        return 2

    run_dir = seed(args.plan_json, override_title=args.title)
    print(f"seeded run: {run_dir}")
    print(f"next: python run_pipeline.py resume {run_dir.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
