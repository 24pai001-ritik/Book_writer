"""Human-decision halts.

Some pipeline gates need a human to choose. Missing image asset is the canonical
case: the GCS fetch returns nothing, and the operator has to decide whether to
proceed without images, point at a local folder, try a different GCS path,
or abort.

The orchestrator raises HumanDecisionRequired with a question payload. This
module writes the question file and reads the answer file. The CLI message
tells the operator exactly what to do, then re-run `cli resume <run_id>`.
"""
from __future__ import annotations
import json
from dataclasses import dataclass
from pathlib import Path


class HumanDecisionRequired(RuntimeError):
    def __init__(self, question_path: Path, answer_path: Path, summary: str):
        self.question_path = question_path
        self.answer_path = answer_path
        super().__init__(
            f"{summary}\n\n"
            f"Question written to: {question_path}\n"
            f"Place your answer at:  {answer_path}\n"
            f"Then re-run `cli resume <run_id>`."
        )


@dataclass
class Decision:
    key: str          # e.g. "missing_assets"
    summary: str      # short description shown to operator
    question_md: str  # full markdown body
    options: dict     # JSON-shaped option spec the operator fills in


def ask_or_load(run_dir: Path, decision: Decision) -> dict:
    """If an answer exists, return it. If not, write the question and halt."""
    dec_dir = run_dir / "decisions"
    dec_dir.mkdir(parents=True, exist_ok=True)
    q_path = dec_dir / f"{decision.key}.question.md"
    a_path = dec_dir / f"{decision.key}.answer.json"
    if a_path.exists():
        return json.loads(a_path.read_text(encoding="utf-8"))
    if not q_path.exists():
        q_path.write_text(decision.question_md, encoding="utf-8")
        # also write the empty option template alongside
        template_path = dec_dir / f"{decision.key}.answer.template.json"
        template_path.write_text(
            json.dumps(decision.options, indent=2), encoding="utf-8")
    raise HumanDecisionRequired(q_path, a_path, decision.summary)


def missing_assets_decision(
    subject: str, class_num: int, chapter_num: int,
    bucket: str, tried_paths: list[str],
) -> Decision:
    summary = (
        f"No images found for {subject} class {class_num} chapter {chapter_num}. "
        f"Pipeline halted. A human decision is required."
    )
    body = f"""# Missing assets — human decision required

The pipeline ran the GCS image fetch for **{subject} class {class_num} chapter {chapter_num}**
and found **zero images**.

This is a required step. The pipeline will not continue until you choose how
to handle it.

## What was tried

- bucket: `{bucket}`
- paths searched, in order:
{chr(10).join(f'  - `{p}`' for p in tried_paths)}

## Your options

Write your answer to `{subject}/runs/<run_id>/decisions/missing_assets.answer.json`.
A template is sitting next to this file at `missing_assets.answer.template.json`.

Pick exactly one option:

### Option 1 — proceed without images

The chapter will be authored with figure-slot placeholders. The illustrator will
fill them in later. The renderer will draw labelled boxes where pictures should go.

```json
{{ "option": "proceed_without_images" }}
```

### Option 2 — use a local folder of images

You have images on disk. Give the absolute or repo-relative path. Files in the
folder will be copied into `preview/images/` and treated as the asset library.

```json
{{ "option": "use_local_path", "path": "<absolute or repo-relative path>" }}
```

### Option 3 — try a different GCS path

You know images live elsewhere in GCS. Give the full prefix.

```json
{{ "option": "try_alternate_gcs_path",
  "bucket": "<bucket name, optional — defaults to current>",
  "path": "<prefix without leading gs://bucket/>"
}}
```

### Option 4 — abort the run

Stop the pipeline. The run dossier stays as evidence that no images existed.

```json
{{ "option": "abort", "reason": "<short reason for the audit log>" }}
```

After you write the answer, re-run:

```
python -m pipeline.runtime.cli resume <run_id>
```
"""
    options_template = {
        "option": "proceed_without_images | use_local_path | try_alternate_gcs_path | abort",
        "_pick_one_only": True,
    }
    return Decision(
        key="missing_assets",
        summary=summary,
        question_md=body,
        options=options_template,
    )
