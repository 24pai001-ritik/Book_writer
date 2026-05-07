"""Hindi PD source fetcher — wraps English with Hindi domain allow-list."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3]))

from english.tools.pd_sourcer.fetch import (  # noqa: E402, F401
    FetchResult,
    fetch_for_chunk,
    HINDI_APPROVED_DOMAINS,
    FORBIDDEN_DOMAINS,
)


def fetch_hindi(
    *,
    chunk_id: str,
    author: str,
    work_title: str,
    out_dir: Path,
    pd_manifest_path: Path,
) -> FetchResult:
    return fetch_for_chunk(
        chunk_id=chunk_id,
        author=author,
        work_title=work_title,
        language="hindi",
        out_dir=out_dir,
        pd_manifest_path=pd_manifest_path,
    )


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--chunk-id", required=True)
    p.add_argument("--author", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--manifest", required=True)
    args = p.parse_args()
    result = fetch_hindi(
        chunk_id=args.chunk_id, author=args.author, work_title=args.work,
        out_dir=Path(args.out_dir), pd_manifest_path=Path(args.manifest),
    )
    print(result.to_json())
