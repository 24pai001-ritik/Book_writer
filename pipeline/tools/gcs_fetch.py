"""GCS image fetch.

Lists and downloads chapter images from a Google Cloud Storage bucket. The
pipeline calls this once per chapter, before Stage 3 (asset cataloger) runs.

Path resolution is layered:
  1) explicit `gcs_image_path` on the subject config wins.
  2) otherwise the subject's `gcs_image_path_template` is filled with
     {grade} and {chapter} from the run.
  3) optional `fallbacks` list is tried in order.

If nothing is found, returns an empty list. The orchestrator turns that into
a MissingAssetsHalt and asks the human what to do.
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Iterable

DEFAULT_BUCKET = os.environ.get("GCP_BUCKET_NAME", "topic-content-images")


def _client():
    from google.cloud import storage  # type: ignore
    creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if creds and not Path(creds).is_absolute():
        # resolve relative to project root
        proj_root = Path(__file__).resolve().parents[2]
        full = proj_root / creds
        if full.exists():
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(full)
    return storage.Client()


def list_chapter_images(
    bucket: str,
    path: str,
    extensions: Iterable[str] = (".png", ".jpg", ".jpeg", ".webp", ".svg"),
) -> list[dict]:
    client = _client()
    b = client.bucket(bucket)
    out = []
    for blob in client.list_blobs(b, prefix=path):
        if blob.name.endswith("/"):
            continue
        if not any(blob.name.lower().endswith(ext) for ext in extensions):
            continue
        out.append({
            "gcs_uri": f"gs://{bucket}/{blob.name}",
            "filename": blob.name.rsplit("/", 1)[-1],
            "size_bytes": blob.size,
        })
    return out


def download_images(
    bucket: str,
    blobs_meta: list[dict],
    dest_dir: Path,
) -> list[dict]:
    client = _client()
    b = client.bucket(bucket)
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for m in blobs_meta:
        gcs_uri = m["gcs_uri"]
        # gs://bucket/path → strip prefix to get blob path
        blob_path = gcs_uri.split("/", 3)[-1]
        local_path = dest_dir / m["filename"]
        b.blob(blob_path).download_to_filename(str(local_path))
        out.append({**m, "local_path": str(local_path)})
    return out


def resolve_image_path(subject_cfg: dict, class_num: int, chapter_num: int) -> tuple[str, list[str]]:
    """Return (bucket, [paths_to_try]) from a subject's config."""
    bucket = subject_cfg.get("gcs_bucket", DEFAULT_BUCKET)
    paths: list[str] = []
    if "gcs_image_path" in subject_cfg:
        paths.append(subject_cfg["gcs_image_path"])
    if "gcs_image_path_template" in subject_cfg:
        paths.append(subject_cfg["gcs_image_path_template"].format(
            grade=class_num, chapter=chapter_num,
        ))
    for fb in subject_cfg.get("gcs_fallback_path_templates", []):
        paths.append(fb.format(grade=class_num, chapter=chapter_num))
    return bucket, paths


def fetch_for_chapter(
    subject_cfg: dict, class_num: int, chapter_num: int, dest_dir: Path,
) -> dict:
    """End-to-end fetch. Returns a manifest dict listing what was found and downloaded.

    {"bucket": "...", "tried_paths": [...], "found_path": "..." | None,
     "images": [...], "downloaded": [...]}
    """
    bucket, paths = resolve_image_path(subject_cfg, class_num, chapter_num)
    manifest: dict = {"bucket": bucket, "tried_paths": paths, "found_path": None,
                      "images": [], "downloaded": []}
    for p in paths:
        listed = list_chapter_images(bucket, p)
        if listed:
            manifest["found_path"] = p
            manifest["images"] = listed
            manifest["downloaded"] = download_images(bucket, listed, dest_dir)
            return manifest
    return manifest
