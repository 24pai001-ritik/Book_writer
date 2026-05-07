"""
Agent 4 — Image-Concept Mapper.

Binds NCERT chapter figures to spec concepts. Output is a binding table:
which figure illustrates which concept / theme / character.

This is a Vision-LLM task. For chapters with no images (rare in literary
chapters), this agent still runs and produces an empty bindings list.

NOTE: Agent 4 may read NCERT figures (visual content). It does not need to
read NCERT prose. Visual content is treated as a separate copyright
question — diagrams/illustrations under §2(c) artistic-work protection.
For literary chapters, NCERT figures are typically:
  - Author portraits (verify PD per-image)
  - Illustration of scenes (typically NOT reproduced in Reasonify;
    we commission fresh illustrations or use PD substitutes)

Output guides Agent 5 + Agent 6 to know which CONCEPTS need illustration —
Reasonify then commissions or sources the actual illustrations separately.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from english.runtime.agents.base import BaseAgent
from english.tools._common.utils import load_json


PROMPT_PROLOGUE = """\
You are Agent 4 (Image-Concept Mapper). Read the spec and the image
descriptions, then produce a binding table.

For each image:
- Determine which spec concept(s) it illustrates (themes, characters,
  setting elements)
- Tag the image's CATEGORY: author_portrait | scene_illustration |
  decorative | symbolic | other
- Recommend Reasonify ACTION:
  - "use_pd_substitute" — for author portraits, find a PD or CC-licensed alternative
  - "commission_original" — for scene illustrations, commission an original
  - "skip" — purely decorative; no Reasonify equivalent needed
  - "use_as_is" — only for clearly PD images (rare in NCERT literary chapters)

Format response as JSON only.
"""


class ImageConceptMapperAgent(BaseAgent):
    agent_id = "04_image_concept_mapper"
    json_mode = True
    max_tokens = 4000
    temperature = 0.4

    def prepare_inputs(self, *, spec_path: Path, image_folder: Path,
                       image_descriptions: list[dict] | None = None) -> dict:
        spec = load_json(spec_path)

        # Collect image files. In production, optionally pre-describe each
        # image with a vision model and pass the descriptions.
        images = []
        if image_folder.exists():
            for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
                for path in sorted(image_folder.glob(ext)):
                    images.append({
                        "filename": path.name,
                        "size_bytes": path.stat().st_size,
                    })

        # If image_descriptions provided (from a vision-model pre-pass), merge
        if image_descriptions:
            descs_by_name = {d["filename"]: d for d in image_descriptions}
            for img in images:
                img.update(descs_by_name.get(img["filename"], {}))

        return {"spec": spec, "images": images}

    def build_prompt(self, inputs: dict) -> str:
        return f"""\
{PROMPT_PROLOGUE}

SPEC (concepts available for binding):
```json
{json.dumps(inputs["spec"], ensure_ascii=False, indent=2)}
```

IMAGES:
```json
{json.dumps(inputs["images"], ensure_ascii=False, indent=2)}
```

Output schema:
```json
{{
  "schema": "image-bindings-1.0",
  "bindings": [
    {{
      "filename": "string",
      "category": "author_portrait|scene_illustration|decorative|symbolic|other",
      "spec_concepts_illustrated": ["string"],
      "recommended_action": "use_pd_substitute|commission_original|skip|use_as_is",
      "reasoning": "string (≤50 words)"
    }}
  ]
}}
```
"""

    def validate_output(self, output: dict) -> list[str]:
        failures = []
        if output.get("schema") != "image-bindings-1.0":
            failures.append(f"Schema mismatch: {output.get('schema')!r}")
        for i, b in enumerate(output.get("bindings", [])):
            if "filename" not in b:
                failures.append(f"Binding {i} missing filename")
            if b.get("recommended_action") not in {
                "use_pd_substitute", "commission_original", "skip", "use_as_is"
            }:
                failures.append(f"Binding {i} invalid action: {b.get('recommended_action')!r}")
        return failures


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--spec", required=True)
    p.add_argument("--image-folder", required=True)
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    p.add_argument("--output", required=True)
    args = p.parse_args()

    agent = ImageConceptMapperAgent(language=args.language)
    output, log = agent.run(
        spec_path=Path(args.spec),
        image_folder=Path(args.image_folder),
    )
    Path(args.output).write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Wrote {args.output}; bindings: {len(output.get('bindings', []))}")
