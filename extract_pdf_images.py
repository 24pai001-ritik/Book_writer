"""Extract embedded images from a PDF, dedupe by content hash, save to a folder.

Usage:
    python extract_pdf_images.py <pdf_path> <out_dir>

NCERT PDFs often repeat decorative/header/footer images on every page. We
deduplicate by SHA-256 of the image bytes so only unique figures land in
out_dir.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pypdf


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: python extract_pdf_images.py <pdf> <out_dir>", file=sys.stderr)
        return 2
    pdf = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve()
    if not pdf.exists():
        print(f"pdf not found: {pdf}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)

    reader = pypdf.PdfReader(str(pdf))
    seen: dict[str, str] = {}  # sha256 -> filename written
    n_total = 0
    n_unique = 0
    n_skipped_dupes = 0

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
                n_skipped_dupes += 1
                continue
            ext = Path(img.name).suffix or ".bin"
            # Keep page-and-index hint in filename to help the cataloger correlate.
            stem = pdf.stem
            outname = f"{stem}_p{page_idx:02d}_i{img_idx:02d}{ext}"
            outpath = out / outname
            outpath.write_bytes(data)
            seen[digest] = outname
            n_unique += 1
            print(f"  page {page_idx:>2} img {img_idx} -> {outname} ({len(data)} bytes)")

    print(f"\nextracted {n_unique} unique image(s) "
          f"(out of {n_total} total; skipped {n_skipped_dupes} duplicates)")
    print(f"target: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
