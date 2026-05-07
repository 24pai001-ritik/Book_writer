"""Orchestrator. Walks the 9 stages in order, supports resume.

The LLM agents (1, 2, 3, 4, 4.5, 5, 6, 7) operate in manual Claude-Code-as-LLM mode:
the orchestrator writes a prompt file to disk under {run_dir}/prompts/, and waits
for a response file at {run_dir}/responses/. A human (or a Claude session) places
the response, then re-runs `cli resume <run_id>` to continue.

Stage 8 (designer) is pure Python and runs immediately.
"""
from __future__ import annotations
import json
from pathlib import Path
from . import state as state_mod
from . import chinese_wall as cw

PIPELINE_ROOT = Path(__file__).resolve().parents[2]


class AwaitingResponse(Exception):
    """Raised when an LLM stage has written its prompt and is waiting for a reply."""


def _load_config() -> dict:
    return json.loads((PIPELINE_ROOT / "pipeline_config.json").read_text())


def _read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


_ARTIFACT_ALIAS = {
    "07_5_designer": "09_design_plan",
    "07_8_ncert_mapper": "10_ncert_book_mapping",
}


def _stage_artifact(run_dir: Path, name: str) -> Path:
    fname = _ARTIFACT_ALIAS.get(name, name)
    return run_dir / f"{fname}.json"


def run_stage(rs: state_mod.RunState, stage: str, cfg: dict) -> None:
    """Run one stage. For LLM stages, write prompt and raise AwaitingResponse if no
    response yet. For deterministic stages (08_designer), execute directly."""
    artifact = _stage_artifact(rs.run_dir, stage)
    if artifact.exists():
        rs.mark(stage, "completed", str(artifact))
        return

    if stage == "08_designer":
        _gate_on_design_plan(rs)
        from ..tools.render import render_chapter
        out = render_chapter(rs.run_dir)
        rs.mark(stage, "completed", str(out))
        return

    if stage == "03_asset_cataloger":
        _ensure_assets_present(rs, cfg)

    if stage == "04_5_asset_reconciler":
        _check_unmet_image_needs(rs, cfg)

    if stage == "05_clean_room_author":
        _enforce_chinese_wall(rs, cfg)

    prompt_path = rs.run_dir / "prompts" / f"{stage}.prompt.txt"
    response_path = rs.run_dir / "responses" / f"{stage}.response.json"
    if not prompt_path.exists():
        prompt_path.parent.mkdir(parents=True, exist_ok=True)
        prompt_path.write_text(_compose_prompt(rs, stage, cfg), encoding="utf-8")

    if not response_path.exists():
        rs.mark(stage, "awaiting_response")
        raise AwaitingResponse(
            f"Stage {stage}: prompt written to {prompt_path}.\n"
            f"Place the LLM response JSON at {response_path}, then re-run `cli resume {rs.run_id}`."
        )

    response = json.loads(response_path.read_text(encoding="utf-8"))
    artifact.write_text(json.dumps(response, indent=2), encoding="utf-8")
    rs.mark(stage, "completed", str(artifact))


def _compose_prompt(rs: state_mod.RunState, stage: str, cfg: dict) -> str:
    flat = PIPELINE_ROOT / "pipeline" / "prompts" / f"{stage}.md"
    nested = PIPELINE_ROOT / "pipeline" / "prompts" / stage / "default.md"
    template_path = flat if flat.exists() else nested
    template = template_path.read_text(encoding="utf-8")
    subject_cfg = cfg["subjects"][rs.subject]
    spec_dir = PIPELINE_ROOT / subject_cfg["spec_dir"]
    return (
        template
        .replace("{run_dir}", str(rs.run_dir))
        .replace("{spec}", str(spec_dir))
        .replace("{corpus}", str(PIPELINE_ROOT / subject_cfg["corpus_dir"]))
        .replace("{source_pdf}", "<source PDF — operator provides>")
        .replace("{asset_listing}", "<asset listing — operator provides>")
    )


def _enforce_chinese_wall(rs: state_mod.RunState, cfg: dict) -> None:
    subject_cfg = cfg["subjects"][rs.subject]
    spec_dir = PIPELINE_ROOT / subject_cfg["spec_dir"]
    concept_graph = json.loads((rs.run_dir / "02_concept_extractor.json").read_text(encoding="utf-8"))
    reconciliation_path = rs.run_dir / "04_5_asset_reconciler.json"
    reconciliation = json.loads(reconciliation_path.read_text(encoding="utf-8")) if reconciliation_path.exists() else {}

    stage5_input = {
        "02_concept_graph": concept_graph,
        "04_5_reconciliation": reconciliation,
        "voice_core": _read_text(PIPELINE_ROOT / "pipeline" / "voice_core.md"),
        "voice": _read_text(spec_dir / "voice.md"),
        "playbook": _read_text(spec_dir / "playbook.md"),
        "cultural_context": _read_text(spec_dir / "cultural_context.md"),
        "values": _read_text(spec_dir / "values.md"),
        "fingerprints": _read_text(spec_dir / "fingerprints.md"),
        "humanized_writing": _read_text(PIPELINE_ROOT / "HUMANIZED_WRITING.md"),
        "title_metadata": {"subject": rs.subject, "class": rs.class_num, "chapter": rs.chapter_num},
        "run_metadata": {"run_id": rs.run_id},
    }
    cw.assert_inputs_clean(stage5_input)

    carve_outs: list[str] = []
    for cof in cfg["chinese_wall"].get("carve_out_lists", []):
        path = PIPELINE_ROOT / cof
        if path.exists():
            carve_outs.extend(line.strip() for line in path.read_text().splitlines() if line.strip() and not line.startswith("#"))

    ngram_db = PIPELINE_ROOT / subject_cfg["ngram_index"]
    report = cw.scan_for_source_overlap(
        stage5_input, ngram_db,
        n=cfg["chinese_wall"]["ngram_size"], carve_outs=carve_outs,
    )
    hashes = cw.hash_inputs(stage5_input)
    cw.write_wall_report(rs.run_dir, report, hashes)
    if report["violations"] and cfg["chinese_wall"]["fail_on_violation"]:
        raise cw.WallBreachError(
            f"Chinese-wall scan found {len(report['violations'])} source-text 5-gram(s) in Stage 5 input. "
            f"See {rs.run_dir / 'provenance' / 'chinese_wall_report.json'}"
        )


def _gate_on_design_plan(rs: state_mod.RunState) -> None:
    """Renderer refuses to run if the Designer set ready_for_render: false."""
    plan_path = rs.run_dir / "09_design_plan.json"
    if not plan_path.exists():
        return  # back-compat: pre-7.5 runs render without a plan
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    audit = plan.get("self_audit", {})
    if audit.get("ready_for_render") is False:
        warnings = audit.get("warnings", [])
        raise RuntimeError(
            f"Design plan not ready for render. Stage 7.5 self-audit failed.\n"
            f"Warnings: {warnings}\n"
            f"See {plan_path}"
        )


def _check_unmet_image_needs(rs: state_mod.RunState, cfg: dict) -> None:
    """Stage 4 may have declared images we wish we had but don't. Block the run
    if any are `severity: blocking` — Stage 5 cannot author honestly without
    them. Operator decides: commission, supply, or downgrade the need."""
    from . import decisions as dec_mod

    bindings_path = rs.run_dir / "04_asset_concept_mapper.json"
    if not bindings_path.exists():
        return
    needs = json.loads(bindings_path.read_text(encoding="utf-8")).get("unmet_needs", [])
    blocking = [n for n in needs if n.get("severity") == "blocking"]
    if not blocking:
        return

    decision = _missing_art_decision(rs, blocking)
    answer = dec_mod.ask_or_load(rs.run_dir, decision)
    _apply_missing_art_decision(rs, answer, blocking, bindings_path)


def _missing_art_decision(rs, blocking_needs: list[dict]):
    from . import decisions as dec_mod
    bullets = "\n".join(
        f"- **{n.get('concept_id','?')}/{n.get('phase','?')}**: {n.get('what_we_need','?')}\n"
        f"  *why no asset fits:* {n.get('why_no_existing_asset_fits','—')}"
        for n in blocking_needs
    )
    body = f"""# Missing illustrations — human decision required

Stage 4 declared {len(blocking_needs)} **blocking** image need(s). The clean-room
author cannot ship the chapter honestly without illustrations for these moments.

## What's needed

{bullets}

## Your options

Write your answer to `decisions/missing_art.answer.json`. Pick exactly one:

### Option 1 — commission new art

You will produce the artwork yourself or send the brief to the illustrator. Pipeline
proceeds with figure-slot placeholders for these needs only; renderer prints
labelled boxes.

```json
{{ "option": "commission", "brief_recipient": "<name or team>" }}
```

### Option 2 — supply existing files now

You have the images on disk. Provide a folder path. Files there are copied into
the chapter's `images/` and the bindings updated.

```json
{{ "option": "supply_local", "path": "<absolute or repo-relative>" }}
```

### Option 3 — downgrade need to preferred

You judge the chapter is teachable without the image. The author's prose will
carry harder. The need stays in the dossier as a known gap.

```json
{{ "option": "downgrade_to_preferred" }}
```

### Option 4 — abort the run

```json
{{ "option": "abort", "reason": "<short reason>" }}
```

After answering, re-run `cli resume {rs.run_id}`.
"""
    return dec_mod.Decision(
        key="missing_art",
        summary=f"{len(blocking_needs)} blocking image need(s) declared at Stage 4. Operator decision required.",
        question_md=body,
        options={"option": "commission | supply_local | downgrade_to_preferred | abort"},
    )


def _apply_missing_art_decision(rs, answer: dict, blocking: list[dict],
                                 bindings_path: Path) -> None:
    opt = answer.get("option")
    bindings_data = json.loads(bindings_path.read_text(encoding="utf-8"))
    if opt == "commission":
        # Add figure_slot placeholder bindings so Stage 5 has refs to write against.
        new = []
        for n in blocking:
            slug = (n.get("what_we_need") or "needs-illustration").lower()
            slug = "".join(c if c.isalnum() else "-" for c in slug)[:60].strip("-")
            new.append({
                "concept_id": n.get("concept_id"),
                "asset_id": f"figure_slot.{slug}.png",
                "phase": n.get("phase", "bridge"),
                "role": "important",
                "what_this_image_shows_that_prose_cannot": n.get("what_we_need"),
                "alternates_considered": [],
                "_commissioned": True,
            })
        bindings_data.setdefault("bindings", []).extend(new)
        bindings_data["unmet_needs"] = []
        bindings_path.write_text(json.dumps(bindings_data, indent=2), encoding="utf-8")
        rs.notes.append(f"missing_art: {len(new)} figure-slot placeholders added; commission to {answer.get('brief_recipient', '?')}")
        rs.save()
        return
    if opt == "downgrade_to_preferred":
        for n in bindings_data.get("unmet_needs", []):
            if n.get("severity") == "blocking":
                n["severity"] = "preferred"
                n["downgraded_by_operator"] = True
        bindings_path.write_text(json.dumps(bindings_data, indent=2), encoding="utf-8")
        rs.notes.append("missing_art: blocking needs downgraded to preferred by operator")
        rs.save()
        return
    if opt == "supply_local":
        src = Path(answer["path"])
        if not src.is_absolute():
            src = PIPELINE_ROOT / src
        if not src.exists() or not src.is_dir():
            raise FileNotFoundError(f"local path not found: {src}")
        images_dir = rs.run_dir / "images"
        images_dir.mkdir(parents=True, exist_ok=True)
        copied = []
        for p in src.iterdir():
            if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
                dest = images_dir / p.name
                dest.write_bytes(p.read_bytes())
                copied.append(p.name)
        # The operator now needs to re-run Stage 4 to bind these — clear the bindings artifact.
        bindings_path.unlink()
        rs.notes.append(f"missing_art: {len(copied)} new files supplied; rerun Stage 4 to bind")
        rs.save()
        # Tell the runner: re-execute Stage 4
        raise RuntimeError(
            "supply_local accepted; bindings artifact cleared. "
            "Re-run `cli resume <run_id>` to redo Stage 4 with the new images."
        )
    if opt == "abort":
        raise RuntimeError(f"Run aborted by operator: {answer.get('reason', '(no reason)')}")
    raise ValueError(f"unknown missing_art option: {opt!r}")


def _ensure_assets_present(rs: state_mod.RunState, cfg: dict) -> None:
    """Mandatory image-fetch gate. Runs before Stage 3.

    1. If `images/` already has files, skip.
    2. Else, run GCS fetch into `images/` using the subject's path templates.
    3. If GCS fetch returned nothing AND no decision file exists, halt with a
       human-decision prompt. The operator picks: proceed without images,
       use a local folder, try a different GCS path, or abort.
    """
    from ..tools import gcs_fetch
    from . import decisions as dec_mod

    subject_cfg = cfg["subjects"][rs.subject]
    images_required = subject_cfg.get("images_required", True)
    images_dir = rs.run_dir / "images"

    if images_dir.exists() and any(images_dir.iterdir()):
        return  # already populated

    images_dir.mkdir(parents=True, exist_ok=True)
    fetch_manifest_path = rs.run_dir / "00_asset_fetch.json"

    # Re-check: did a previous run already produce a manifest?
    if fetch_manifest_path.exists():
        prev = json.loads(fetch_manifest_path.read_text(encoding="utf-8"))
        if prev.get("downloaded"):
            return

    bucket, paths = gcs_fetch.resolve_image_path(
        subject_cfg, rs.class_num, rs.chapter_num)

    manifest = {"bucket": bucket, "tried_paths": paths, "found_path": None,
                "images": [], "downloaded": []}
    try:
        manifest = gcs_fetch.fetch_for_chapter(
            subject_cfg, rs.class_num, rs.chapter_num, images_dir)
    except Exception as e:
        manifest["error"] = repr(e)

    fetch_manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if manifest.get("downloaded"):
        return  # success

    if not images_required:
        return  # subject opted out

    # No images and required — ask the human.
    decision = dec_mod.missing_assets_decision(
        rs.subject, rs.class_num, rs.chapter_num,
        bucket, paths,
    )
    answer = dec_mod.ask_or_load(rs.run_dir, decision)
    _apply_missing_assets_decision(rs, subject_cfg, answer, images_dir, fetch_manifest_path)


def _apply_missing_assets_decision(
    rs: state_mod.RunState, subject_cfg: dict, answer: dict,
    images_dir: Path, manifest_path: Path,
) -> None:
    from ..tools import gcs_fetch
    opt = answer.get("option")
    if opt == "proceed_without_images":
        rs.notes.append("missing_assets: proceeding without images (operator chose).")
        rs.save()
        return
    if opt == "abort":
        raise RuntimeError(f"Run aborted by operator: {answer.get('reason', '(no reason)')}")
    if opt == "use_local_path":
        src = Path(answer["path"])
        if not src.is_absolute():
            src = PIPELINE_ROOT / src
        if not src.exists() or not src.is_dir():
            raise FileNotFoundError(f"local path does not exist: {src}")
        copied = []
        for p in src.iterdir():
            if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
                dest = images_dir / p.name
                dest.write_bytes(p.read_bytes())
                copied.append({"filename": p.name, "size_bytes": p.stat().st_size,
                               "local_path": str(dest), "source": str(p)})
        manifest = {"source": "local_path", "path": str(src),
                    "downloaded": copied, "images": copied}
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        rs.notes.append(f"missing_assets: copied {len(copied)} images from {src}")
        rs.save()
        return
    if opt == "try_alternate_gcs_path":
        bucket = answer.get("bucket") or subject_cfg.get("gcs_bucket") or gcs_fetch.DEFAULT_BUCKET
        path = answer["path"]
        listed = gcs_fetch.list_chapter_images(bucket, path)
        if not listed:
            raise RuntimeError(f"alternate GCS path returned no images: gs://{bucket}/{path}")
        downloaded = gcs_fetch.download_images(bucket, listed, images_dir)
        manifest = {"source": "gcs_alternate", "bucket": bucket, "path": path,
                    "images": listed, "downloaded": downloaded}
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        rs.notes.append(f"missing_assets: fetched {len(downloaded)} images from gs://{bucket}/{path}")
        rs.save()
        return
    raise ValueError(f"unknown missing_assets option: {opt!r}")


def run_all(rs: state_mod.RunState, cfg: dict, stop_after: str | None = None) -> None:
    for stage in state_mod.STAGES:
        run_stage(rs, stage, cfg)
        if stop_after and stage == stop_after:
            return
