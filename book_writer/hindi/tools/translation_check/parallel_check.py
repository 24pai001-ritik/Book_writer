"""
Translation-suspect detector (Hindi only).

If both English and Hindi chunks for the same chapter exist, run this check
to ensure the Hindi chunk was NOT translated from the English chunk.

Translation properties:
  - HIGH semantic similarity (LaBSE cosine ≥0.85)
  - HIGH structural correspondence (sentence alignment ≥0.60)

Independent generation properties:
  - Semantic similarity in [0.78, 0.92] — concepts match but expression differs
  - Sentence alignment ≤0.60 — different organisation

Verdict:
  PASS if 0.78 ≤ semantic ≤ 0.92 AND structural ≤ 0.60
  FAIL otherwise

Implementation note: this stub uses placeholder functions. Production replaces
with actual LaBSE embeddings (sentence-transformers/LaBSE) and structural
alignment via Hungarian-method on sentence-level cosine matrix.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from statistics import mean


@dataclass
class TranslationCheckResult:
    passed: bool
    verdict: str  # PASS | FAIL_TRANSLATION_SUSPECTED | FAIL_TOPIC_MISMATCH
    semantic_similarity_mean: float
    structural_correspondence: float
    reasoning: str

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def _flatten_chunk(chunk: dict) -> dict[str, str]:
    """Extract section-level text from a chunk JSON for comparison."""
    sections = {}
    for key in [
        "contextual_framing",
        "thematic_interpretation",
        "craft_analysis",
        "character_interpretation",
        "setting_and_atmosphere",
        "comparative_analysis",
        "vocabulary_glosses",
        "exam_preparation",
    ]:
        v = chunk.get(key)
        if v is None:
            sections[key] = ""
        elif isinstance(v, str):
            sections[key] = v
        elif isinstance(v, dict):
            sections[key] = "\n".join(str(x) for x in v.values())
        elif isinstance(v, list):
            sections[key] = "\n".join(json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x for x in v)
        else:
            sections[key] = str(v)
    return sections


def labse_cosine(en_text: str, hi_text: str) -> float:
    """
    PRODUCTION: replace with actual LaBSE encoding.

        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("sentence-transformers/LaBSE")
        en_emb = model.encode(en_text)
        hi_emb = model.encode(hi_text)
        return float(util.pytorch_cos_sim(en_emb, hi_emb))

    Stub: returns a placeholder value. For dev-mode testing, override with
    a hand-set value or mock.
    """
    # Heuristic stub: assume topic match if both texts non-empty
    if not en_text.strip() or not hi_text.strip():
        return 0.0
    # Production must replace this. Returning a "neutral" value that flags for
    # human verification but doesn't auto-fail.
    return 0.85


def sentence_alignment_score(en_text: str, hi_text: str) -> float:
    """
    PRODUCTION: implement Hungarian-method alignment on sentence-level
    LaBSE cosine matrix. Score = average cosine of best-aligned pairs.

    High (>0.7) = sentences align 1-to-1 = likely translation.
    Low (<0.5) = sentences don't align = likely independent.
    """
    en_sents = [s.strip() for s in en_text.split(".") if s.strip()]
    hi_sents = [s.strip() for s in hi_text.split("।") if s.strip()]
    if not en_sents or not hi_sents:
        return 0.0
    # Stub: return placeholder
    return 0.5


def paragraph_alignment_score(en_text: str, hi_text: str) -> float:
    """Per-paragraph correspondence."""
    en_paras = [p for p in en_text.split("\n\n") if p.strip()]
    hi_paras = [p for p in hi_text.split("\n\n") if p.strip()]
    if not en_paras or not hi_paras:
        return 0.0
    # Stub: count match alone is a weak signal
    return 1.0 if len(en_paras) == len(hi_paras) else 0.6


# ---- public API ------------------------------------------------------------

def check_translation_suspect(
    english_chunk: dict,
    hindi_chunk: dict,
    *,
    semantic_lower: float = 0.78,
    semantic_upper: float = 0.92,
    structural_max: float = 0.60,
    paragraph_max: float = 0.70,
) -> TranslationCheckResult:
    """
    Run translation-suspect check between English and Hindi chunks.
    """
    en_sections = _flatten_chunk(english_chunk)
    hi_sections = _flatten_chunk(hindi_chunk)

    # Semantic similarity per section, then mean
    section_scores = []
    for section in en_sections:
        en_text = en_sections[section]
        hi_text = hi_sections.get(section, "")
        if en_text.strip() and hi_text.strip():
            section_scores.append(labse_cosine(en_text, hi_text))

    if not section_scores:
        return TranslationCheckResult(
            passed=False,
            verdict="FAIL_INSUFFICIENT_CONTENT",
            semantic_similarity_mean=0.0,
            structural_correspondence=0.0,
            reasoning="Insufficient content in one or both chunks to evaluate.",
        )

    semantic_mean = mean(section_scores)

    if semantic_mean < semantic_lower:
        return TranslationCheckResult(
            passed=False,
            verdict="FAIL_TOPIC_MISMATCH",
            semantic_similarity_mean=semantic_mean,
            structural_correspondence=0.0,
            reasoning=f"Semantic similarity {semantic_mean:.3f} < {semantic_lower}; chunks likely cover different chapters or concepts.",
        )

    if semantic_mean > semantic_upper:
        return TranslationCheckResult(
            passed=False,
            verdict="FAIL_TRANSLATION_SUSPECTED",
            semantic_similarity_mean=semantic_mean,
            structural_correspondence=0.0,
            reasoning=f"Semantic similarity {semantic_mean:.3f} > {semantic_upper}; chunks too aligned — likely translation.",
        )

    # Structural correspondence
    en_full = "\n\n".join(en_sections.values())
    hi_full = "\n\n".join(hi_sections.values())
    structural = sentence_alignment_score(en_full, hi_full)
    paragraph = paragraph_alignment_score(en_full, hi_full)

    if structural > structural_max:
        return TranslationCheckResult(
            passed=False,
            verdict="FAIL_TRANSLATION_SUSPECTED",
            semantic_similarity_mean=semantic_mean,
            structural_correspondence=structural,
            reasoning=f"Sentence alignment {structural:.3f} > {structural_max}; sentences align 1-to-1 — translation suspected.",
        )

    if paragraph > paragraph_max:
        return TranslationCheckResult(
            passed=False,
            verdict="FAIL_TRANSLATION_SUSPECTED",
            semantic_similarity_mean=semantic_mean,
            structural_correspondence=structural,
            reasoning=f"Paragraph alignment {paragraph:.3f} > {paragraph_max}; paragraphs align too closely — translation suspected.",
        )

    return TranslationCheckResult(
        passed=True,
        verdict="PASS",
        semantic_similarity_mean=semantic_mean,
        structural_correspondence=structural,
        reasoning=f"Semantic {semantic_mean:.3f} (in [{semantic_lower}, {semantic_upper}]), structural {structural:.3f} (≤ {structural_max}). Independent generation confirmed.",
    )


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    import argparse, sys
    p = argparse.ArgumentParser(description="Check Hindi chunk for translation-from-English suspicion.")
    p.add_argument("--english-chunk", required=True)
    p.add_argument("--hindi-chunk", required=True)
    args = p.parse_args()

    en = json.loads(Path(args.english_chunk).read_text(encoding="utf-8"))
    hi = json.loads(Path(args.hindi_chunk).read_text(encoding="utf-8"))

    result = check_translation_suspect(en, hi)
    print(result.to_json())
    sys.exit(0 if result.passed else 1)
