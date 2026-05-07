"""CLI entry. Run with: python -m pipeline.runtime.cli <command> ..."""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
from . import state as state_mod
from . import orchestrator
from . import chinese_wall as cw
from . import decisions as dec_mod

ROOT = Path(__file__).resolve().parents[2]


def _config() -> dict:
    return json.loads((ROOT / "pipeline_config.json").read_text())


def cmd_generate(args: argparse.Namespace) -> int:
    cfg = _config()
    if args.subject not in cfg["subjects"]:
        print(f"unknown subject: {args.subject}. Known: {list(cfg['subjects'])}", file=sys.stderr)
        return 2
    runs_dir = ROOT / cfg["subjects"][args.subject]["runs_dir"]
    ts = time.strftime("%Y%m%d_%H%M%S")
    run_id = f"c{args.class_num:02d}_ch{args.chapter_num:02d}_{ts}"
    run_dir = runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    rs = state_mod.RunState(
        run_id=run_id, subject=args.subject,
        class_num=args.class_num, chapter_num=args.chapter_num,
        run_dir=run_dir,
    )
    rs.save()
    print(f"started run: {run_dir}")
    return _drive(rs, cfg, args.stop_after)


def cmd_resume(args: argparse.Namespace) -> int:
    cfg = _config()
    run_dir = _find_run_dir(args.run_id, cfg)
    if not run_dir:
        print(f"run not found: {args.run_id}", file=sys.stderr)
        return 2
    rs = state_mod.RunState.load(run_dir)
    return _drive(rs, cfg, args.stop_after)


def cmd_render(args: argparse.Namespace) -> int:
    cfg = _config()
    run_dir = _find_run_dir(args.run_id, cfg)
    if not run_dir:
        print(f"run not found: {args.run_id}", file=sys.stderr)
        return 2
    from ..tools import render as render_mod
    if getattr(args, "draft_captions", False):
        render_mod._DRAFT_CAPTIONS = True
    out = render_mod.render_chapter(run_dir)
    print(f"rendered: {out}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    cfg = _config()
    run_dir = _find_run_dir(args.run_id, cfg)
    if not run_dir:
        print(f"run not found: {args.run_id}", file=sys.stderr)
        return 2
    rs = state_mod.RunState.load(run_dir)
    print(f"{rs.run_id} ({rs.subject} class {rs.class_num} ch {rs.chapter_num})")
    for stage in state_mod.STAGES:
        s = rs.stage_status.get(stage, "pending")
        print(f"  {stage:32s} {s}")
    return 0


def cmd_build_ngram(args: argparse.Namespace) -> int:
    from ..tools.ngram_index import build_index
    cfg = _config()
    if args.subject not in cfg["subjects"]:
        print(f"unknown subject: {args.subject}", file=sys.stderr)
        return 2
    sub = cfg["subjects"][args.subject]
    out = build_index(ROOT / sub["corpus_dir"], ROOT / sub["ngram_index"])
    print(f"built ngram index: {out}")
    return 0


def _find_run_dir(run_id: str, cfg: dict) -> Path | None:
    for sub in cfg["subjects"].values():
        cand = ROOT / sub["runs_dir"] / run_id
        if cand.exists():
            return cand
    return None


def _drive(rs: state_mod.RunState, cfg: dict, stop_after: str | None) -> int:
    try:
        orchestrator.run_all(rs, cfg, stop_after=stop_after)
    except orchestrator.AwaitingResponse as e:
        print(str(e))
        return 0
    except dec_mod.HumanDecisionRequired as e:
        print(str(e))
        return 0
    except cw.WallBreachError as e:
        print(f"WALL BREACH — pipeline halted.\n{e}", file=sys.stderr)
        return 1
    print(f"run complete: {rs.run_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="start a new chapter run")
    g.add_argument("subject")
    g.add_argument("class_num", type=int)
    g.add_argument("chapter_num", type=int)
    g.add_argument("--stop-after", default=None)
    g.set_defaults(func=cmd_generate)

    r = sub.add_parser("resume", help="resume an existing run")
    r.add_argument("run_id")
    r.add_argument("--stop-after", default=None)
    r.set_defaults(func=cmd_resume)

    rn = sub.add_parser("render", help="run only the designer (stage 8)")
    rn.add_argument("run_id")
    rn.add_argument("--draft-captions", action="store_true",
                    help="render the red [caption needed] placeholder under figures with no caption (off by default)")
    rn.set_defaults(func=cmd_render)

    s = sub.add_parser("status", help="show stage status of a run")
    s.add_argument("run_id")
    s.set_defaults(func=cmd_status)

    b = sub.add_parser("build-ngram-index", help="build the n-gram SQLite index from a subject's corpus/")
    b.add_argument("subject")
    b.set_defaults(func=cmd_build_ngram)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
