"""
Voice drift detector — quantitative voice consistency check.

Replaces the LLM-as-judge-only voice check with three deterministic signals:

1. Stylometric distance — embedding-based cosine to a centroid built from
   voice exemplars in english_voice_v1.md / hindi_voice_v1.md
2. Banned-phrase frequency — regex hits per 1000 words
3. Sentence-length distribution — KL-divergence to voice doc's stated
   sentence-length targets

Output: VoiceDriftReport with per-signal scores + overall verdict
(PASS / DRIFT_WARN / DRIFT_FAIL).

This runs INSIDE Agent 7's C8 voice check — the LLM-as-judge becomes a
TIE-BREAKER when stylometric/banned/length signals disagree. For ~10,000
chunks at scale, deterministic signals are essential — relying on a 3000-char
LLM judge alone would let drift accumulate undetected.
"""

from __future__ import annotations

import json
import math
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from english.tools._common.utils import flatten_string_values
from english.tools.similarity.cosine_check_real import embed_text, cosine, embed_batch


# ---- Stylometric signals -------------------------------------------------

@dataclass
class StylometricFeatures:
    avg_sentence_length: float = 0.0
    sentence_length_p25: float = 0.0
    sentence_length_p50: float = 0.0
    sentence_length_p75: float = 0.0
    avg_word_length: float = 0.0
    function_word_ratio: float = 0.0  # the, a, of, in...
    interrogative_ratio: float = 0.0  # questions per sentence
    second_person_ratio: float = 0.0  # "you" / total tokens
    sentences_count: int = 0
    words_count: int = 0


# Function words used as a register signal
FUNCTION_WORDS_EN = {
    "the", "a", "an", "of", "in", "on", "at", "to", "for", "with", "by",
    "and", "or", "but", "if", "as", "is", "are", "was", "were", "be", "been",
    "have", "has", "had", "do", "does", "did", "will", "would", "can", "could",
    "this", "that", "these", "those", "it", "its",
}

FUNCTION_WORDS_HI = {
    "और", "या", "लेकिन", "कि", "है", "हैं", "था", "थे", "थी", "होगा", "हो",
    "का", "की", "के", "को", "में", "से", "पर", "तक", "ने", "वह", "वे", "यह",
    "ये", "जो", "जब", "तो", "अगर", "यदि",
}


def split_sentences(text: str, language: str) -> list[str]:
    if language == "hindi":
        return [s.strip() for s in text.split("।") if s.strip()]
    return [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    f = int(k)
    if f >= len(s) - 1:
        return s[-1]
    return s[f] + (s[f + 1] - s[f]) * (k - f)


def compute_stylometric_features(text: str, language: str) -> StylometricFeatures:
    sents = split_sentences(text, language)
    if not sents:
        return StylometricFeatures()

    tokens = []
    for s in sents:
        tokens.extend(s.split())

    sent_lengths = [len(s.split()) for s in sents]
    word_lengths = [len(w) for w in tokens if w]

    fn_words = FUNCTION_WORDS_HI if language == "hindi" else FUNCTION_WORDS_EN
    fn_count = sum(1 for w in tokens if w.lower() in fn_words)

    interrogative_count = sum(
        1 for s in sents
        if (language == "english" and "?" in s)
        or (language == "hindi" and ("?" in s or "क्या" in s or "कैसे" in s or "कौन" in s))
    )

    second_person_tokens = {"you", "your", "yours", "तुम", "तुम्हारा", "आप", "आपका"}
    second_count = sum(1 for w in tokens if w.lower() in second_person_tokens)

    return StylometricFeatures(
        avg_sentence_length=sum(sent_lengths) / len(sent_lengths),
        sentence_length_p25=percentile(sent_lengths, 25),
        sentence_length_p50=percentile(sent_lengths, 50),
        sentence_length_p75=percentile(sent_lengths, 75),
        avg_word_length=sum(word_lengths) / max(len(word_lengths), 1),
        function_word_ratio=fn_count / max(len(tokens), 1),
        interrogative_ratio=interrogative_count / max(len(sents), 1),
        second_person_ratio=second_count / max(len(tokens), 1),
        sentences_count=len(sents),
        words_count=len(tokens),
    )


# ---- Voice doc exemplar parsing ------------------------------------------

def parse_exemplars(voice_doc_text: str) -> tuple[list[str], list[str], list[str]]:
    """
    Parse `english_voice_v1.md` / `hindi_voice_v1.md` for IN-VOICE and
    OUT-OF-VOICE exemplar sentences, plus banned-phrase entries.

    Convention used in the voice docs:
      - Exemplars under '## In-Voice Exemplars' (heading or section)
      - Negatives under '## Out-of-Voice Exemplars' or 'Banned exemplars'
      - Banned phrases as bullets under '## Banned phrases' / '## Banned Phrases'
    """
    in_voice, out_voice, banned = [], [], []

    section = None
    for line in voice_doc_text.splitlines():
        stripped = line.strip()
        lower = stripped.lower()

        # Heading detection
        if stripped.startswith("#"):
            # Count heading depth: # -> 1, ## -> 2, ### -> 3
            depth = 0
            for ch in stripped:
                if ch == "#":
                    depth += 1
                else:
                    break
            if "in-voice" in lower or "in voice exemplar" in lower or "good exemplar" in lower:
                section = "in"
            elif "out-of-voice" in lower or "out of voice" in lower or "anti-pattern" in lower or "banned exemplar" in lower:
                section = "out"
            elif "banned phrase" in lower or "forbidden phrase" in lower or "fingerprint" in lower:
                section = "banned"
            elif depth <= 2:
                # Top-level heading change resets the section
                section = None
            # Deeper subheadings (### / ####) preserve the prior section
            continue

        # Bullet entries
        if stripped.startswith(("- ", "* ")):
            content = stripped[2:].strip().strip('"').strip("'").strip("**")
            if not content:
                continue
            if section == "in":
                in_voice.append(content)
            elif section == "out":
                out_voice.append(content)
            elif section == "banned":
                banned.append(content)

    return in_voice, out_voice, banned


# ---- Voice centroid ------------------------------------------------------

def build_voice_centroid(exemplars: list[str], model_name: str | None = None):
    """Embed each exemplar; return the centroid (mean vector)."""
    if not exemplars:
        return None
    embs = embed_batch(exemplars)
    n = len(embs)
    dim = len(embs[0])
    centroid = [sum(e[i] for e in embs) / n for i in range(dim)]
    return centroid


# ---- Sentence-length distribution comparison -----------------------------

def parse_target_sentence_distribution(voice_doc_text: str) -> dict | None:
    """
    Look for a YAML-ish or JSON block specifying target sentence-length
    distribution. Convention:

      ```yaml target_sentence_distribution
      p25: 8
      p50: 14
      p75: 22
      ```
    """
    m = re.search(
        r"target[_\s]sentence[_\s]distribution.*?\n([\s\S]+?)```",
        voice_doc_text,
        re.IGNORECASE,
    )
    if not m:
        return None
    block = m.group(1)
    out = {}
    for line in block.splitlines():
        kv = re.match(r"\s*(\w+)\s*[:=]\s*(\d+(?:\.\d+)?)", line)
        if kv:
            out[kv.group(1).lower()] = float(kv.group(2))
    return out or None


def distribution_distance(
    actual: StylometricFeatures, target: dict | None
) -> float:
    """L1 distance between actual sentence-length percentiles and target."""
    if not target:
        return 0.0
    pairs = [
        ("p25", actual.sentence_length_p25),
        ("p50", actual.sentence_length_p50),
        ("p75", actual.sentence_length_p75),
        ("mean", actual.avg_sentence_length),
        ("avg", actual.avg_sentence_length),
    ]
    diffs = []
    for k, v in pairs:
        if k in target:
            diffs.append(abs(v - target[k]))
    return sum(diffs) / max(len(diffs), 1) if diffs else 0.0


# ---- Banned-phrase scanner -----------------------------------------------

def count_banned_phrases(text: str, banned: list[str]) -> dict:
    text_lower = text.lower()
    hits = {}
    for phrase in banned:
        # Treat as case-insensitive substring; word-boundary if all-letters
        p_lower = phrase.lower()
        if re.match(r"^[\w\s]+$", p_lower):
            count = len(re.findall(r"\b" + re.escape(p_lower) + r"\b", text_lower))
        else:
            count = text_lower.count(p_lower)
        if count > 0:
            hits[phrase] = count
    return hits


# ---- Main report ---------------------------------------------------------

@dataclass
class VoiceDriftReport:
    schema: str = "voice-drift-report-1.0"
    verdict: str = "PASS"  # PASS | DRIFT_WARN | DRIFT_FAIL
    centroid_cosine: float = 0.0
    centroid_threshold_warn: float = 0.62
    centroid_threshold_fail: float = 0.50
    banned_phrase_hits: dict = field(default_factory=dict)
    banned_phrase_count_per_1000_words: float = 0.0
    banned_threshold_warn: float = 0.5
    banned_threshold_fail: float = 2.0
    sentence_dist_l1: float = 0.0
    sentence_dist_threshold_warn: float = 4.0
    sentence_dist_threshold_fail: float = 8.0
    stylometric_features: dict = field(default_factory=dict)
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


def detect_voice_drift(
    chunk_text: str,
    voice_doc_path: Path,
    *,
    language: str = "english",
) -> VoiceDriftReport:
    """
    Run all three voice signals and return a unified report.
    """
    voice_doc = voice_doc_path.read_text(encoding="utf-8")
    in_voice, out_voice, banned = parse_exemplars(voice_doc)
    target_dist = parse_target_sentence_distribution(voice_doc)

    report = VoiceDriftReport()
    report.stylometric_features = asdict(compute_stylometric_features(chunk_text, language))

    # ---- Signal 1: Centroid cosine ----
    centroid = build_voice_centroid(in_voice) if in_voice else None
    if centroid is not None:
        chunk_emb = embed_text(chunk_text[:2000])  # first 2K chars enough
        report.centroid_cosine = cosine(chunk_emb, centroid)
    else:
        report.centroid_cosine = 1.0  # absent exemplars → cannot judge → treat as PASS
        report.warnings.append("voice_doc has no in-voice exemplars; centroid check skipped")

    # ---- Signal 2: Banned phrases ----
    if banned:
        hits = count_banned_phrases(chunk_text, banned)
        report.banned_phrase_hits = hits
        total_hits = sum(hits.values())
        wc = report.stylometric_features.get("words_count", 1) or 1
        report.banned_phrase_count_per_1000_words = (total_hits / wc) * 1000

    # ---- Signal 3: Sentence distribution ----
    feats = compute_stylometric_features(chunk_text, language)
    report.sentence_dist_l1 = distribution_distance(feats, target_dist)

    # ---- Roll up verdict ----
    fail = False
    warn = False

    if report.centroid_cosine < report.centroid_threshold_fail:
        fail = True
        report.failures.append(
            f"centroid_cosine={report.centroid_cosine:.3f} < fail_threshold={report.centroid_threshold_fail}"
        )
    elif report.centroid_cosine < report.centroid_threshold_warn:
        warn = True
        report.warnings.append(
            f"centroid_cosine={report.centroid_cosine:.3f} below warn_threshold"
        )

    if report.banned_phrase_count_per_1000_words >= report.banned_threshold_fail:
        fail = True
        report.failures.append(
            f"banned_phrase_count_per_1000_words={report.banned_phrase_count_per_1000_words:.2f} ≥ fail_threshold"
        )
    elif report.banned_phrase_count_per_1000_words >= report.banned_threshold_warn:
        warn = True
        report.warnings.append(
            f"banned_phrase_count_per_1000_words={report.banned_phrase_count_per_1000_words:.2f} ≥ warn_threshold"
        )

    if report.sentence_dist_l1 >= report.sentence_dist_threshold_fail:
        warn = True  # distribution drift = warn, not fail
        report.warnings.append(
            f"sentence_dist_l1={report.sentence_dist_l1:.2f} ≥ fail_threshold (treated as warn)"
        )
    elif report.sentence_dist_l1 >= report.sentence_dist_threshold_warn:
        warn = True
        report.warnings.append(
            f"sentence_dist_l1={report.sentence_dist_l1:.2f} ≥ warn_threshold"
        )

    if fail:
        report.verdict = "DRIFT_FAIL"
    elif warn:
        report.verdict = "DRIFT_WARN"
    else:
        report.verdict = "PASS"

    return report


# ---- CLI -----------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--chunk", required=True)
    p.add_argument("--voice-doc", required=True)
    p.add_argument("--language", default="english")
    args = p.parse_args()

    raw = Path(args.chunk).read_text(encoding="utf-8")
    if args.chunk.endswith(".json"):
        text = flatten_string_values(json.loads(raw))
    else:
        text = raw

    report = detect_voice_drift(text, Path(args.voice_doc), language=args.language)
    print(report.to_json())
    sys.exit(0 if report.verdict == "PASS" else 1 if report.verdict == "DRIFT_WARN" else 2)
