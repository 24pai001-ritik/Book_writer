"""
NCERT edition diff workflow.

When NCERT releases a new edition (e.g., NCF-SE-2026 Class 9 replacing
Beehive 2024), this tool identifies which Reasonify chunks need:
  - REGENERATE — content changed materially
  - REMAP — section order changed but content largely preserved
  - UNAFFECTED — chapter unchanged in new edition
  - HUMAN_REVIEW — uncertain; needs editorial decision

Workflow:
  1. Drop new NCERT edition PDFs into ncert_corpus/<new_edition>/
  2. Run this tool with --old-edition <old> --new-edition <new>
  3. Tool produces a diff report listing every chunk that maps to old
     edition + recommended action
  4. Editorial team reviews report; runs batch regeneration for REGENERATE
     items + remapping job for REMAP items

This is an architectural piece I called out as missing — the edition tag
exists on every chunk but the workflow that ACTS on edition drift didn't.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from english.tools._common.pdf_extractor import extract_pdf
from english.tools.similarity.cosine_check_real import (
    embed_text, cosine, embed_batch, split_sentences,
)


SOFT_CHANGE_THRESHOLD = 0.92  # cosine: above = essentially same
SECTION_REORDER_THRESHOLD = 0.85  # below = significant reorder


@dataclass
class ChapterDiff:
    chapter_id: str
    title: str
    old_edition: str
    new_edition: str
    old_pdf_path: str = ""
    new_pdf_path: str = ""
    overall_similarity: float = 0.0
    sections_compared: int = 0
    sections_changed_significantly: int = 0
    new_sections_added: int = 0
    sections_removed: int = 0
    recommended_action: str = "UNAFFECTED"  # REGENERATE | REMAP | UNAFFECTED | HUMAN_REVIEW
    notes: list[str] = field(default_factory=list)
    chunks_affected: list[str] = field(default_factory=list)


@dataclass
class EditionDiffReport:
    schema: str = "edition-diff-report-1.0"
    old_edition: str = ""
    new_edition: str = ""
    generated_at: str = ""
    chapters: list[ChapterDiff] = field(default_factory=list)

    @property
    def regenerate_count(self) -> int:
        return sum(1 for c in self.chapters if c.recommended_action == "REGENERATE")

    @property
    def remap_count(self) -> int:
        return sum(1 for c in self.chapters if c.recommended_action == "REMAP")

    @property
    def review_count(self) -> int:
        return sum(1 for c in self.chapters if c.recommended_action == "HUMAN_REVIEW")

    def to_dict(self) -> dict:
        d = asdict(self)
        d["regenerate_count"] = self.regenerate_count
        d["remap_count"] = self.remap_count
        d["review_count"] = self.review_count
        return d


def find_chapter_pairs(old_dir: Path, new_dir: Path) -> list[tuple[Path, Path]]:
    """Match chapters by filename across editions."""
    pairs = []
    new_files = {p.stem.lower(): p for p in new_dir.glob("*.pdf")}
    for old_pdf in old_dir.glob("*.pdf"):
        key = old_pdf.stem.lower()
        # Try exact match first, then prefix
        if key in new_files:
            pairs.append((old_pdf, new_files[key]))
        else:
            # Heuristic: look for a 'ch7' / 'chapter_7' style match
            old_chnum = _extract_chapter_number(old_pdf.stem)
            if old_chnum:
                for new_key, new_p in new_files.items():
                    if _extract_chapter_number(new_p.stem) == old_chnum:
                        pairs.append((old_pdf, new_p))
                        break
    return pairs


def _extract_chapter_number(stem: str) -> str | None:
    import re
    m = re.search(r"(?:ch|chapter)[_\s-]?(\d+)", stem.lower())
    return m.group(1) if m else None


def diff_chapter(old_pdf: Path, new_pdf: Path,
                 old_edition: str, new_edition: str,
                 language: str = "english") -> ChapterDiff:
    """Compute similarity-based diff between two NCERT chapter editions."""
    diff = ChapterDiff(
        chapter_id=old_pdf.stem,
        title="",
        old_edition=old_edition,
        new_edition=new_edition,
        old_pdf_path=str(old_pdf),
        new_pdf_path=str(new_pdf),
    )

    try:
        old_doc = extract_pdf(old_pdf, language_hint="hin" if language == "hindi" else "eng")
        new_doc = extract_pdf(new_pdf, language_hint="hin" if language == "hindi" else "eng")
        diff.title = old_doc.title or new_doc.title or old_pdf.stem
    except Exception as e:
        diff.recommended_action = "HUMAN_REVIEW"
        diff.notes.append(f"PDF extraction failed: {e}")
        return diff

    old_sentences = split_sentences(old_doc.full_text, language)
    new_sentences = split_sentences(new_doc.full_text, language)
    if not old_sentences or not new_sentences:
        diff.recommended_action = "HUMAN_REVIEW"
        diff.notes.append("Insufficient sentences to compare")
        return diff

    # Embed both sides
    old_texts = [s for s, _ in old_sentences]
    new_texts = [s for s, _ in new_sentences]
    old_embs = embed_batch(old_texts)
    new_embs = embed_batch(new_texts)

    # For each old sentence, find best match in new
    matched_pairs = []
    for old_emb in old_embs:
        best_cos = 0.0
        for new_emb in new_embs:
            c = cosine(old_emb, new_emb)
            if c > best_cos:
                best_cos = c
        matched_pairs.append(best_cos)

    diff.sections_compared = len(matched_pairs)
    diff.sections_changed_significantly = sum(1 for c in matched_pairs if c < SECTION_REORDER_THRESHOLD)
    avg = sum(matched_pairs) / max(len(matched_pairs), 1)
    diff.overall_similarity = avg

    # Heuristic: also see if new edition has many sentences with no
    # match in old (= new sections added)
    for new_emb in new_embs:
        best_cos = 0.0
        for old_emb in old_embs:
            c = cosine(new_emb, old_emb)
            if c > best_cos:
                best_cos = c
        if best_cos < 0.6:
            diff.new_sections_added += 1

    # Decision rules
    if avg >= SOFT_CHANGE_THRESHOLD and diff.new_sections_added <= 2:
        diff.recommended_action = "UNAFFECTED"
        diff.notes.append(f"avg similarity {avg:.2f} ≥ {SOFT_CHANGE_THRESHOLD}; chapter substantially preserved")
    elif avg >= SECTION_REORDER_THRESHOLD and diff.sections_changed_significantly < diff.sections_compared * 0.3:
        diff.recommended_action = "REMAP"
        diff.notes.append(f"sections largely preserved but reordered or lightly edited; remap section refs")
    elif avg < 0.6:
        diff.recommended_action = "REGENERATE"
        diff.notes.append(f"avg similarity {avg:.2f} < 0.6; chapter substantially rewritten")
    else:
        diff.recommended_action = "HUMAN_REVIEW"
        diff.notes.append(f"avg similarity {avg:.2f}; ambiguous — editorial decision needed")

    return diff


def find_affected_chunks(corpus_root: Path, old_edition: str) -> dict[str, list[str]]:
    """
    Scan all generated chunks under corpus_root and group by (chapter_id, edition).
    Returns: {chapter_id: [chunk_id, ...]}
    """
    affected = {}
    for run_dir in corpus_root.rglob("chapter_draft.json"):
        try:
            chunk = json.loads(run_dir.read_text(encoding="utf-8"))
            meta = chunk.get("chapter_metadata", {})
            if meta.get("ncert_edition") == old_edition:
                ch_id = meta.get("ncert_chapter_id") or meta.get("title", "")
                affected.setdefault(ch_id, []).append(str(run_dir))
        except Exception:
            continue
    return affected


def run_diff(
    *,
    old_corpus_dir: Path,
    new_corpus_dir: Path,
    old_edition: str,
    new_edition: str,
    runs_root: Path | None = None,
    language: str = "english",
) -> EditionDiffReport:
    report = EditionDiffReport(
        old_edition=old_edition,
        new_edition=new_edition,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )

    pairs = find_chapter_pairs(old_corpus_dir, new_corpus_dir)
    print(f"Matched {len(pairs)} chapter pairs across editions")

    affected_chunks = find_affected_chunks(runs_root, old_edition) if runs_root else {}

    for old_pdf, new_pdf in pairs:
        print(f"  Diffing {old_pdf.stem}...")
        diff = diff_chapter(old_pdf, new_pdf, old_edition, new_edition, language=language)
        diff.chunks_affected = affected_chunks.get(diff.chapter_id, [])
        report.chapters.append(diff)

    return report


# ---- CLI ------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--old-corpus", required=True, help="Directory of old-edition NCERT PDFs")
    p.add_argument("--new-corpus", required=True, help="Directory of new-edition NCERT PDFs")
    p.add_argument("--old-edition", required=True)
    p.add_argument("--new-edition", required=True)
    p.add_argument("--runs-root", default=None,
                   help="Path to existing chunks (used to identify which chunks need regeneration)")
    p.add_argument("--language", default="english", choices=["english", "hindi"])
    p.add_argument("--output", required=True)
    args = p.parse_args()

    report = run_diff(
        old_corpus_dir=Path(args.old_corpus),
        new_corpus_dir=Path(args.new_corpus),
        old_edition=args.old_edition,
        new_edition=args.new_edition,
        runs_root=Path(args.runs_root) if args.runs_root else None,
        language=args.language,
    )
    Path(args.output).write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDiff report: {args.output}")
    print(f"  REGENERATE: {report.regenerate_count}")
    print(f"  REMAP: {report.remap_count}")
    print(f"  UNAFFECTED: {report.regenerate_count + report.remap_count + report.review_count} of {len(report.chapters)} reviewed")
    print(f"  HUMAN_REVIEW: {report.review_count}")


if __name__ == "__main__":
    main()
