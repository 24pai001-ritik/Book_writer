"""
L2 (second-language) calibration tool.

Most NCERT English students are L2 learners. Reasonify chunks must be
calibrated for L2 readability without dumbing down.

Heuristics:
  - Sentence length: mean ≤ 15 words for Cl 5–7, ≤ 20 for Cl 8–10
  - Lexical band: Cl 5–6 stays within General Service List (top 2000 English
    words) for >90% of running words
  - Avoid idiomatic constructions L2 learners can't decode
  - Concrete-before-abstract: introduce concrete examples before abstractions
  - One new concept per paragraph

This stub provides interface only. Production: integrate readability
libraries (textstat / spacy + custom L2 lexical-band model).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path

# Simplified GSL-like top-1000 word list. Production: use full GSL or
# Children's Book Test corpus frequencies.
TOP_2000_GSL_PARTIAL = {
    "the", "a", "an", "and", "or", "but", "is", "was", "are", "were",
    "I", "you", "he", "she", "it", "we", "they", "this", "that",
    "go", "come", "see", "know", "think", "want", "say", "tell",
    "give", "take", "make", "do", "have", "be", "get", "find",
    "house", "tree", "school", "boy", "girl", "child", "friend",
    "father", "mother", "son", "daughter", "family",
    "yes", "no", "good", "bad", "big", "small", "new", "old",
    "day", "night", "morning", "evening", "year", "time",
    # ... production needs full GSL ~2000 words
}


@dataclass
class L2Finding:
    severity: str  # WARN | INFO
    code: str
    message: str
    sentence_index: int = -1


@dataclass
class L2CalibrationReport:
    grade_target: int
    sentence_count: int
    mean_sentence_length: float
    max_sentence_length: int
    long_sentence_count: int  # >25 words
    out_of_band_word_ratio: float  # words outside top-2000
    findings: list[L2Finding]

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False)


def calibrate(text: str, *, grade: int) -> L2CalibrationReport:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    sentence_lengths = [len(s.split()) for s in sentences]
    mean_len = sum(sentence_lengths) / max(len(sentence_lengths), 1)
    max_len = max(sentence_lengths) if sentence_lengths else 0
    long_count = sum(1 for ln in sentence_lengths if ln > 25)

    # Lexical band check
    all_words = re.findall(r"[a-zA-Z']+", text.lower())
    out_of_band = sum(1 for w in all_words if w not in TOP_2000_GSL_PARTIAL)
    out_of_band_ratio = out_of_band / max(len(all_words), 1)

    findings: list[L2Finding] = []

    # Sentence length thresholds per grade
    sentence_threshold = {5: 15, 6: 16, 7: 18, 8: 20, 9: 22, 10: 24}.get(grade, 20)
    if mean_len > sentence_threshold:
        findings.append(L2Finding(
            severity="WARN",
            code="L2_SENTENCE_TOO_LONG",
            message=f"Mean sentence length {mean_len:.1f} > {sentence_threshold} (Cl {grade} target)",
        ))

    # Long sentences
    for i, ln in enumerate(sentence_lengths):
        if ln > 30:
            findings.append(L2Finding(
                severity="WARN",
                code="L2_INDIVIDUAL_SENTENCE_LONG",
                message=f"Sentence {i + 1}: {ln} words. Long sentences degrade L2 comprehension.",
                sentence_index=i,
            ))

    # Lexical band
    if grade <= 6 and out_of_band_ratio > 0.10:  # Cl 5–6: max 10% out-of-band
        findings.append(L2Finding(
            severity="WARN",
            code="L2_LEXICAL_BAND_HIGH",
            message=f"Cl {grade}: {out_of_band_ratio*100:.1f}% words outside top-2000. Target ≤10%.",
        ))

    return L2CalibrationReport(
        grade_target=grade,
        sentence_count=len(sentences),
        mean_sentence_length=mean_len,
        max_sentence_length=max_len,
        long_sentence_count=long_count,
        out_of_band_word_ratio=out_of_band_ratio,
        findings=findings,
    )


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--input-file", required=True)
    p.add_argument("--grade", type=int, required=True)
    args = p.parse_args()
    text = Path(args.input_file).read_text(encoding="utf-8")
    report = calibrate(text, grade=args.grade)
    print(report.to_json())
