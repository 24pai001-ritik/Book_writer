"""
Devanagari typography validator (Hindi only).

Run on every Hindi chunk before publication. Implements Agent 9.

Checks:
  V1. NFC normalization
  V2. No legacy ASCII glyph encoding (Mangal/Kruti Dev/Chanakya/Devlys)
  V3. Conjunct well-formedness
  V4. Mātrā ordering
  V5. Punctuation discipline (। not . for sentence end)
  V6. Anusvara canonicalization
  V7. Banned-character codepoint range
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, asdict, field
from pathlib import Path

# ---- Unicode ranges --------------------------------------------------------

DEVANAGARI_BLOCK = (0x0900, 0x097F)         # main Devanagari
DEVANAGARI_EXTENDED = (0xA8E0, 0xA8FF)       # extended (Vedic)
DEVANAGARI_EXTENDED_A = (0x11B00, 0x11B5F)   # 2025 additions

VOWELS = set(range(0x0904, 0x0915))
CONSONANTS = set(range(0x0915, 0x0939 + 1)) | set(range(0x0958, 0x0961 + 1))
VOWEL_SIGNS = set(range(0x093E, 0x094D))     # mātrās
VIRAMA = 0x094D
NUKTA = 0x093C
ZWJ = 0x200D
ZWNJ = 0x200C
ANUSVARA = 0x0902
CANDRABINDU = 0x0901
DANDA = 0x0964
DOUBLE_DANDA = 0x0965

# Devanagari digits
DEV_DIGITS = set(range(0x0966, 0x096F + 1))

# ---- Detection patterns ----------------------------------------------------

# Kruti Dev / Devlys / Chanakya legacy fonts hijack ASCII codepoints in
# specific ranges. Detection signal: predominant-ASCII text labeled as Hindi.
LEGACY_ASCII_GLYPH_THRESHOLD = 0.5  # if >50% chars in 0x20-0x7E AND some Devanagari, suspect legacy

# Common Kruti Dev codepoint patterns (hijacked ASCII)
KRUTI_DEV_SIGNATURE_BYTES = {
    # These ASCII codepoints are unusual in normal English/Roman text but common
    # when Kruti Dev hijacks them as Devanagari glyphs.
    0x7E,  # ~ — common KD virama
    0x60,  # ` — common KD halant
    # Presence of these in high frequency alongside Devanagari → suspect
}


# ---- Validation result types ------------------------------------------------

@dataclass
class ValidationFinding:
    code: str
    severity: str  # FAIL | WARN
    message: str
    sample: str = ""
    char_offset: int = -1


@dataclass
class ValidationResult:
    passed: bool
    findings: list[ValidationFinding] = field(default_factory=list)
    char_count: int = 0
    devanagari_char_count: int = 0
    nfc_normalized: bool = False

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


# ---- Individual validators -------------------------------------------------

def check_nfc(text: str) -> ValidationFinding | None:
    if unicodedata.normalize("NFC", text) != text:
        return ValidationFinding(
            code="V1_NOT_NFC",
            severity="FAIL",
            message="Text is not NFC-normalised. Run unicodedata.normalize('NFC', text) before output.",
        )
    return None


def check_legacy_encoding(text: str) -> ValidationFinding | None:
    if not text:
        return None
    devanagari_chars = sum(1 for ch in text if 0x0900 <= ord(ch) <= 0x097F)
    ascii_chars = sum(1 for ch in text if 0x20 <= ord(ch) <= 0x7E)
    total = len(text)
    if devanagari_chars > 5 and ascii_chars / total > LEGACY_ASCII_GLYPH_THRESHOLD:
        kruti_dev_signal = sum(1 for ch in text if ord(ch) in KRUTI_DEV_SIGNATURE_BYTES)
        if kruti_dev_signal > 3:
            return ValidationFinding(
                code="V2_LEGACY_ENCODING_SUSPECTED",
                severity="FAIL",
                message=f"Text contains {ascii_chars} ASCII chars alongside Devanagari (ratio {ascii_chars/total:.2f}); legacy Kruti Dev/Chanakya encoding suspected. Run through Aksharamukha or indic-trans converter.",
            )
    return None


def check_conjunct_validity(text: str) -> list[ValidationFinding]:
    """Detect malformed conjuncts: virama not followed by consonant."""
    findings: list[ValidationFinding] = []
    chars = list(text)
    for i, ch in enumerate(chars):
        if ord(ch) == VIRAMA:
            # Next character should be consonant, ZWJ, or ZWNJ
            if i + 1 >= len(chars):
                findings.append(ValidationFinding(
                    code="V3_TRAILING_VIRAMA",
                    severity="FAIL",
                    message=f"Virama at end of text — should be followed by consonant",
                    char_offset=i,
                ))
                continue
            nxt = chars[i + 1]
            nxt_cp = ord(nxt)
            if nxt_cp not in CONSONANTS and nxt_cp not in {ZWJ, ZWNJ}:
                # Could be intentional explicit-virama at word end — common in Sanskrit
                if i + 1 < len(chars) and chars[i + 1] in (" ", "\n", "\t", DANDA, "।"):
                    continue
                findings.append(ValidationFinding(
                    code="V3_VIRAMA_FOLLOWED_BY_NON_CONSONANT",
                    severity="WARN",
                    message=f"Virama at offset {i} not followed by consonant/ZWJ/ZWNJ; followed by U+{nxt_cp:04X}",
                    sample=text[max(0, i-3):i+3],
                    char_offset=i,
                ))
    return findings


def check_matra_ordering(text: str) -> list[ValidationFinding]:
    """Detect mātrā at start of word (storage error)."""
    findings: list[ValidationFinding] = []
    # Pattern: word boundary followed immediately by vowel-sign (mātrā)
    pattern = re.compile(r"(?:^|\s)([\u093E-\u094C\u094E\u094F])")
    for m in pattern.finditer(text):
        findings.append(ValidationFinding(
            code="V4_MATRA_AT_WORD_START",
            severity="FAIL",
            message=f"Mātrā U+{ord(m.group(1)):04X} at word start. Mātrās attach to consonants; storage order is consonant + mātrā.",
            sample=text[max(0, m.start()-3):m.start()+3],
            char_offset=m.start(),
        ))
    return findings


def check_punctuation(text: str) -> list[ValidationFinding]:
    findings: list[ValidationFinding] = []

    # 1. ASCII period as sentence end inside Devanagari prose
    devanagari_count = sum(1 for ch in text if 0x0900 <= ord(ch) <= 0x097F)
    period_count = text.count(".")
    danda_count = text.count("।")
    if devanagari_count > 100:  # Substantial Hindi prose
        if period_count > 5 and danda_count < period_count / 4:
            findings.append(ValidationFinding(
                code="V5_ASCII_PERIOD_NOT_DANDA",
                severity="WARN",
                message=f"{period_count} ASCII periods found, only {danda_count} dandas (।). For Hindi sentence end, use ।",
            ))

    # 2. Double-hyphen instead of em-dash
    if "--" in text:
        findings.append(ValidationFinding(
            code="V5_DOUBLE_HYPHEN",
            severity="WARN",
            message="Double hyphen (--) found. Use em-dash (—, U+2014).",
        ))

    # 3. Straight quotes when Hindi prose context
    if devanagari_count > 100:
        straight_quotes = text.count('"')
        curly_quotes = text.count("\u201c") + text.count("\u201d")
        if straight_quotes > 4 and curly_quotes < straight_quotes / 2:
            findings.append(ValidationFinding(
                code="V5_STRAIGHT_QUOTES",
                severity="WARN",
                message='Use curly quotes "..." (U+201C, U+201D), not straight quotes "..."',
            ))

    return findings


def check_anusvara(text: str) -> list[ValidationFinding]:
    """Flag explicit nasal-conjuncts that should use anusvara form."""
    findings: list[ValidationFinding] = []
    # Reasonify convention: use anusvara form for non-Sanskrit-tatsama prose
    explicit_nasal_patterns = [
        ("न्द", "ंद"), ("न्त", "ंत"), ("म्ब", "ंब"), ("म्प", "ंप"),
    ]
    for explicit, anusvara in explicit_nasal_patterns:
        if explicit in text:
            count = text.count(explicit)
            if count > 3:
                findings.append(ValidationFinding(
                    code="V6_EXPLICIT_NASAL_CONJUNCT",
                    severity="WARN",
                    message=f"{count} occurrences of '{explicit}'. For modern Hindi prose, prefer anusvara form '{anusvara}'. (Sanskrit-tatsama exception applies.)",
                ))
    return findings


def check_banned_codepoints(text: str) -> list[ValidationFinding]:
    """Detect codepoints from banned encoding ranges."""
    findings: list[ValidationFinding] = []
    # Check for Chanakya / Devlys / Aakar private-use-area markers
    for i, ch in enumerate(text):
        cp = ord(ch)
        # Private Use Area in some legacy Hindi fonts
        if 0xE000 <= cp <= 0xF8FF:
            findings.append(ValidationFinding(
                code="V7_PUA_CODEPOINT",
                severity="FAIL",
                message=f"Private Use Area codepoint U+{cp:04X} at offset {i}. Likely legacy Hindi font residue.",
                char_offset=i,
            ))
            break  # one example is enough
    return findings


# ---- Top-level validate ----------------------------------------------------

def validate_devanagari(text: str) -> ValidationResult:
    findings: list[ValidationFinding] = []

    # V1
    f = check_nfc(text)
    if f: findings.append(f)
    nfc_normalized = f is None

    # V2
    f = check_legacy_encoding(text)
    if f: findings.append(f)

    # V3
    findings.extend(check_conjunct_validity(text))

    # V4
    findings.extend(check_matra_ordering(text))

    # V5
    findings.extend(check_punctuation(text))

    # V6
    findings.extend(check_anusvara(text))

    # V7
    findings.extend(check_banned_codepoints(text))

    devanagari_count = sum(1 for ch in text if 0x0900 <= ord(ch) <= 0x097F)
    has_fail = any(f.severity == "FAIL" for f in findings)

    return ValidationResult(
        passed=not has_fail,
        findings=findings,
        char_count=len(text),
        devanagari_char_count=devanagari_count,
        nfc_normalized=nfc_normalized,
    )


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    import argparse, sys
    p = argparse.ArgumentParser(description="Validate Devanagari typography of a chunk.")
    p.add_argument("--input-file", required=True, help="Chunk JSON or text file")
    args = p.parse_args()

    text = Path(args.input_file).read_text(encoding="utf-8")
    if args.input_file.endswith(".json"):
        # Flatten JSON to all string values
        data = json.loads(text)
        def flat(o):
            if isinstance(o, str): return o
            if isinstance(o, dict): return "\n".join(flat(v) for v in o.values())
            if isinstance(o, list): return "\n".join(flat(x) for x in o)
            return ""
        text = flat(data)

    result = validate_devanagari(text)
    print(result.to_json())
    sys.exit(0 if result.passed else 1)
