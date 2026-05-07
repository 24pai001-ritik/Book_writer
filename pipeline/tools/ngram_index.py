"""Build a SQLite n-gram index from a subject's corpus/ directory.

Index supports 5/6/7/8-grams. Used by the chinese-wall pre-flight (5-gram) and
by the compliance auditor (6/8-gram overlap).
"""
from __future__ import annotations
import re, sqlite3
from pathlib import Path

_TOK = re.compile(r"\w+")
_NS = (5, 6, 7, 8)


def _extract_pdf_text(p: Path) -> str:
    try:
        import pdfplumber  # type: ignore
    except ImportError:
        return ""
    parts: list[str] = []
    with pdfplumber.open(str(p)) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            parts.append(t)
    return "\n".join(parts)


def build_index(corpus_dir: Path, out_db: Path) -> Path:
    out_db.parent.mkdir(parents=True, exist_ok=True)
    if out_db.exists():
        out_db.unlink()
    conn = sqlite3.connect(out_db)
    cur = conn.cursor()
    cur.execute("CREATE TABLE ngrams (n INTEGER, text TEXT, PRIMARY KEY (n, text))")
    cur.execute("CREATE INDEX idx_n ON ngrams(n)")

    txt_paths = list(corpus_dir.rglob("*.pdf")) + list(corpus_dir.rglob("*.txt"))
    seen: dict[int, set[str]] = {n: set() for n in _NS}
    for p in txt_paths:
        text = _extract_pdf_text(p) if p.suffix.lower() == ".pdf" else p.read_text(encoding="utf-8", errors="ignore")
        toks = [t.lower() for t in _TOK.findall(text)]
        for n in _NS:
            for i in range(len(toks) - n + 1):
                seen[n].add(" ".join(toks[i:i + n]))
    for n in _NS:
        cur.executemany("INSERT OR IGNORE INTO ngrams (n, text) VALUES (?, ?)",
                        [(n, g) for g in seen[n]])
    conn.commit()
    conn.close()
    return out_db
