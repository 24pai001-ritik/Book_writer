"""
PD source fetcher — Agent 3 implementation.

Fetches public-domain source texts from the approved registry, computes
SHA-256 hash, and submits to OpenTimestamps for Bitcoin anchoring.

Approved source registry: _shared/pd_manifest/pd_authors.json

Inputs to fetch_for_chunk():
  - chunk_id
  - author
  - work_title (or work_slug)
  - language ("english" | "hindi")

Output:
  - pd_source.txt with NFC-normalised text (Hindi)
  - pd_source_provenance.json with fetch URL, sha256, timestamp, OTS proof ref
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

# ---- Approved source registry (loaded from _shared/pd_manifest) ------------

def load_pd_manifest(manifest_path: Path) -> dict:
    return json.loads(manifest_path.read_text(encoding="utf-8"))


# ---- Approved source patterns ----------------------------------------------

ENGLISH_APPROVED_DOMAINS = {
    "gutenberg.org",       # Project Gutenberg
    "archive.org",         # Internet Archive (PD only)
    "wikisource.org",      # Wikisource
    "poetryfoundation.org",  # Poetry Foundation (verify per-poem PD)
    "projectgutenberg.org",
}

HINDI_APPROVED_DOMAINS = {
    "hindisamay.com",      # Government-backed PD-only
    "kavitakosh.org",      # Hindi Samay-affiliated; PD poems
    "archive.org",         # Internet Archive DLI explicit-PD only
}

FORBIDDEN_DOMAINS = {
    "ncert.nic.in",        # NCERT — never source from here
    "ePathshala",
    "byjus.com", "vedantu.com", "extramarks.com", "topper.com",
    "oswaalbooks.com", "arihantbooks.com", "educart.co",
}


@dataclass
class FetchResult:
    success: bool
    chunk_id: str
    author: str
    work_title: str
    language: str
    source_url: str = ""
    source_text_path: str = ""
    sha256: str = ""
    fetched_at: str = ""
    nfc_normalized: bool = False
    word_count: int = 0
    failures: list[str] = None
    ots_anchored: bool = False
    ots_proof_path: str = ""

    def __post_init__(self):
        if self.failures is None:
            self.failures = []

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


# ---- Fetch implementations -------------------------------------------------

def fetch_url(url: str) -> str:
    """
    Fetch URL contents. Production: handle Project Gutenberg's UTF-8 encoding,
    Internet Archive's various formats, Hindi Samay's HTML scraping.
    """
    # Stub — production uses requests + appropriate parsing per source
    raise NotImplementedError(
        f"fetch_url is a stub. Implement source-specific fetching. URL: {url}"
    )


def fetch_for_chunk(
    *,
    chunk_id: str,
    author: str,
    work_title: str,
    language: str,
    out_dir: Path,
    pd_manifest_path: Path,
) -> FetchResult:
    """
    Top-level: look up author in manifest, find work URL, fetch, hash, anchor.
    """
    manifest = load_pd_manifest(pd_manifest_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    result = FetchResult(
        success=False,
        chunk_id=chunk_id,
        author=author,
        work_title=work_title,
        language=language,
        fetched_at=datetime.now(timezone.utc).isoformat(),
    )

    # Find author in manifest
    authors_list = manifest.get(language, {}).get("authors", [])
    author_entry = None
    for a in authors_list:
        if a.get("name") == author:
            author_entry = a
            break

    if author_entry is None:
        result.failures.append(f"AUTHOR_NOT_IN_MANIFEST: {author} not in {language} PD manifest")
        return result

    # Verify PD status (death_year + 60 < current_year)
    death_year = author_entry.get("death_year")
    if death_year is None:
        result.failures.append(f"AUTHOR_DEATH_YEAR_UNKNOWN: cannot verify PD status for {author}")
        return result
    current_year = datetime.now().year
    if death_year + 60 >= current_year:
        result.failures.append(f"AUTHOR_NOT_PD: {author} died {death_year}; PD only after {death_year + 60}")
        return result

    # Find work in author's works
    works = author_entry.get("approved_sources", [])
    work_entry = None
    for w in works:
        if w.get("title") == work_title or w.get("slug") == work_title:
            work_entry = w
            break

    if work_entry is None:
        result.failures.append(f"WORK_NOT_IN_MANIFEST: {work_title} not in {author}'s approved sources")
        return result

    # Fetch
    url = work_entry.get("url")
    domain_check = _domain_allowed(url, language)
    if not domain_check:
        result.failures.append(f"DOMAIN_NOT_APPROVED: {url}")
        return result

    result.source_url = url
    try:
        text = fetch_url(url)
    except NotImplementedError as e:
        result.failures.append(f"FETCH_NOT_IMPLEMENTED: {e}")
        return result
    except Exception as e:  # noqa: BLE001 — Phase-0 stub; production adds specific handlers
        result.failures.append(f"FETCH_FAILED: {e}")
        return result

    # NFC normalise (mandatory for Hindi, recommended for English)
    text = unicodedata.normalize("NFC", text)
    result.nfc_normalized = True

    # Hash
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    result.sha256 = sha

    # Save
    out_path = out_dir / f"pd_source_{chunk_id}.txt"
    out_path.write_text(text, encoding="utf-8")
    result.source_text_path = str(out_path)
    result.word_count = len(text.split())

    # Provenance
    prov_path = out_dir / f"pd_source_{chunk_id}_provenance.json"
    provenance = {
        "schema": "pd-source-1.0",
        "chunk_id": chunk_id,
        "author": author,
        "work_title": work_title,
        "language": language,
        "source_url": url,
        "fetched_at": result.fetched_at,
        "sha256": sha,
        "nfc_normalized": True,
        "word_count": result.word_count,
        "death_year": death_year,
        "pd_from": death_year + 60 + 1,  # PD effective Jan 1 of (death_year + 61)
        "source_path": str(out_path),
    }
    prov_path.write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")

    # OTS anchor scheduling note (actual anchoring batched weekly)
    result.ots_anchored = False
    result.ots_proof_path = f"<pending: weekly batch>"

    result.success = True
    return result


def _domain_allowed(url: str, language: str) -> bool:
    if not url:
        return False
    for forbidden in FORBIDDEN_DOMAINS:
        if forbidden in url:
            return False
    approved = ENGLISH_APPROVED_DOMAINS if language == "english" else HINDI_APPROVED_DOMAINS
    return any(d in url for d in approved)


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Fetch a PD source for a chunk.")
    p.add_argument("--chunk-id", required=True)
    p.add_argument("--author", required=True)
    p.add_argument("--work", required=True, help="Work title or slug")
    p.add_argument("--language", required=True, choices=["english", "hindi"])
    p.add_argument("--out-dir", required=True)
    p.add_argument("--manifest", required=True, help="Path to _shared/pd_manifest/pd_authors.json")
    args = p.parse_args()

    result = fetch_for_chunk(
        chunk_id=args.chunk_id,
        author=args.author,
        work_title=args.work,
        language=args.language,
        out_dir=Path(args.out_dir),
        pd_manifest_path=Path(args.manifest),
    )
    print(result.to_json())
