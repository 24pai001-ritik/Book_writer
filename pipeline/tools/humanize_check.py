"""Detect AI-style prose and voice violations.

Returns a list of issues, each with a kind, location, and the offending span.
Used by the compliance auditor at stage 7 and available to authors as a
self-check via the /humanize-writing skill.
"""
from __future__ import annotations
import re
from dataclasses import dataclass

AI_TELLS = [
    "it is important to note that", "it is worth noting", "in essence",
    "let us delve", "let's delve", "let us explore", "let's explore",
    "in this chapter you will learn", "in this chapter we will",
    "as we can see", "as you can see, the",
    "furthermore", "moreover", "in conclusion", "to summarise", "to summarize",
    "one can see", "one can observe", "when one considers",
    "a plethora of", "a myriad of", "myriad", "navigating the",
    "tapestry", "rich tapestry", "delve into", "delving into",
    "leveraging", "leverage the", "utilise", "utilize",
    "great job", "well done", "you've got this", "you're amazing",
    "in today's world", "in the modern era",
]

CONNECTORS = ("and", "but", "so", "because", "when", "if", "while", "although", "since", "though", "yet")

_SENT = re.compile(r"[^.!?]+[.!?]")
_TOK = re.compile(r"\w+")


@dataclass
class Issue:
    kind: str
    where: str
    detail: str


def scan_text(text: str, where: str = "?", *,
              short_threshold: int = 8, max_short_ratio: float = 0.40) -> list[Issue]:
    issues: list[Issue] = []
    low = text.lower()
    for tell in AI_TELLS:
        idx = 0
        while True:
            idx = low.find(tell, idx)
            if idx < 0:
                break
            issues.append(Issue("ai_tell", where, f"{tell!r} at offset {idx}"))
            idx += len(tell)

    sentences = [s.strip() for s in _SENT.findall(text) if s.strip()]
    if sentences:
        short = sum(1 for s in sentences if len(_TOK.findall(s)) <= short_threshold)
        ratio = short / len(sentences)
        if ratio > max_short_ratio:
            issues.append(Issue("staccato", where,
                                f"{ratio:.0%} short sentences (cap {max_short_ratio:.0%})"))

    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    for i, p in enumerate(paras):
        ss = [s.strip() for s in _SENT.findall(p) if s.strip()]
        if len(ss) >= 3:
            joined = " " + p.lower() + " "
            if not any(f" {c} " in joined for c in CONNECTORS):
                issues.append(Issue("missing_connector", f"{where} para {i + 1}",
                                    "no connector in 3+ sentence paragraph"))
    return issues


def scan_chapter_json(draft: dict) -> list[Issue]:
    out: list[Issue] = []
    for blk in draft.get("blocks", []):
        for ph in blk.get("phases", []):
            for j, para in enumerate(ph.get("paragraphs", [])):
                out.extend(scan_text(para.get("text", ""),
                                     where=f"{blk.get('id', '?')}/{ph.get('phase', '?')}/p{j}"))
    for j, para in enumerate(draft.get("hook", {}).get("paragraphs", [])):
        out.extend(scan_text(para.get("text", ""), where=f"hook/p{j}"))
    return out
