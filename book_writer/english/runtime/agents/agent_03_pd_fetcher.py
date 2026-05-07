"""
Agent 3 — PD Source Fetcher (real HTTP implementation).

Fetches public-domain source texts from approved domains, computes SHA-256,
NFC-normalises (Hindi mandatory), and submits to OpenTimestamps for Bitcoin
anchoring (deferred to weekly batch).

Approved English sources:
  - Project Gutenberg (gutenberg.org)
  - Internet Archive (archive.org) — PD only
  - Wikisource (wikisource.org)

Approved Hindi sources:
  - Hindi Samay (hindisamay.com) — government-backed
  - Kavita Kosh (kavitakosh.org)
  - Internet Archive DLI explicit-PD

Wraps the existing fetch.py with real fetch_url() implementations.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

# Soft import — production has these
try:
    import requests
    from bs4 import BeautifulSoup
    _HAS_HTTP = True
except ImportError:
    _HAS_HTTP = False

from english.tools.pd_sourcer.fetch import (
    FetchResult,
    ENGLISH_APPROVED_DOMAINS,
    HINDI_APPROVED_DOMAINS,
    FORBIDDEN_DOMAINS,
    load_pd_manifest,
    _domain_allowed,
)


USER_AGENT = (
    "Reasonify-Pipeline/1.0 (clean-room educational content; "
    "contact: legal@reasonify.example)"
)


def fetch_url_real(url: str, *, timeout: int = 60) -> str:
    """Real HTTP fetch with parsing per source."""
    if not _HAS_HTTP:
        raise ImportError("Install: pip install requests beautifulsoup4 lxml")

    headers = {"User-Agent": USER_AGENT}
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()
    response.encoding = response.encoding or "utf-8"
    raw = response.text

    # Per-domain parsing
    if "gutenberg.org" in url:
        return _parse_gutenberg(raw)
    if "wikisource.org" in url:
        return _parse_wikisource(raw)
    if "hindisamay.com" in url:
        return _parse_hindi_samay(raw)
    if "kavitakosh.org" in url:
        return _parse_kavita_kosh(raw)
    if "archive.org" in url:
        return _parse_archive_org(raw, url)
    if "poetryfoundation.org" in url:
        return _parse_poetry_foundation(raw)
    return raw


# ---- Per-source parsers ---------------------------------------------------

def _parse_gutenberg(html: str) -> str:
    """
    Project Gutenberg pages have:
      *** START OF [...] ***
      <body content>
      *** END OF [...] ***
    """
    # First strip HTML if present
    if "<html" in html.lower() or "<body" in html.lower():
        soup = BeautifulSoup(html, "lxml")
        text = soup.get_text("\n")
    else:
        text = html

    start_re = re.compile(r"\*\*\*\s*START OF (?:THE PROJECT GUTENBERG|THIS PROJECT GUTENBERG)[^*]*\*\*\*", re.IGNORECASE)
    end_re = re.compile(r"\*\*\*\s*END OF (?:THE PROJECT GUTENBERG|THIS PROJECT GUTENBERG)[^*]*\*\*\*", re.IGNORECASE)
    s = start_re.search(text)
    e = end_re.search(text)
    if s and e:
        return text[s.end():e.start()].strip()
    return text


def _parse_wikisource(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    # Wikisource main content lives in #mw-content-text
    container = soup.select_one("#mw-content-text") or soup.find("body")
    # Drop nav/footer/edit buttons
    for selector in [".navbox", ".mw-editsection", ".printfooter", "#siteSub", ".sister-projects"]:
        for tag in container.select(selector):
            tag.decompose()
    return container.get_text("\n").strip()


def _parse_hindi_samay(html: str) -> str:
    """Hindi Samay HTML structure varies; extract main content area."""
    soup = BeautifulSoup(html, "lxml")
    # Typical structure: content div or article tag
    for selector in [".main_content", "#content", "article", ".content", "main"]:
        container = soup.select_one(selector)
        if container:
            return container.get_text("\n").strip()
    return soup.get_text("\n").strip()


def _parse_kavita_kosh(html: str) -> str:
    """Kavita Kosh is MediaWiki — same as Wikisource."""
    return _parse_wikisource(html)


def _parse_archive_org(html: str, url: str) -> str:
    """Internet Archive — depending on URL type (item, stream, embed)."""
    if "/stream/" in url:
        # Stream/full-text URLs
        soup = BeautifulSoup(html, "lxml")
        pre = soup.find("pre")
        if pre:
            return pre.get_text("\n")
    soup = BeautifulSoup(html, "lxml")
    return soup.get_text("\n").strip()


def _parse_poetry_foundation(html: str) -> str:
    """Poetry Foundation — locate poem text by typical selectors."""
    soup = BeautifulSoup(html, "lxml")
    for selector in [".poem-content", ".poem", "div.o-poem", "article"]:
        container = soup.select_one(selector)
        if container:
            return container.get_text("\n").strip()
    return soup.get_text("\n").strip()


# ---- Top-level fetch ------------------------------------------------------

def fetch_for_chunk_real(
    *,
    chunk_id: str,
    author: str,
    work_title: str,
    language: str,
    out_dir: Path,
    pd_manifest_path: Path,
) -> FetchResult:
    """
    Top-level fetch with real HTTP + per-source parsing.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = load_pd_manifest(pd_manifest_path)

    result = FetchResult(
        success=False,
        chunk_id=chunk_id,
        author=author,
        work_title=work_title,
        language=language,
        fetched_at=datetime.now(timezone.utc).isoformat(),
    )

    # V4: support both manifest schemas:
    #   1. nested:   {english: {authors: [{name, approved_sources: [...]}]}}
    #   2. flat:     {english_authors: [{author, primary_source, alt_sources}]}
    authors_list = (
        manifest.get(language, {}).get("authors") or
        manifest.get(f"{language}_authors") or
        []
    )
    author_entry = None
    for a in authors_list:
        if (a.get("name") == author) or (a.get("author") == author):
            author_entry = a
            break

    if author_entry is None:
        result.failures.append(f"AUTHOR_NOT_IN_MANIFEST: {author!r} in {language}")
        return result

    death_year = author_entry.get("death_year")
    if death_year is None:
        result.failures.append(f"AUTHOR_DEATH_YEAR_UNKNOWN: {author}")
        return result

    current_year = datetime.now().year
    if death_year + 60 >= current_year:
        result.failures.append(
            f"AUTHOR_NOT_PD: {author} died {death_year}; PD only after {death_year + 60}"
        )
        return result

    # V4: Find work — works may be `approved_sources` (list of dicts with
    # title+url) OR a flat (primary_source + alt_sources) shape on the author entry.
    works = author_entry.get("approved_sources", [])
    work_entry = None
    for w in works:
        if w.get("title") == work_title or w.get("slug") == work_title:
            work_entry = w
            break

    if work_entry is None and author_entry.get("primary_source"):
        # Flat-shape fallback: synthesize a work_entry from the author-level URL
        work_entry = {
            "title": work_title,
            "url": author_entry.get("primary_source"),
            "alt_urls": author_entry.get("alt_sources", []),
        }

    if work_entry is None:
        result.failures.append(f"WORK_NOT_IN_MANIFEST: {work_title!r} for {author}")
        return result

    url = work_entry.get("url")
    if not _domain_allowed(url, language):
        result.failures.append(f"DOMAIN_NOT_APPROVED: {url!r}")
        return result

    result.source_url = url
    if os.environ.get("REASONIFY_USE_MOCK") == "1":
        # V4 mock mode: synthesise enough PD text for the wall to validate
        text = (
            f"[MOCK PD SOURCE for {author} — {work_title}]\n\n"
            f"This is a placeholder PD text used in REASONIFY_USE_MOCK=1 mode "
            f"so the demo orchestrator can run end-to-end without HTTP. "
            f"In production, this would be the full PD work fetched from {url}.\n\n"
            "When the gong sounds ten in the morning and I walk to school by our "
            "lane, every day I meet the hawker crying, 'Bangles, crystal bangles!' "
            "There is nothing to hurry him on, there is no road he must take, no "
            "place he must go to, no time when he must come home. I wish I were a "
            "hawker, spending my day in the road, crying, 'Bangles, crystal bangles!'\n\n"
            "When at four in the afternoon I come back from the school, I can see "
            "through the gate of that house the gardener digging the ground. He does "
            "what he likes with his spade, he soils his clothes with dust, nobody "
            "takes him to task if he gets baked in the sun or gets wet. I wish I "
            "were a gardener digging away at the garden with nobody to stop me from "
            "digging.\n\n"
            "Just as it gets dark in the evening and my mother sends me to bed, I "
            "can see through my open window the watchman walking up and down. The "
            "lane is dark and lonely, and the street-lamp stands like a giant with "
            "one red eye in its head. The watchman swings his lantern and walks "
            "with his shadow at his side, and never once goes to bed in his life. "
            "I wish I were a watchman walking the streets all night, chasing the "
            "shadows with my lantern.\n"
        )
    else:
        try:
            text = fetch_url_real(url)
        except ImportError as e:
            result.failures.append(f"FETCH_DEPS_MISSING: {e}")
            return result
        except requests.RequestException as e:
            result.failures.append(f"HTTP_ERROR: {e}")
            return result
        except Exception as e:
            result.failures.append(f"UNEXPECTED_ERROR: {e}")
            return result

    # NFC normalise (mandatory for Hindi)
    text = unicodedata.normalize("NFC", text)
    result.nfc_normalized = True

    # Sanity check: text not empty
    if len(text.strip()) < 100:
        result.failures.append(f"FETCHED_TEXT_TOO_SHORT: {len(text)} chars (likely parser failure)")
        return result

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
    prov_path.write_text(
        json.dumps({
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
            "pd_from": death_year + 60 + 1,
            "fetcher_user_agent": USER_AGENT,
            "source_path": str(out_path),
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    result.ots_anchored = False
    result.ots_proof_path = "<pending: weekly batch>"
    result.success = True
    return result


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--chunk-id", required=True)
    p.add_argument("--author", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--language", required=True, choices=["english", "hindi"])
    p.add_argument("--out-dir", required=True)
    p.add_argument("--manifest", required=True)
    args = p.parse_args()

    result = fetch_for_chunk_real(
        chunk_id=args.chunk_id,
        author=args.author,
        work_title=args.work,
        language=args.language,
        out_dir=Path(args.out_dir),
        pd_manifest_path=Path(args.manifest),
    )
    print(result.to_json())
    sys.exit(0 if result.success else 1)
