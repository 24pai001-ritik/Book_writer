"""
Bhaavarth eligibility gate (Hindi only).

The hard binary gate that determines whether a chunk for a Hindi poem
chapter may include line-by-line bhaavarth (PD authors only) or must
fall back to substitute analysis (IN_COPYRIGHT authors).

Logic:
    permit_full = (genre == "poetry") AND
                  (death_year is not None) AND
                  (death_year + 60 < current_year) AND
                  (author NOT in §57 forbidden-distortion-only list) AND
                  (translator status verified for translated works)

Anything else → forbid; produce substitute analysis only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

# ---- Whitelist: PD authors approved for bhaavarth (May 2026) ---------------

# Source: _shared/pd_manifest/pd_authors.json (Hindi entries)
# This list is pre-validated against §57 forbidden-distortion catalogue.
PD_BHAAVARTH_WHITELIST: set[str] = {
    "Kabir",
    "Tulsidas",
    "Surdas",
    "Mira (Mirabai)",
    "Raidas (Ravidas)",
    "Lalleshwari (Lalla)",
    "Raskhan",
    "Bharatendu Harishchandra",
    "Mahavir Prasad Dwivedi",
    "Jaishankar Prasad",
    "Subhadra Kumari Chauhan",
    "Suryakant Tripathi 'Nirala'",  # PD 2022
    "Premchand (Munshi Premchand)",  # prose; not bhaavarth subject usually but PD
    "Maithili Sharan Gupt",  # PD 2025
    "Subramania Bharati",
    "Bhushan",
    "Bihari",
    "Keshavdas",
    "Ghananand",
    "Padmakar",
    "Matiram",
    "Dev",
    "Rahul Sankrityayan",  # PD 2024 (prose primarily)
}

# ---- Blacklist: IN_COPYRIGHT (must use substitute analysis) ----------------

IN_COPYRIGHT_BLACKLIST: set[str] = {
    "Harivansh Rai Bachchan",  # PD 2063
    "Ramdhari Singh Dinkar",   # PD 2034
    "Mahadevi Verma",          # PD 2047
    "Sumitranandan Pant",      # PD 2037
    "Sachchidananda Hirananda Vatsyayan 'Agyeya'",  # PD 2047
    "Nagarjun (Vaidyanath Mishra)",  # PD 2058
    "Kunwar Narayan",
    "Raghuvir Sahay",
    "Trilochan",
    "Shamsher Bahadur Singh",
    "Bhavani Prasad Mishra",
    # Generally: any author with death_year > 1965 OR still living
}

# ---- Verdicts --------------------------------------------------------------

Verdict = Literal["PERMIT_FULL", "FORBID_USE_THEMATIC", "FORBID_FLAG_FOR_REVIEW"]


@dataclass
class BhaavarthGateResult:
    verdict: Verdict
    reason: str
    author: str
    death_year: int | None
    in_whitelist: bool
    in_blacklist: bool
    s57_critical: bool


def evaluate_bhaavarth_eligibility(
    *,
    author: str,
    genre: str,
    death_year: int | None,
    current_year: int = None,
    is_translation: bool = False,
    translator_death_year: int | None = None,
) -> BhaavarthGateResult:
    """
    Evaluate whether bhaavarth is permitted for this chapter.

    For non-poetry chapters, returns FORBID with reason 'genre_not_poetry'
    (bhaavarth is poem-only by definition).
    """
    if current_year is None:
        current_year = date.today().year

    # Genre check
    if genre != "poetry":
        return BhaavarthGateResult(
            verdict="FORBID_USE_THEMATIC",
            reason="GENRE_NOT_POETRY: bhaavarth applies only to poetry; use thematic analysis",
            author=author,
            death_year=death_year,
            in_whitelist=False,
            in_blacklist=False,
            s57_critical=False,
        )

    # Blacklist check (IN_COPYRIGHT)
    if author in IN_COPYRIGHT_BLACKLIST:
        return BhaavarthGateResult(
            verdict="FORBID_USE_THEMATIC",
            reason=f"AUTHOR_IN_COPYRIGHT: {author} is in IN_COPYRIGHT blacklist; substitute analysis only",
            author=author,
            death_year=death_year,
            in_whitelist=False,
            in_blacklist=True,
            s57_critical=False,
        )

    # Whitelist check
    if author in PD_BHAAVARTH_WHITELIST:
        # Whitelist authors carry §57 sensitivity — flag for moral-rights guard
        s57_critical = author in {
            "Kabir", "Tulsidas", "Mira (Mirabai)", "Surdas", "Raidas (Ravidas)",
            "Premchand (Munshi Premchand)", "Suryakant Tripathi 'Nirala'",
            "Maithili Sharan Gupt", "Subhadra Kumari Chauhan",
        }

        # Translation case
        if is_translation:
            if translator_death_year is None or (translator_death_year + 60 >= current_year):
                return BhaavarthGateResult(
                    verdict="FORBID_FLAG_FOR_REVIEW",
                    reason=f"TRANSLATOR_NOT_PD: original author {author} is PD but translator status unverified or in copyright",
                    author=author,
                    death_year=death_year,
                    in_whitelist=True,
                    in_blacklist=False,
                    s57_critical=s57_critical,
                )

        return BhaavarthGateResult(
            verdict="PERMIT_FULL",
            reason=f"PD_AUTHOR_WHITELISTED: {author} is in PD whitelist; bhaavarth permitted with §57 guard",
            author=author,
            death_year=death_year,
            in_whitelist=True,
            in_blacklist=False,
            s57_critical=s57_critical,
        )

    # Author not in either list — flag
    if death_year is None:
        return BhaavarthGateResult(
            verdict="FORBID_FLAG_FOR_REVIEW",
            reason=f"AUTHOR_DEATH_YEAR_UNKNOWN: cannot determine PD status for {author}",
            author=author,
            death_year=None,
            in_whitelist=False,
            in_blacklist=False,
            s57_critical=False,
        )

    # Author has known death_year but isn't in either list → use math
    if death_year + 60 < current_year:
        # Mathematically PD but not on whitelist → flag for §57 review before adding to whitelist
        return BhaavarthGateResult(
            verdict="FORBID_FLAG_FOR_REVIEW",
            reason=f"PD_BY_MATH_NOT_VETTED: {author} mathematically PD but not yet vetted for §57 forbidden-distortion catalogue; flag for senior editor review",
            author=author,
            death_year=death_year,
            in_whitelist=False,
            in_blacklist=False,
            s57_critical=False,
        )

    return BhaavarthGateResult(
        verdict="FORBID_USE_THEMATIC",
        reason=f"AUTHOR_LIKELY_IN_COPYRIGHT: {author} death+60 = {death_year + 60} >= current year {current_year}",
        author=author,
        death_year=death_year,
        in_whitelist=False,
        in_blacklist=False,
        s57_critical=False,
    )


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    import argparse, sys
    p = argparse.ArgumentParser(description="Evaluate bhaavarth eligibility for a Hindi chapter.")
    p.add_argument("--author", required=True)
    p.add_argument("--genre", required=True, choices=["poetry", "prose", "drama", "essay"])
    p.add_argument("--death-year", type=int, default=None)
    p.add_argument("--is-translation", action="store_true")
    p.add_argument("--translator-death-year", type=int, default=None)
    args = p.parse_args()

    result = evaluate_bhaavarth_eligibility(
        author=args.author,
        genre=args.genre,
        death_year=args.death_year,
        is_translation=args.is_translation,
        translator_death_year=args.translator_death_year,
    )
    print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
    # Exit code 0 = PERMIT_FULL, 1 = FORBID_USE_THEMATIC, 2 = FORBID_FLAG_FOR_REVIEW
    sys.exit({"PERMIT_FULL": 0, "FORBID_USE_THEMATIC": 1, "FORBID_FLAG_FOR_REVIEW": 2}[result.verdict])
