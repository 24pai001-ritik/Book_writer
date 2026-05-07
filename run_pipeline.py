"""Single-file driver: runs the whole 9-stage pipeline via OpenRouter.

Usage
-----
    # one-time setup: put your key in .env  (see .env.example)
    python run_pipeline.py generate <subject> <class> <chapter>
    python run_pipeline.py resume <run_id>
    python run_pipeline.py status <run_id>

The orchestrator already knows how to walk the stages, write prompt files,
and resume from disk. This script automates the "human places response JSON"
step by calling OpenRouter for each LLM stage.

Per-stage routing (no Anthropic Opus; vision-aware where needed):

    01 ingestion              deepseek/deepseek-chat              (cheap text JSON)
    02 concept_extractor      qwen/qwen3.6-plus                   (fb anthropic/claude-sonnet-4.5)
    03 asset_cataloger        qwen/qwen2.5-vl-32b-instruct        (vision)
    04 asset_concept_mapper   deepseek/deepseek-chat
    04_5 asset_reconciler     qwen/qwen2.5-vl-32b-instruct        (vision)
    05 clean_room_author      openai/gpt-5.2                      (fb anthropic/claude-sonnet-4.5)
    06 example_generator      qwen/qwen3-next-80b-thinking        (reasoning for examples/MCQs)
    07 compliance_auditor     qwen/qwen3.6-plus
    07_5 designer             qwen/qwen2.5-vl-32b-instruct        (vision; corrected — Agent 8 needs vision)
    07_8 ncert_mapper         deepseek/deepseek-chat
    08 designer (renderer)    -- pure Python, no LLM --

Override any stage by setting an env var named MODEL_<STAGE>, e.g.
MODEL_05_CLEAN_ROOM_AUTHOR=anthropic/claude-sonnet-4.5
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
from pathlib import Path

import io
import urllib.request
import urllib.error

from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from pipeline.runtime import cli as cli_mod  # noqa: E402
from pipeline.runtime import orchestrator  # noqa: E402
from pipeline.runtime import state as state_mod  # noqa: E402
from pipeline.runtime import chinese_wall as cw  # noqa: E402
from pipeline.runtime import decisions as dec_mod  # noqa: E402


# ---------- .env loader (no extra dependency) ----------

def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


_load_dotenv(ROOT / ".env")


# ---------- routing ----------

DEFAULT_ROUTING: dict[str, str] = {
    "01_ingestion":            "deepseek/deepseek-chat",
    "02_concept_extractor":    "qwen/qwen3.6-plus",
    "03_asset_cataloger":      "qwen/qwen2.5-vl-32b-instruct",
    "04_asset_concept_mapper": "deepseek/deepseek-chat",
    "04_5_asset_reconciler":   "qwen/qwen2.5-vl-32b-instruct",
    "05_clean_room_author":    "openai/gpt-5.2",
    "06_example_generator":    "qwen/qwen3-next-80b-thinking",
    "07_compliance_auditor":   "qwen/qwen3.6-plus",
    "07_5_designer":           "qwen/qwen2.5-vl-32b-instruct",
    "07_8_ncert_mapper":       "deepseek/deepseek-chat",
}

# Persistent-failure fallback: if the primary model errors out after retries,
# the driver re-tries the same prompt against the fallback. Empty = no fallback.
FALLBACK_ROUTING: dict[str, str] = {
    "02_concept_extractor": "anthropic/claude-sonnet-4.5",
    "05_clean_room_author": "anthropic/claude-sonnet-4.5",
}

VISION_STAGES = {"03_asset_cataloger", "04_5_asset_reconciler", "07_5_designer"}


def model_for_stage(stage: str) -> str:
    override = os.environ.get(f"MODEL_{stage.upper()}")
    return override or DEFAULT_ROUTING.get(stage, "openai/gpt-5-mini")


def fallback_for_stage(stage: str) -> str | None:
    override = os.environ.get(f"FALLBACK_{stage.upper()}")
    return override or FALLBACK_ROUTING.get(stage)


# ---------- model-family-aware prompt selection ----------

# Map an OpenRouter model id ("vendor/model-name") to a prompt-folder family
# name. Add new mappings here when you bring in new vendors.
_FAMILY_BY_VENDOR = {
    "qwen": "qwen",
    "deepseek": "deepseek",
    "openai": "openai",
    "anthropic": "anthropic",
    "google": "google",
    "moonshotai": "moonshotai",
    "x-ai": "xai",
    "meta-llama": "llama",
    "mistralai": "mistral",
}


def model_family(model_id: str) -> str:
    vendor = model_id.split("/", 1)[0].lower()
    return _FAMILY_BY_VENDOR.get(vendor, vendor)


def prompt_path_for(stage: str, model_id: str) -> Path:
    """Resolve the prompt file for (stage, model). Tries the family-specific
    file first, then falls back to default.md, then to the legacy flat file."""
    base = ROOT / "pipeline" / "prompts" / stage
    family = model_family(model_id)
    family_path = base / f"{family}.md"
    if family_path.exists():
        return family_path
    default_path = base / "default.md"
    if default_path.exists():
        return default_path
    legacy = ROOT / "pipeline" / "prompts" / f"{stage}.md"
    if legacy.exists():
        return legacy
    raise FileNotFoundError(f"no prompt found for stage {stage} (model {model_id})")


def compose_prompt_with_model(rs: state_mod.RunState, stage: str, cfg: dict,
                               model_id: str) -> str:
    """Like orchestrator._compose_prompt but resolves the prompt file based on
    the model family. Performs the same {placeholder} substitutions, plus
    injects the extracted source-PDF text for Stage 1."""
    template = prompt_path_for(stage, model_id).read_text(encoding="utf-8")
    subject_cfg = cfg["subjects"][rs.subject]
    spec_dir = ROOT / subject_cfg["spec_dir"]

    # If the operator supplied a PDF, the extracted text lives at this path.
    extracted = rs.run_dir / "source_extracted.txt"
    if stage == "01_ingestion" and extracted.exists():
        source_text = extracted.read_text(encoding="utf-8")
        # Append the source text to the prompt so Stage 1 has something to read.
        template += (
            "\n\n## Source PDF (extracted text)\n\n"
            "```\n"
            f"{source_text}\n"
            "```\n"
        )

    return (
        template
        .replace("{run_dir}", str(rs.run_dir))
        .replace("{spec}", str(spec_dir))
        .replace("{corpus}", str(ROOT / subject_cfg["corpus_dir"]))
        .replace("{source_pdf}", str(extracted) if extracted.exists()
                 else "<source PDF — operator provides>")
        .replace("{asset_listing}", "<see images/ in run_dir>")
    )


# ---------- PDF extraction ----------

def extract_pdf_text(pdf_path: Path) -> str:
    """Extract page-tagged plain text from a PDF using pypdf."""
    try:
        import pypdf
    except ImportError as e:
        raise SystemExit(
            "pypdf is not installed. Run: pip install pypdf"
        ) from e
    reader = pypdf.PdfReader(str(pdf_path))
    chunks: list[str] = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        chunks.append(f"===PAGE {i}===\n{text}")
    return "\n\n".join(chunks)


def extract_pdf_embedded_images(pdf_path: Path, out_dir: Path) -> dict:
    """Extract embedded images from a PDF, dedupe by content hash, save to out_dir.

    NCERT-style PDFs repeat decorative/header/footer images on every page.
    Deduplicating by SHA-256 keeps only the unique figures.
    Returns a manifest dict for provenance.
    """
    import hashlib
    try:
        import pypdf
    except ImportError as e:
        raise SystemExit("pypdf is not installed. Run: pip install pypdf") from e

    out_dir.mkdir(parents=True, exist_ok=True)
    reader = pypdf.PdfReader(str(pdf_path))
    seen: set[str] = set()
    written: list[dict] = []
    n_total = 0
    n_dupes = 0

    for page_idx, page in enumerate(reader.pages, start=1):
        try:
            imgs = list(page.images)
        except Exception:
            continue
        for img_idx, img in enumerate(imgs):
            n_total += 1
            data: bytes = img.data
            digest = hashlib.sha256(data).hexdigest()
            if digest in seen:
                n_dupes += 1
                continue
            ext = Path(img.name).suffix or ".bin"
            outname = f"{pdf_path.stem}_p{page_idx:02d}_i{img_idx:02d}{ext}"
            outpath = out_dir / outname
            outpath.write_bytes(data)
            seen.add(digest)
            written.append({
                "filename": outname, "page": page_idx,
                "size_bytes": len(data), "sha256": digest,
            })

    return {
        "source": "extracted_from_pdf", "pdf_path": str(pdf_path),
        "total_image_objects": n_total, "duplicates_skipped": n_dupes,
        "downloaded": written, "images": written,
    }


def infer_subject_from_path(pdf_path: Path, cfg: dict) -> str | None:
    """If the PDF lives under subjects/<subject>/..., return that subject."""
    try:
        rel = pdf_path.resolve().relative_to(ROOT.resolve())
    except ValueError:
        return None
    parts = rel.parts
    if len(parts) >= 2 and parts[0] == "subjects" and parts[1] in cfg["subjects"]:
        return parts[1]
    return None


# NCERT filename → (subject, class) inference table.
# Format: 4-letter series prefix → (subject, base_class_for_series_digit_1).
# Filenames look like `<prefix><series_digit><chapter:2d>.pdf`.
# Series digit + base = class. (Example: gees1XX → 9, gees2XX → 10.)
NCERT_SERIES = {
    "eemm": ("math",           6),  # Math Mela (Class 6)
    "gemh": ("math",           9),  # Maths Class 9
    "jemh": ("math",          10),
    "gegp": ("math",           9),
    "iesc": ("science",        9),
    "jesc": ("science",       10),
    "lesc": ("science",        7),
    "kesc": ("science",        8),
    "gees": ("social_science", 9),  # Contemporary India I (Class 9)
    "jees": ("social_science", 10),
    "iess": ("social_science", 8),
    "hess": ("social_science", 7),
    "fess": ("social_science", 6),
    "lhss": ("social_science", 10),
}


def derive_meta_from_filename(pdf_path: Path) -> dict | None:
    """Best-effort derive (subject, class_num, chapter_num) from NCERT-style names.
    Returns None if the filename does not match the convention."""
    stem = pdf_path.stem.lower()
    m = re.match(r"^([a-z]{4})(\d)(\d{2})$", stem)
    if not m:
        return None
    prefix, series_digit, ch = m.group(1), int(m.group(2)), int(m.group(3))
    if prefix not in NCERT_SERIES:
        return None
    subject, base_class = NCERT_SERIES[prefix]
    return {
        "subject": subject,
        "class_num": base_class + (series_digit - 1),
        "chapter_num": ch,
    }


# ---------- OpenRouter call ----------

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


# OpenRouter rejects requests whose image content exceeds 30 MB. We re-encode
# every image as a downscaled JPEG and track the cumulative encoded size,
# stopping before we hit a safe ceiling well under that limit.
_IMAGE_MAX_DIM = 1024
_IMAGE_JPEG_QUALITY = 85
_IMAGE_PAYLOAD_BUDGET_BYTES = 20 * 1024 * 1024  # ~27 MB after base64 inflation


def _encode_image(path: Path) -> bytes:
    with Image.open(path) as im:
        im.load()
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        im.thumbnail((_IMAGE_MAX_DIM, _IMAGE_MAX_DIM), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=_IMAGE_JPEG_QUALITY, optimize=True)
        return buf.getvalue()


def _image_parts(images_dir: Path, max_images: int = 200) -> list[dict]:
    if not images_dir.exists():
        return []
    parts: list[dict] = []
    exts = {".png", ".jpg", ".jpeg", ".webp"}
    files = sorted(p for p in images_dir.iterdir() if p.suffix.lower() in exts)
    total = 0
    skipped = 0
    for p in files[:max_images]:
        try:
            jpeg_bytes = _encode_image(p)
        except Exception as e:
            print(f"  ! skipping {p.name}: {e}", file=sys.stderr)
            continue
        if total + len(jpeg_bytes) > _IMAGE_PAYLOAD_BUDGET_BYTES:
            skipped = len(files) - len(parts) // 2
            break
        total += len(jpeg_bytes)
        b64 = base64.b64encode(jpeg_bytes).decode("ascii")
        parts.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
        })
        # Tag each image with its filename so the model can refer to them.
        parts.append({"type": "text", "text": f"(filename: {p.name})"})
    if skipped:
        print(f"  ! image payload budget reached; skipped {skipped} image(s)",
              file=sys.stderr)
    return parts


def call_openrouter(model: str, prompt: str, images_dir: Path | None = None,
                    expect_json: bool = True, max_tokens: int = 16000) -> str:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise SystemExit(
            "OPENROUTER_API_KEY is not set. Put it in a .env file at the project "
            "root (see .env.example)."
        )

    user_content: list[dict] | str
    if images_dir is not None:
        parts: list[dict] = [{"type": "text", "text": prompt}]
        parts.extend(_image_parts(images_dir))
        user_content = parts
    else:
        user_content = prompt

    sys_msg = (
        "You are a stage agent in a deterministic textbook-authoring pipeline. "
        "Read the user prompt carefully and return ONLY the JSON artifact it "
        "asks for. No prose preamble, no markdown fences."
        if expect_json else
        "You are a stage agent in a deterministic textbook-authoring pipeline. "
        "Follow the user prompt exactly."
    )

    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_content},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.2,
    }
    if expect_json:
        body["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        OPENROUTER_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://singularity-learn.com",
            "X-Title": "book_writer pipeline",
        },
        method="POST",
    )

    last_err: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=600) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            return payload["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            # If the model rejects response_format, retry without it.
            if expect_json and ("response_format" in err_body or e.code == 400):
                body.pop("response_format", None)
                req = urllib.request.Request(
                    OPENROUTER_URL,
                    data=json.dumps(body).encode("utf-8"),
                    headers=req.headers, method="POST",
                )
                expect_json = False  # don't retry this branch again
                continue
            last_err = RuntimeError(f"OpenRouter HTTP {e.code}: {err_body[:500]}")
        except Exception as e:
            last_err = e
        time.sleep(2 ** attempt)
    raise RuntimeError(f"OpenRouter call failed after retries: {last_err}")


# ---------- JSON extraction ----------

_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?|\n?```\s*$", re.MULTILINE)


def extract_json(text: str) -> dict:
    s = text.strip()
    s = _FENCE_RE.sub("", s).strip()
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass
    # Fallback: grab the first balanced {...} block.
    start = s.find("{")
    if start < 0:
        raise ValueError(f"no JSON object found in response: {s[:300]}")
    depth = 0
    for i, ch in enumerate(s[start:], start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(s[start:i + 1])
    raise ValueError(f"unbalanced JSON in response: {s[:300]}")


# ---------- chinese-wall rescuer ----------

# Only LLM-generated artifacts in the Stage 5 input bundle are eligible for
# rewriting. Static spec files (voice/playbook/values/etc.) are author-written;
# if they leak source 5-grams that's a content-engineering bug, not the
# rescuer's problem.
_RESCUE_ARTIFACTS = ("02_concept_extractor.json", "04_5_asset_reconciler.json")
# Pure paraphrase task — text-only, structured-output. Qwen3.6 Plus is the
# strongest cheap pick; falls back to Sonnet if Qwen is unavailable.
_RESCUE_MODEL = os.environ.get("MODEL_RESCUE_CHINESE_WALL") or "qwen/qwen3.6-plus"
_RESCUE_FALLBACK = "anthropic/claude-sonnet-4.5"
_RESCUE_MAX_ATTEMPTS = 3


def _read_wall_violations(rs: state_mod.RunState) -> list[str]:
    p = rs.run_dir / "provenance" / "chinese_wall_report.json"
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    return list(data.get("report", {}).get("violations", []))


def _rescue_prompt(violations: list[str], artifacts: dict[str, dict]) -> str:
    sample = "\n".join(f"- {v!r}" for v in violations[:50])
    more = f"\n…and {len(violations) - 50} more" if len(violations) > 50 else ""
    return f"""You are the Chinese-wall rescuer for a textbook authoring pipeline.

A 5-gram scan flagged the following phrases in our Stage 5 input bundle. They
match phrases in the source textbook corpus. Stage 5 (the clean-room author)
must NEVER receive source-phrasing, so we need you to rewrite the artifacts
below to remove every flagged 5-gram while preserving meaning.

## Flagged 5-grams ({len(violations)} total)
{sample}{more}

## Hard rules
1. Preserve the JSON shape EXACTLY. Same keys, same nesting, same types,
   same array lengths and ordering. Do NOT add or drop fields.
2. Preserve every `concept_id`, `asset_id`, identifier, file path, and
   numeric value verbatim. These are referential keys.
3. Only rewrite *prose-like* string values (descriptions, definitions,
   notes, summaries). Do not touch ID-shaped strings.
4. Paraphrase aggressively — change word order, choose synonyms, restructure
   clauses — until none of the flagged 5-grams appear as consecutive words
   in any rewritten string.
5. Keep pedagogical meaning, scope, and any factual claims intact.
6. Output a single JSON object with one top-level key per artifact name,
   each value being the full rewritten artifact.

## Artifacts to rewrite

```json
{json.dumps(artifacts, indent=2)}
```

Return ONLY the JSON object. No prose, no markdown fences."""


def _rescue_chinese_wall(rs: state_mod.RunState, attempt: int) -> bool:
    """Rewrite LLM-generated Stage 5 inputs to remove source 5-grams.

    Returns True if at least one artifact was rewritten, False if there is
    nothing the rescuer can fix (e.g. violations live entirely in spec files).
    """
    violations = _read_wall_violations(rs)
    if not violations:
        print("  ! rescuer: wall report has no violations recorded — cannot rescue",
              file=sys.stderr)
        return False

    artifacts: dict[str, dict] = {}
    for name in _RESCUE_ARTIFACTS:
        path = rs.run_dir / name
        if path.exists():
            artifacts[name] = json.loads(path.read_text(encoding="utf-8"))
    if not artifacts:
        print("  ! rescuer: no rewritable artifacts present", file=sys.stderr)
        return False

    print(f"→ chinese-wall rescuer (attempt {attempt}/{_RESCUE_MAX_ATTEMPTS}) "
          f"via {_RESCUE_MODEL}: paraphrasing {len(violations)} violation(s) "
          f"across {list(artifacts)}")

    prompt = _rescue_prompt(violations, artifacts)
    try:
        raw = call_openrouter(_RESCUE_MODEL, prompt, expect_json=True, max_tokens=32000)
    except RuntimeError as primary_err:
        print(f"  ! rescuer primary failed: {primary_err}\n"
              f"  → retrying via fallback {_RESCUE_FALLBACK}", file=sys.stderr)
        raw = call_openrouter(_RESCUE_FALLBACK, prompt, expect_json=True, max_tokens=32000)
    rewritten = extract_json(raw)

    changed = False
    for name, new_obj in rewritten.items():
        if name not in artifacts:
            continue
        path = rs.run_dir / name
        # Snapshot the original once per rescue so we keep an audit trail.
        backup = path.with_suffix(f".pre_rescue.{attempt}.json")
        if not backup.exists():
            backup.write_text(json.dumps(artifacts[name], indent=2), encoding="utf-8")
        path.write_text(json.dumps(new_obj, indent=2), encoding="utf-8")
        changed = True
        print(f"  ✓ rewrote {name} (backup: {backup.name})")

    if changed:
        rs.notes.append(
            f"chinese_wall_rescue: rewrote {list(rewritten)} on attempt {attempt} "
            f"({len(violations)} violation(s))"
        )
        # The Stage-5 wall check only runs once — clear the stale report so the
        # next run_all iteration recomputes it freshly against the rewritten input.
        report_path = rs.run_dir / "provenance" / "chinese_wall_report.json"
        if report_path.exists():
            report_path.unlink()
        rs.save()
    return changed


# ---------- orchestrator hook: family-aware prompt composition ----------

# The orchestrator calls _compose_prompt(rs, stage, cfg) when it needs to write
# a fresh prompt file. We replace it with a version that picks the prompt
# variant matching the model the driver will use for that stage.
def _patched_compose_prompt(rs: state_mod.RunState, stage: str, cfg: dict) -> str:
    return compose_prompt_with_model(rs, stage, cfg, model_for_stage(stage))


orchestrator._compose_prompt = _patched_compose_prompt


# ---------- driver ----------

def auto_drive(rs: state_mod.RunState, cfg: dict, stop_after: str | None = None,
               max_steps: int = 64) -> int:
    """Walk the pipeline, calling OpenRouter for any stage that asks for a response."""
    rescue_attempts = 0
    for _ in range(max_steps):
        try:
            orchestrator.run_all(rs, cfg, stop_after=stop_after)
            print(f"\n✓ run complete: {rs.run_dir}")
            return 0
        except orchestrator.AwaitingResponse:
            stage = _next_awaiting_stage(rs)
            if stage is None:
                print("orchestrator paused but no awaiting stage found", file=sys.stderr)
                return 1
            _fulfill_stage(rs, stage)
            # loop and continue with run_all, which will pick up where it left off
        except dec_mod.HumanDecisionRequired as e:
            print(f"\n⚠ human decision required:\n{e}\n"
                  "Place the answer file as instructed, then re-run resume.",
                  file=sys.stderr)
            return 2
        except cw.WallBreachError as e:
            rescue_attempts += 1
            print(f"\n⚠ WALL BREACH (attempt {rescue_attempts}/{_RESCUE_MAX_ATTEMPTS}):\n{e}",
                  file=sys.stderr)
            if rescue_attempts > _RESCUE_MAX_ATTEMPTS:
                print("✗ rescuer exhausted retries — halting.", file=sys.stderr)
                return 1
            try:
                if not _rescue_chinese_wall(rs, rescue_attempts):
                    print("✗ rescuer cannot fix this breach — halting.",
                          file=sys.stderr)
                    return 1
            except Exception as rescue_err:
                print(f"✗ rescuer failed: {rescue_err}", file=sys.stderr)
                return 1
            # loop: orchestrator will re-attempt Stage 5 with the rewritten input
    print("max_steps exceeded; aborting", file=sys.stderr)
    return 1


def _next_awaiting_stage(rs: state_mod.RunState) -> str | None:
    for stage in state_mod.STAGES:
        if rs.stage_status.get(stage) == "awaiting_response":
            return stage
    return None


def _fulfill_stage(rs: state_mod.RunState, stage: str) -> None:
    prompt_path = rs.run_dir / "prompts" / f"{stage}.prompt.txt"
    response_path = rs.run_dir / "responses" / f"{stage}.response.json"
    if response_path.exists():
        return
    response_path.parent.mkdir(parents=True, exist_ok=True)

    primary = model_for_stage(stage)
    fallback = fallback_for_stage(stage)
    images_dir = rs.run_dir / "images" if stage in VISION_STAGES else None

    # The orchestrator wrote a generic prompt from pipeline/prompts/{stage}.md
    # before pausing. Replace it with the model-family-tuned variant so the
    # right framing reaches the right model. We also re-do the variable
    # substitutions (run_dir, spec, corpus, source PDF text).
    cfg = _config()
    family_prompt = compose_prompt_with_model(rs, stage, cfg, primary)
    if prompt_path.read_text(encoding="utf-8") != family_prompt:
        prompt_path.write_text(family_prompt, encoding="utf-8")
    prompt = family_prompt

    img_count = (sum(1 for _ in images_dir.iterdir())
                 if images_dir and images_dir.exists() else 0)
    print(f"→ stage {stage}  via  {primary}"
          + (f"  (+{img_count} images)" if images_dir else "")
          + (f"  [fallback: {fallback}]" if fallback else ""))

    try:
        raw = call_openrouter(primary, prompt, images_dir=images_dir, expect_json=True)
    except RuntimeError as primary_err:
        if not fallback:
            raise
        print(f"  ! primary model failed: {primary_err}\n"
              f"  → retrying via fallback {fallback}", file=sys.stderr)
        raw = call_openrouter(fallback, prompt, images_dir=images_dir, expect_json=True)
        rs.notes.append(f"{stage}: primary {primary} failed, used fallback {fallback}")
        rs.save()
    try:
        obj = extract_json(raw)
    except ValueError as e:
        # Save the raw text for debugging and re-raise.
        debug_path = response_path.with_suffix(".raw.txt")
        debug_path.write_text(raw, encoding="utf-8")
        raise RuntimeError(
            f"stage {stage}: model returned non-JSON; raw saved to {debug_path}"
        ) from e

    response_path.write_text(json.dumps(obj, indent=2), encoding="utf-8")
    print(f"  ✓ wrote {response_path.name}")


# ---------- CLI shims ----------

def _config() -> dict:
    return json.loads((ROOT / "pipeline_config.json").read_text())


def cmd_generate(args: argparse.Namespace) -> int:
    cfg = _config()
    pdf_path: Path | None = None
    # Flag form takes precedence over positional.
    subject = getattr(args, "subject_flag", None) or args.subject
    class_num = getattr(args, "class_flag", None) or args.class_num
    chapter_num = getattr(args, "chapter_flag", None) or args.chapter_num

    # PDF-driven mode: --pdf carries the source. Subject is inferred from the
    # PDF's parent path under subjects/<subject>/, or set explicitly.
    if args.pdf:
        pdf_path = Path(args.pdf).resolve()
        if not pdf_path.exists():
            print(f"pdf not found: {pdf_path}", file=sys.stderr)
            return 2
        if subject is None:
            subject = infer_subject_from_path(pdf_path, cfg)
            if subject is None:
                print("could not infer --subject from PDF path. Pass --subject.",
                      file=sys.stderr)
                return 2
        if class_num is None or chapter_num is None:
            print("--pdf requires --class and --chapter (used for run id, "
                  "voice band, and image-bucket lookup).", file=sys.stderr)
            return 2

    if subject is None or class_num is None or chapter_num is None:
        print("usage: generate --pdf <path> --class N --chapter M "
              "[--subject S] OR generate <subject> <class> <chapter>",
              file=sys.stderr)
        return 2
    if subject not in cfg["subjects"]:
        print(f"unknown subject: {subject}. Known: {list(cfg['subjects'])}",
              file=sys.stderr)
        return 2

    runs_dir = ROOT / cfg["subjects"][subject]["runs_dir"]
    ts = time.strftime("%Y%m%d_%H%M%S")
    run_id = f"c{class_num:02d}_ch{chapter_num:02d}_{ts}"
    run_dir = runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    rs = state_mod.RunState(
        run_id=run_id, subject=subject,
        class_num=class_num, chapter_num=chapter_num,
        run_dir=run_dir,
    )
    rs.save()
    print(f"started run: {run_dir}")

    if pdf_path is not None:
        print(f"extracting source PDF: {pdf_path}")
        text = extract_pdf_text(pdf_path)
        (run_dir / "source_extracted.txt").write_text(text, encoding="utf-8")

        # Also extract embedded images so Stage 3's mandatory image gate is
        # satisfied without needing GCS or a manually-supplied folder.
        images_dir = run_dir / "images"
        manifest = extract_pdf_embedded_images(pdf_path, images_dir)
        (run_dir / "00_asset_fetch.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8")
        n_unique = len(manifest["downloaded"])
        n_dupes = manifest["duplicates_skipped"]
        n_total = manifest["total_image_objects"]
        print(f"extracted {n_unique} unique image(s) from PDF "
              f"({n_total} total, {n_dupes} dupes deduped) → {images_dir}")

        # Record the source for provenance.
        (run_dir / "provenance").mkdir(parents=True, exist_ok=True)
        (run_dir / "provenance" / "source.json").write_text(
            json.dumps({"pdf_path": str(pdf_path),
                        "extracted_chars": len(text),
                        "extracted_images": n_unique}, indent=2),
            encoding="utf-8")
        rs.notes.append(
            f"source pdf: {pdf_path} ({len(text)} chars, {n_unique} images)")
        rs.save()

    return auto_drive(rs, cfg, args.stop_after)


def cmd_resume(args: argparse.Namespace) -> int:
    cfg = _config()
    run_dir = cli_mod._find_run_dir(args.run_id, cfg)
    if not run_dir:
        print(f"run not found: {args.run_id}", file=sys.stderr)
        return 2
    rs = state_mod.RunState.load(run_dir)
    return auto_drive(rs, cfg, args.stop_after)


def cmd_status(args: argparse.Namespace) -> int:
    return cli_mod.cmd_status(args)


def main(argv: list[str] | None = None) -> int:
    # Shortcut: `python run_pipeline.py <path/to/file.pdf> [--class N --chapter M]`
    # is rewritten to `generate --pdf <path>` so users can drop a PDF in directly.
    raw = list(sys.argv[1:] if argv is None else argv)
    if raw and raw[0].lower().endswith(".pdf") and Path(raw[0]).exists():
        raw = ["generate", "--pdf", raw[0], *raw[1:]]
        # Auto-fill class/chapter from filename if the user didn't pass them.
        if "--class" not in raw and "--chapter" not in raw:
            meta = derive_meta_from_filename(Path(raw[2]))
            if meta:
                raw += ["--class", str(meta["class_num"]),
                        "--chapter", str(meta["chapter_num"])]
                print(f"(inferred from filename: subject={meta['subject']}, "
                      f"class={meta['class_num']}, chapter={meta['chapter_num']})",
                      file=sys.stderr)
        argv = raw

    p = argparse.ArgumentParser(
        prog="run_pipeline",
        description="Run the 9-stage pipeline end-to-end via OpenRouter.")
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser(
        "generate",
        help="start a new chapter run. Either: --pdf <path> --class N --chapter M "
             "(subject inferred from path or pass --subject), OR positional "
             "<subject> <class> <chapter>.")
    g.add_argument("subject", nargs="?", default=None,
                   help="subject (math/science/social_science). Inferred from "
                        "--pdf path if it lives under subjects/<subject>/.")
    g.add_argument("class_num", nargs="?", type=int, default=None)
    g.add_argument("chapter_num", nargs="?", type=int, default=None)
    g.add_argument("--pdf", default=None,
                   help="path to source PDF. The orchestrator extracts its text "
                        "and feeds it into Stage 1 ingestion.")
    g.add_argument("--subject", dest="subject_flag", default=None,
                   help="explicit subject (overrides positional + path inference)")
    g.add_argument("--class", dest="class_flag", type=int, default=None)
    g.add_argument("--chapter", dest="chapter_flag", type=int, default=None)
    g.add_argument("--stop-after", default=None)
    g.set_defaults(func=cmd_generate)

    r = sub.add_parser("resume", help="resume an existing run")
    r.add_argument("run_id")
    r.add_argument("--stop-after", default=None)
    r.set_defaults(func=cmd_resume)

    s = sub.add_parser("status", help="show stage status of a run")
    s.add_argument("run_id")
    s.set_defaults(func=cmd_status)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
