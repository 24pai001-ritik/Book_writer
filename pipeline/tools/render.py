"""Stage 8 — Renderer (pure paint function).

Reads:
  05_clean_room_author.json   chapter draft
  06_example_generator.json   practice + worked examples
  09_design_plan.json         Stage 7.5 Designer's painting instructions
  04_asset_concept_mapper.json (optional, for figure fallback if plan missing)
  02_concept_extractor.json   (fallback for block titles)

Writes:
  preview/index.html          self-contained HTML
  preview/chapter.pdf         via Playwright if available
  09_render_manifest.json     audit manifest

The Renderer makes no design decisions. Every (role, subrole, placement,
image_pattern, image_size) value comes from the design plan. The Renderer's
only judgment is fallback when the plan is silent: defaults marked "fallback"
in this file are flagged in the manifest under `fallback_decisions`.
"""
from __future__ import annotations
import html as html_mod
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


# ─────────────────────────────────────────────────────────────────────────────
# Encoding repair (R3 of 08_designer.md)
# ─────────────────────────────────────────────────────────────────────────────
ENCODING_REPAIRS = [
    ("â€”", "—"), ("â€“", "–"),
    ("â€˜", "'"), ("â€™", "'"),
    ("â€œ", '"'), ("â€\x9d", '"'), ("â€", '"'),
    ("âˆ’", "−"), ("âˆ", "−"),
    ("Ã—", "×"), ("Ã·", "÷"),
    ("â€¦", "…"),
]


def _repair(text: str, counter: list[int]) -> str:
    for bad, good in ENCODING_REPAIRS:
        n = text.count(bad)
        if n:
            text = text.replace(bad, good)
            counter[0] += n
    return text


# ─────────────────────────────────────────────────────────────────────────────
# Callout labels (R6 of 08_designer.md)
# ─────────────────────────────────────────────────────────────────────────────
CALLOUT_LABELS = {
    "watch-out": "Watch out.", "find-the-error": "Find the error.",
    "try-to-figure-it-out": "Try to figure it out.", "notice-this": "Notice this.",
    "try-it-out": "Try it out.", "whats-going-on": "What's going on.",
    "predict": "Before you read, predict.", "try": "Now try.",
    "discrepant-spark": "The puzzle.",
    "you-already-know-this": "You already know this.",
    "block-challenge": "Block challenge.", "quick-retrieval": "Recall.",
    "big-idea": "Big idea.", "before-you-start": "Before you start.",
    "your-turn": "Your turn.", "what-to-notice": "What to notice.",
}


# ─────────────────────────────────────────────────────────────────────────────
# Tiny markdown (R8)
# ─────────────────────────────────────────────────────────────────────────────
def md_inline(text: str) -> str:
    placeholders: list[str] = []

    def stash(m):
        placeholders.append(m.group(0))
        return f"\x00MJX{len(placeholders) - 1}\x00"

    text = re.sub(r"\$\$.+?\$\$", stash, text, flags=re.DOTALL)
    text = re.sub(r"(?<!\$)\$[^$]+?\$(?!\$)", stash, text)
    text = html_mod.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"_([^_]+?)_", r"<em>\1</em>", text)
    text = re.sub(r"`([^`]+?)`", r"<code>\1</code>", text)
    for i, ph in enumerate(placeholders):
        text = text.replace(f"\x00MJX{i}\x00", ph)
    return text


def md_block(text: str) -> str:
    text = (text or "").replace("\r\n", "\n").strip()
    if not text:
        return ""
    blocks = re.split(r"\n\s*\n", text)
    out: list[str] = []
    for blk in blocks:
        blk = blk.strip()
        if not blk:
            continue
        lines = blk.split("\n")
        if all(l.lstrip().startswith(("- ", "* ")) for l in lines if l.strip()):
            items = [md_inline(l.lstrip()[2:].strip()) for l in lines if l.strip()]
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            continue
        if all(re.match(r"^\d+\.\s", l.lstrip()) for l in lines if l.strip()):
            items = [md_inline(re.sub(r"^\d+\.\s", "", l.lstrip()).strip())
                     for l in lines if l.strip()]
            out.append("<ol>" + "".join(f"<li>{i}</li>" for i in items) + "</ol>")
            continue
        if blk.startswith("#"):
            blk = re.sub(r"^#+\s*", "", blk)
            out.append(f"<p><strong>{md_inline(blk)}</strong></p>")
            continue
        out.append(f"<p>{md_inline(blk)}</p>")
    return "\n".join(out)


# ─────────────────────────────────────────────────────────────────────────────
# Full CSS — same as before (R4.1)
# ─────────────────────────────────────────────────────────────────────────────
FULL_CSS = (ROOT / "pipeline" / "tools" / "_styles.css")  # placeholder; loaded inline below


_CSS_TEXT = r"""
:root {
  /* Ink tokens */
  --ink-primary:#1a1a1a;--ink-secondary:#4a4a4a;--ink-muted:#888888;
  /* Paper - cream */
  --paper:#faf7f0;--rule:#e8e2d4;--neutral-100:#f3ede0;--neutral-200:#e6dcc7;
  /* Accent palette - pastel-leaning */
  --accent-blue:#6ba3c5;   /* sky blue */
  --accent-coral:#e8a984;  /* peach */
  --accent-gold:#e6c878;   /* butter yellow */
  --accent-green:#a8c89a;  /* sage */
  /* Saturated variants - reserved for big-idea, block-challenge, chapter openers */
  --accent-blue-deep:#3d6a8a;
  --accent-coral-deep:#c47956;
  --accent-gold-deep:#b89548;
  --accent-green-deep:#6b9258;
  /* Tint backgrounds for callouts - very soft */
  --blue-100:#ebf2f7;--coral-100:#fbf0e8;--gold-100:#fbf5e2;--green-100:#eff5ea;
  /* Typography stacks - semantic */
  --font-explain:'Source Serif 4',Georgia,serif;
  --font-active:'Inter',system-ui,sans-serif;
  --font-hindi:'Tiro Devanagari Hindi','Noto Serif Devanagari',serif;
  --font-hindi-active:'Mukta','Noto Sans Devanagari',sans-serif;
  /* Backwards compat aliases */
  --font-body:var(--font-explain);
  --font-ui:var(--font-active);
  --font-hindi-ui:var(--font-hindi-active);
  /* Layout */
  --col-body:640px;--col-margin:200px;--col-gap:28px;
  --chapter-accent:var(--accent-coral);
}
.subject-math{--chapter-accent:var(--accent-blue);}
.subject-science{--chapter-accent:var(--accent-green);}
.subject-sst{--chapter-accent:var(--accent-coral);}
.subject-english{--chapter-accent:#9b7fb8;}
.subject-hindi{--chapter-accent:var(--accent-gold);--font-body:var(--font-hindi);--font-ui:var(--font-hindi-active);}
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0;}
html{font-size:16px;}
body{background:var(--paper);color:var(--ink-primary);font-family:var(--font-body);line-height:1.65;padding:2rem 1rem;}
.chapter-body{max-width:calc(var(--col-body) + var(--col-gap) + var(--col-margin));margin:0 auto;}
/* Default part-row is block; book-page wrappers decide grid vs full-width. */
.part-row{display:block;}
.main-col{min-width:0;}
.margin-col{font-size:.78rem;color:var(--ink-secondary);line-height:1.5;}
/* Per-page layout classes are kept on the wrapper for backwards-compat with
   the v2.1 design plan, but the actual gutter decision is per-section now
   (see the float-based has-margin rule below). */
/* Page-break marker (visible on print only) */
.page-break{display:block;height:0;page-break-after:always;break-after:page;}
.spread-rule{display:none;}
@media print{
  .page-break{page-break-after:always;break-after:page;}
  .book-page{page-break-inside:avoid;}
}
.chapter-eyebrow{font-family:var(--font-ui);font-size:.7rem;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-muted);margin-bottom:.5em;}
.chapter-title{font-family:var(--font-ui);font-size:2.1rem;font-weight:700;letter-spacing:-.015em;line-height:1.18;color:var(--chapter-accent);margin-bottom:1.2em;}
.chapter-subtitle{font-family:var(--font-body);font-size:1.05rem;color:var(--ink-secondary);font-style:italic;margin-bottom:1.5em;line-height:1.5;}
.part-title{font-family:var(--font-ui);font-size:1.18rem;font-weight:600;color:var(--ink-primary);margin:2em 0 .6em;padding-top:.9em;border-top:1px solid var(--rule);page-break-after:avoid;}
.section-divider{border:none;border-top:1px solid var(--rule);margin:1.5em 0;}
.body-text{margin-bottom:.6em;}
.body-text p{margin-bottom:.7em;}
.body-text p+p{text-indent:1.1em;margin-top:0;}
.body-text.intuition p{font-style:italic;color:var(--ink-secondary);}
.body-text.formal{background:var(--neutral-100);padding:.5em .8em;border-radius:2px;font-size:.95rem;}
/* Introduction section — between the hook and B1. The "why" paragraph names
   the question this chapter answers. The "capabilities" paragraph names what
   the reader will be able to do once they have read it. Distinct sage-green
   register, separate from body prose so the section reads as a promise. */
.part-row.introduction{margin:1.2em 0 1.6em;}
.body-text.introduction-why,.body-text.introduction-capabilities{
  border-left:3px solid var(--accent-green);
  padding:.6em .9em .5em;
  background:rgba(168,200,154,.08);
  border-radius:0 2px 2px 0;
  margin:.4em 0;
}
.body-text.introduction-why::before{
  content:"Why this chapter.";
  display:block;
  font-family:var(--font-ui);font-size:.66rem;letter-spacing:.1em;
  text-transform:uppercase;font-weight:700;
  color:var(--accent-green-deep);margin-bottom:.35em;
}
.body-text.introduction-capabilities::before{
  content:"What you will be able to do.";
  display:block;
  font-family:var(--font-ui);font-size:.66rem;letter-spacing:.1em;
  text-transform:uppercase;font-weight:700;
  color:var(--accent-green-deep);margin-bottom:.35em;
}
.body-text.introduction-why p,.body-text.introduction-capabilities p{margin:0 0 .4em;}
.body-text.introduction-why p:last-child,.body-text.introduction-capabilities p:last-child{margin-bottom:0;}
.drop-cap::first-letter{float:left;font-size:3em;line-height:.85;margin:.04em .08em 0 0;font-weight:700;color:var(--chapter-accent);}
mjx-container[display="false"],mjx-container[display="false"] mjx-math,mjx-container[display="false"] svg{white-space:nowrap !important;}
mjx-container[display="true"]{display:block;margin:.85em 0 1em;text-align:center;overflow-x:auto;}
.callout{border-radius:2px;padding:.7em .9em;margin:1em 0;font-size:.92rem;line-height:1.55;}
.callout p{margin:0 0 .5em;}
.callout p:last-child{margin-bottom:0;}
.callout-label{font-family:var(--font-ui);font-size:.66rem;letter-spacing:.1em;text-transform:uppercase;font-weight:700;margin-bottom:.35em;display:block;}
.callout.notice-this,.callout.discrepant-spark,.callout.try-to-figure-it-out{background:var(--gold-100);border-left:3px solid var(--accent-gold);}
.callout.notice-this .callout-label,.callout.discrepant-spark .callout-label,.callout.try-to-figure-it-out .callout-label{color:var(--accent-gold);}
.callout.predict,.callout.try,.callout.try-it-out{background:var(--blue-100);border-left:3px solid var(--accent-blue);}
.callout.predict .callout-label,.callout.try .callout-label,.callout.try-it-out .callout-label{color:var(--accent-blue);}
.callout.watch-out{background:var(--coral-100);border-left:3px solid var(--accent-coral);}
.callout.watch-out .callout-label{color:var(--accent-coral);}
.callout.find-the-error{background:var(--coral-100);border:1.5px dashed var(--accent-coral);}
.callout.find-the-error .callout-label{color:var(--accent-coral);}
.callout.whats-going-on,.callout.you-already-know-this,.callout.before-you-start{background:transparent;border-left:2px solid var(--rule);padding-left:1em;}
.callout.whats-going-on .callout-label,.callout.you-already-know-this .callout-label,.callout.before-you-start .callout-label{color:var(--ink-muted);}
.callout.quick-retrieval{background:transparent;border-left:2px solid var(--rule);padding-left:1em;}
.callout.quick-retrieval .callout-label{color:var(--ink-muted);}
.callout.quick-retrieval ol{padding-left:1.2em;margin:.3em 0 0;}
.callout.your-turn{background:transparent;border:1px solid var(--accent-blue);}
.callout.your-turn .callout-label{color:var(--accent-blue);}
.callout.what-to-notice{background:var(--neutral-100);border-left:2px solid var(--rule);}
.callout.what-to-notice .callout-label{color:var(--ink-muted);}
.callout.big-idea{background:var(--accent-blue-deep);color:#fff;padding:1.3em 1.6em;border-left:none;border-radius:4px;}
.callout.big-idea .callout-label{color:rgba(255,255,255,.7);}
.callout.big-idea p{font-size:1.08rem;font-weight:500;line-height:1.55;color:#fff;margin:0;}
.callout.block-challenge{background:#2a3f5a;color:#fff;border-left:4px solid var(--accent-gold-deep);padding:1.3em 1.6em;}
.callout.block-challenge .callout-label{color:var(--accent-gold-deep);}
.callout.block-challenge p{color:#fff;}
.worked-example{background:#faf7f0;border-radius:3px;overflow:hidden;margin:1.1em 0;border:1px solid var(--neutral-200);font-size:.95rem;}
.we-header{background:var(--neutral-200);font-family:var(--font-ui);font-size:.68rem;letter-spacing:.1em;text-transform:uppercase;font-weight:700;padding:.4em .9em;color:var(--ink-secondary);}
.we-panel{padding:.7em .9em;border-bottom:1px solid var(--rule);}
.we-panel p{margin:0 0 .4em;}
.we-panel p:last-child{margin-bottom:0;}
.we-panel:last-child{border-bottom:none;}
.we-plan{background:var(--blue-100);}
.we-solve{background:var(--gold-100);}
.we-check{background:var(--green-100);}
.we-i-do{background:var(--blue-100);}
.we-we-do{background:var(--neutral-100);}
.we-you-do{background:var(--gold-100);}
.we-step-label{font-family:var(--font-ui);font-size:.68rem;text-transform:uppercase;letter-spacing:.09em;font-weight:700;display:block;margin-bottom:.3em;}
.we-plan .we-step-label,.we-i-do .we-step-label{color:var(--accent-blue);}
.we-solve .we-step-label,.we-you-do .we-step-label{color:var(--accent-gold);}
.we-check .we-step-label{color:var(--accent-green);}
.we-we-do .we-step-label{color:var(--ink-muted);}
.activity{border:1px solid var(--rule);border-radius:4px;margin:1.5em 0;overflow:hidden;}
.activity-header{background:var(--neutral-200);padding:.6em 1.2em;font-family:var(--font-ui);font-size:.8rem;font-weight:600;}
.activity-body{padding:1em 1.2em;}
.practice-block{margin:1.5em 0;}
.practice-header{font-family:var(--font-ui);font-size:.7rem;letter-spacing:.1em;text-transform:uppercase;font-weight:700;color:var(--ink-muted);margin-bottom:.6em;}
.practice-list{list-style:none;padding:0;}
.practice-item{display:flex;gap:.8em;padding:.6em 0;border-bottom:1px solid var(--rule);font-size:.94rem;line-height:1.6;}
.practice-item:last-child{border-bottom:none;}
.q-num{font-family:var(--font-ui);font-weight:700;color:var(--chapter-accent);min-width:1.6em;flex-shrink:0;}
.mcq-options{list-style:none;padding:.4em 0 0 1.8em;}
.mcq-options li{padding:.15em 0;font-size:.9rem;}
figure{margin:.6em 0;}
figure img{max-width:100%;height:auto;display:block;border-radius:2px;}
figcaption{font-family:var(--font-active);font-size:.78rem;color:var(--ink-secondary);font-style:italic;margin-top:.3em;line-height:1.4;padding:0;}
/* ── Figures: layout primitives (R7.5 of 07_5_designer.md) ──
   Track + width come from the design plan; renderer paints inline width.
   No size buckets, no per-pattern classes. */
.fig{margin:.6em 0;max-width:100%;}
.fig img{max-width:100%;height:auto;display:block;border-radius:2px;}
.fig.track-body{margin:.8em auto;max-width:60%;}
.fig.track-float-right{float:right;margin:.2em 0 .6em 1em;clear:right;}
.fig.track-float-left {float:left; margin:.2em 1em .6em 0;clear:left;}
.fig.track-breakout{clear:both;margin:.8em auto;}
/* track-full-bleed is mode-aware: print sheets out to the page edges via the
   viewport-margin trick (the page IS the viewport in print). On screen, where
   the .book-page is a centred card, that trick lands the image off the page —
   so on screen we keep the figure inside its container and let it span 100%. */
.fig.track-full-bleed{clear:both;max-height:95vh;object-fit:cover;width:100%;margin:0 auto;}
@media print{.fig.track-full-bleed{width:100vw;margin-left:calc(-50vw + 50%);margin-right:0;}}
/* Semantic figure placement classes (Designer v3.0 image patterns) */
.img-inline-flush-right{float:right;width:42%;margin:.2em 0 .6em 1em;clear:right;}
.img-inline-flush-left{float:left;width:42%;margin:.2em 1em .6em 0;clear:left;}
.img-margin-thumbnail img{width:100%;min-height:80px;object-fit:cover;border-radius:2px;}
.img-column-centered{width:100%;margin:.8em 0;}
.img-column-centered img{margin:0 auto;max-width:480px;}
.img-column-full{width:100%;margin:.8em 0;}
/* Collision rule: when a section reserves the right-side gutter for a margin
   gloss, push float-right figures left of it so they never overlap. */
.has-margin .fig.track-float-right{margin-right:calc(140px + 18px);}
/* Figure groups (small-multiples, sequence-filmstrip) — width comes from
   inline style on the wrapper; layout via grid/flex stays here. */
.img-small-multiples-grid{display:grid;gap:.5em;margin:.8em 0;}
.img-small-multiples-grid.grid-2x2{grid-template-columns:1fr 1fr;}
.img-small-multiples-grid.grid-3x1{grid-template-columns:1fr 1fr 1fr;}
.img-small-multiples-grid.grid-2x3{grid-template-columns:1fr 1fr 1fr;}
.grid-cell{display:flex;flex-direction:column;}
.grid-cell figcaption{font-size:.72rem;}
.master-caption{font-family:var(--font-body);font-size:.85rem;font-style:italic;color:var(--ink-secondary);margin-top:.6em;text-align:center;}
.img-sequence-filmstrip{display:flex;gap:.6em;overflow-x:auto;margin:.8em 0;}
.strip-cell{flex:1;min-width:100px;display:flex;flex-direction:column;align-items:center;}
.strip-step-label{font-family:var(--font-ui);font-size:.7rem;font-weight:600;color:var(--ink-muted);margin-bottom:.3em;}
.clearfix::after{content:'';display:table;clear:both;}
/* Pull-quote in margin column: italic, gold left rule, compact. */
.pull-quote{border-left:2px solid var(--accent-gold);padding:.5em .7em;font-style:italic;
            color:var(--ink-secondary);font-size:.86rem;line-height:1.5;margin:0 0 1em 0;}
/* Margin marginalia: key-term gloss, cross-ref */
.key-term-gloss{margin:0 0 .9em 0;}
.key-term-gloss .kterm{font-family:var(--font-ui);font-size:.7rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--ink-primary);display:block;margin-bottom:.15em;}
.key-term-gloss .kdef{font-size:.76rem;color:var(--ink-secondary);line-height:1.5;}
.cross-ref{font-size:.74rem;color:var(--ink-muted);font-style:italic;
           border-top:1px solid var(--rule);padding-top:.4em;margin:.5em 0;}
.cross-ref::before{content:"→ ";font-style:normal;}
.bridge-cards{background:var(--neutral-100);border-radius:4px;padding:1.2em 1.4em;margin:1.5em 0;}
.glossary-block{margin:1.5em 0;}
.glossary-block-header{font-family:var(--font-ui);font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;font-weight:600;color:var(--ink-muted);margin-bottom:.6em;border-bottom:1px solid var(--rule);padding-bottom:.4em;}
.glossary-entry{display:grid;grid-template-columns:180px 1fr;gap:.8em;padding:.5em 0;border-bottom:1px solid var(--rule);align-items:baseline;}
.glossary-entry:last-child{border-bottom:none;}
.glossary-term-en{font-family:var(--font-ui);font-size:.83rem;font-weight:700;display:block;}
.glossary-term-hi{font-family:var(--font-hindi-ui);font-size:.78rem;color:var(--ink-secondary);display:block;margin-top:.1em;}
.glossary-entry dd{margin:0;font-size:.87rem;line-height:1.5;}
.capability-checklist{background:var(--neutral-100);border-radius:4px;padding:1.2em 1.5em;margin:1.5em 0;}
.checklist-title{font-family:var(--font-ui);font-size:.88rem;font-weight:700;margin-bottom:.8em;color:var(--ink-primary);}
.capability-list{list-style:none;padding:0;}
.capability-list li{padding:.35em 0 .35em 2em;position:relative;font-size:.9rem;line-height:1.5;border-bottom:1px solid var(--rule);}
.capability-list li:last-child{border-bottom:none;}
.capability-list .checkbox{position:absolute;left:0;color:var(--ink-muted);font-size:.95rem;}
.slip-up-block{margin:1.5em 0;}
.slip-up-header{font-family:var(--font-ui);font-size:.7rem;letter-spacing:.1em;text-transform:uppercase;font-weight:700;color:var(--accent-coral);padding-bottom:.4em;border-bottom:2px solid var(--accent-coral);margin-bottom:.6em;}
.slip-up-entry{display:flex;gap:.8em;padding:.6em 0;border-bottom:1px solid var(--rule);font-size:.91rem;line-height:1.55;}
.slip-up-entry:last-child{border-bottom:none;}
.slip-code{font-family:var(--font-ui);font-size:.68rem;font-weight:700;color:var(--accent-coral);background:var(--coral-100);border-radius:2px;padding:.15em .4em;white-space:nowrap;flex-shrink:0;align-self:flex-start;margin-top:.15em;}
/* NCERT crosswalk panel — back-of-chapter teacher reference */
.ncert-crosswalk{margin:1.5em 0;}
.ncert-crosswalk-header{font-family:var(--font-ui);font-size:.7rem;letter-spacing:.1em;text-transform:uppercase;font-weight:700;color:var(--chapter-accent);padding-bottom:.4em;border-bottom:2px solid var(--chapter-accent);margin-bottom:.6em;}
.ncert-crosswalk-meta{font-family:var(--font-ui);font-size:.74rem;color:var(--ink-muted);margin-bottom:.8em;}
.ncert-row{display:grid;grid-template-columns:1.2fr 1.2fr 5em;gap:.8em;padding:.7em 0;border-bottom:1px solid var(--rule);font-size:.88rem;line-height:1.5;align-items:start;}
.ncert-row:last-child{border-bottom:none;}
.ncert-side .label,.singularity-side .label{font-family:var(--font-ui);font-size:.62rem;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-muted);display:block;margin-bottom:.15em;}
.ncert-side .ref,.singularity-side .ref{font-weight:600;color:var(--ink-primary);display:block;}
.ncert-side .pages,.singularity-side .pages{font-family:var(--font-ui);font-size:.72rem;color:var(--ink-muted);}
.ncert-relation{font-family:var(--font-ui);font-size:.7rem;font-weight:700;text-align:center;align-self:center;padding:.18em .5em;border-radius:3px;background:var(--neutral-100);color:var(--ink-secondary);}
.ncert-relation.high{background:var(--green-100);color:var(--accent-green);}
.ncert-relation.moderate{background:var(--gold-100);color:var(--accent-gold);}
.ncert-relation.low,.ncert-relation.weak{background:var(--coral-100);color:var(--accent-coral);}
.ncert-teacher-note{grid-column:1 / -1;font-style:italic;color:var(--ink-secondary);font-size:.84rem;line-height:1.5;margin-top:.3em;}
.ncert-uncovered{font-family:var(--font-ui);font-size:.78rem;color:var(--ink-muted);margin-top:.8em;border-top:1px dashed var(--rule);padding-top:.6em;}
.ncert-uncovered .uncovered-title{font-weight:700;text-transform:uppercase;letter-spacing:.06em;font-size:.66rem;color:var(--ink-secondary);display:block;margin-bottom:.3em;}
.placement-inline{}
.placement-margin{}
.placement-breakout-half{max-width:62%;}
/* No glossary, no gutter: half-width breakouts expand to full width when the
   parent block has no margin column reserved. */
.part-row:not(.has-margin) .placement-breakout-half{max-width:100%;}
.placement-breakout-full{grid-column:1 / -1;clear:both;margin:1.2em 0;}
.placement-full-page{grid-column:1 / -1;display:flex;flex-direction:column;page-break-before:always;page-break-after:always;}
@media print{.placement-full-page{min-height:90vh;justify-content:center;}}
.placement-new-spread{grid-column:1 / -1;page-break-before:always;}
.content-missing{background:#fff3cd;color:#856404;padding:.3em .5em;border-radius:2px;font-family:var(--font-ui);font-size:.78rem;border:1px dashed #ffc107;}
.caption-missing{color:#dc3545;font-style:normal;font-family:var(--font-ui);font-size:.72rem;}
/* ── Semantic typography (Designer v3.0) ──
   Sans (Inter) for instructions, callout labels, worked-example step labels,
   captions, structural elements. Serif (Source Serif 4) for explanatory prose. */
.callout-label,.we-step-label,.we-header,.activity-header,.practice-header,
.bridge-header,.glossary-block-header,.checklist-title,.slip-up-header,
.reflection-label,.chapter-eyebrow{font-family:var(--font-active);}
/* Active callouts use sans (these are instructions, prompts, calls to act). */
.callout.try-it-out,.callout.predict,.callout.try,.callout.your-turn,
.callout.what-to-notice,.callout.notice-this{font-family:var(--font-active);}
/* Explanatory callouts use serif (they are prose explaining something). */
.callout.watch-out,.callout.find-the-error,.callout.discrepant-spark,
.callout.whats-going-on,.callout.you-already-know-this,.callout.before-you-start,
.callout.big-idea{font-family:var(--font-explain);}
/* Worked example panels carry step instructions: sans. */
.we-panel{font-family:var(--font-active);}
/* Practice stems explain a question: serif. Options are choices: sans. */
.practice-item{font-family:var(--font-explain);}
.mcq-options li{font-family:var(--font-active);}
.part-title{font-family:var(--font-active);}
.chapter-title{font-family:var(--font-active);}
/* ── Subject ornaments ── */
.chapter-end-ornament{display:block;text-align:center;font-size:1.4rem;color:var(--chapter-accent);margin:2em auto 0;letter-spacing:.4em;}
.subject-math .chapter-end-ornament::before{content:"\25B2";}
.subject-science .chapter-end-ornament::before{content:"\2766";}
.subject-sst .chapter-end-ornament::before{content:"\2726";}
.subject-english .chapter-end-ornament::before{content:"\2767";}
.subject-hindi .chapter-end-ornament::before{content:"\0950";}
.subject-math figcaption::after{content:" \25B2";opacity:.4;margin-left:.4em;}
.subject-science figcaption::after{content:" \2766";opacity:.4;margin-left:.4em;}
.subject-sst figcaption::after{content:" \2726";opacity:.4;margin-left:.4em;}
.subject-english figcaption::after{content:" \2767";opacity:.4;margin-left:.4em;}
.subject-hindi figcaption::after{content:" \0950";opacity:.4;margin-left:.4em;}
/* ── Unit-break markers (Designer v3.0 R20) ── */
.unit-break{display:block;margin:1.4em 0;text-align:center;}
.unit-break.thin-rule{border-top:1px solid var(--rule);width:30%;margin:1.4em auto;}
.unit-break.dot-cluster::before{content:"\B7  \B7  \B7";color:var(--ink-muted);letter-spacing:.4em;font-size:.8rem;}
.unit-break.blank-line{height:1.2em;}
@media print{
  body{background:#fff;font-size:11pt;padding:0;}
  @page{size:7.5in 9.75in;margin:18mm 28mm 22mm 22mm;}
  @page :left{margin:18mm 22mm 22mm 28mm;}
  .callout.big-idea,.callout.block-challenge,.callout.watch-out,.callout.notice-this,.callout.discrepant-spark,.callout.try-it-out,.callout.predict,.we-plan,.we-solve,.we-check,.we-i-do,.we-we-do,.we-you-do{-webkit-print-color-adjust:exact;print-color-adjust:exact;}
  .worked-example,.callout,.activity{page-break-inside:avoid;}
  .part-title{page-break-after:avoid;}
}
@media (max-width:720px){
  .part-row{display:block;}
  .margin-col{background:var(--neutral-100);border-radius:3px;padding:.7em;margin:.8em 0;font-size:.82rem;}
  .fig.track-float-right,.fig.track-float-left{float:none;width:100% !important;margin:.8em 0;}
}

/* ── Book preview frame (screen only) ── */
@media screen {
  body.chapter {
    background:
      radial-gradient(circle at 30% 20%, rgba(255,255,255,0.04) 0%, transparent 60%),
      linear-gradient(180deg, #2a2724 0%, #1d1b18 100%);
    min-height: 100vh;
    padding: 40px 0;
  }
  .book-page {
    width: 7.5in;
    /* On screen, pages shrink to their natural content height so sparsely
       packed pages don't show 6 inches of empty paper. Print uses
       @page { size: 7.5in 9.75in } so paper sheets are still correct. */
    min-height: 0;
    /* No fixed `height` and no `overflow: hidden` — pages grow vertically when
       content exceeds the design-plan estimate. An over-tall page is a visible
       signal that the Designer's fill_percent for that page was under-counted;
       fix it by re-packing, not by silently clipping the chapter. */
    background: var(--paper);
    margin: 0 auto 28px;
    padding: 18mm 22mm 22mm 28mm;
    box-shadow:
      0 1px 2px rgba(0,0,0,0.10),
      0 8px 24px rgba(0,0,0,0.25),
      0 16px 48px rgba(0,0,0,0.20);
    position: relative;
    page-break-after: always;
  }
  .book-page.side-verso { padding: 18mm 22mm 22mm 28mm; }
  .book-page.side-recto { padding: 18mm 28mm 22mm 22mm; }
  /* Per-section gutter, via float so the body flows under the gloss.
     When the gloss is short, the body wraps around it and then reclaims
     the full width below — no blank-gutter band lingering past the gloss. */
  .book-page .part-row {
    display: block;
    max-width: 100%;
  }
  /* clearfix so the part-row contains its float */
  .book-page .part-row::after {
    content: "";
    display: table;
    clear: both;
  }
  .book-page .part-row.has-margin .margin-col {
    float: right;
    width: 140px;
    margin: 0 0 1em 18px;
    clear: right;
  }
  .book-page .part-row:not(.has-margin) .margin-col { display: none; }
  .book-page .main-col,
  .book-page .margin-col { min-width: 0; max-width: 100%; }
  .book-page .main-col { width: auto; }
  .book-page img { max-width: 100%; height: auto; }
  .book-page::after {
    content: "page " attr(data-page);
    position: absolute;
    bottom: -22px;
    left: 50%;
    transform: translateX(-50%);
    font-family: var(--font-ui);
    font-size: 0.7rem;
    color: rgba(255,255,255,0.4);
    font-weight: 500;
    letter-spacing: 0.05em;
  }
}

/* ── Single-page mode: chapter-body is always centred, never scaled. ── */
@media screen {
  .chapter-body { max-width: none; }
  .book-page { display: block; }
}

/* ── Print: undo all screen framing ── */
@media print {
  body.chapter {
    background: white;
    padding: 0;
  }
  .book-page {
    width: auto;
    height: auto;
    min-height: auto;
    margin: 0;
    padding: 0;
    box-shadow: none;
    overflow: visible;
    page-break-after: always;
  }
  .book-page::after { display: none; }
}
"""


# ─────────────────────────────────────────────────────────────────────────────
# Plan lookups
# ─────────────────────────────────────────────────────────────────────────────
def _ref_key(block_id: str, phase: str, paragraph_index: int) -> str:
    return f"{block_id}|{phase}|{paragraph_index}"


def _build_plan_lookups(plan: dict) -> dict:
    """Index the design plan for O(1) lookup at paint time."""
    elements_by_ref: dict[str, dict] = {}
    for el in plan.get("elements", []):
        r = el.get("ref", {})
        if r:
            elements_by_ref[_ref_key(r.get("block_id", ""), r.get("phase", ""),
                                     r.get("paragraph_index", 0))] = el

    figures_by_asset: dict[str, dict] = {}
    figures_by_anchor: dict[str, list[dict]] = {}
    for fig in plan.get("figures", []):
        r = fig.get("ref", {})
        if r.get("asset_id"):
            figures_by_asset[r["asset_id"]] = fig
        a = fig.get("anchor_paragraph_ref", {})
        if a:
            key = _ref_key(a.get("block_id", ""), a.get("phase", ""), a.get("paragraph_index", 0))
            figures_by_anchor.setdefault(key, []).append(fig)

    groups_by_anchor: dict[str, list[dict]] = {}
    grouped_asset_ids: set[str] = set()
    for grp in plan.get("figure_groups", []):
        a = grp.get("anchor_paragraph_ref", {})
        key = _ref_key(a.get("block_id", ""), a.get("phase", ""), a.get("paragraph_index", 0))
        groups_by_anchor.setdefault(key, []).append(grp)
        for cid in grp.get("child_asset_ids", []):
            grouped_asset_ids.add(cid)

    # Per-block additions for the margin column (Designer v2.0: pages[] also carries
    # explicit margin-column assignments, but we still bucket additions by block as a
    # fallback when pages[] is absent or partial).
    additions_by_anchor_block: dict[str, list[dict]] = {}
    additions_by_id: dict[str, dict] = {}
    for add in plan.get("additions", []):
        if add.get("kind") == "part-nav":
            continue
        eid = add.get("element_id", "")
        if eid:
            additions_by_id[eid] = add
        a = add.get("anchor_paragraph_ref", {})
        block_id = a.get("block_id", "")
        additions_by_anchor_block.setdefault(block_id, []).append(add)

    # Page-aware lookups (v2.0 schema). element_id → page number.
    page_of_element: dict[str, int] = {}
    page_meta: dict[int, dict] = {}
    for page in plan.get("pages", []):
        pn = page.get("page_number")
        if pn is None:
            continue
        page_meta[pn] = page
        for slot in page.get("main_column_elements", []) + page.get("margin_column_elements", []):
            eid = slot.get("element_id")
            if eid:
                page_of_element[eid] = pn

    return {
        "elements_by_ref": elements_by_ref,
        "figures_by_asset": figures_by_asset,
        "figures_by_anchor": figures_by_anchor,
        "groups_by_anchor": groups_by_anchor,
        "grouped_asset_ids": grouped_asset_ids,
        "additions_by_anchor_block": additions_by_anchor_block,
        "additions_by_id": additions_by_id,
        "page_of_element": page_of_element,
        "page_meta": page_meta,
        "asset_notes_by_id": {},  # populated by render_chapter from 03_asset_cataloger.json
    }


# ─────────────────────────────────────────────────────────────────────────────
# Paint primitives — read role/subrole/placement, emit HTML
# ─────────────────────────────────────────────────────────────────────────────
def paint_paragraph(text: str, role: str, subrole: str, placement: str, eid: str = "") -> str:
    """Paint a single paragraph element according to its plan entry."""
    placement_cls = f"placement-{placement}"
    if role == "body":
        return f'<div class="body-text {subrole} {placement_cls}" data-id="{eid}">{md_block(text)}</div>'
    if role == "callout":
        label = CALLOUT_LABELS.get(subrole, subrole.replace("-", " ").title() + ".")
        body_html = md_block(text) if text.strip() else '<p class="content-missing">[content pending]</p>'
        return (
            f'<div class="callout {subrole} {placement_cls}" data-id="{eid}">'
            f'<span class="callout-label">{html_mod.escape(label)}</span>{body_html}</div>'
        )
    if role == "worked-example":
        return paint_worked_example_simple("Worked example.", text, placement, eid)
    # unknown role — render as body/core
    return f'<div class="body-text core {placement_cls}" data-id="{eid}"><!-- role-unknown:{role} -->{md_block(text)}</div>'


def paint_worked_example_simple(label: str, body_md: str, placement: str, eid: str) -> str:
    placement_cls = f"placement-{placement}"
    return (
        f'<div class="worked-example {placement_cls}" data-id="{eid}">'
        f'<div class="we-header">{html_mod.escape(label)}</div>'
        f'<div class="we-panel we-solve"><span class="we-step-label">Worked steps</span>{md_block(body_md)}</div>'
        f'</div>'
    )


def paint_worked_example_psc(plan_md: str, solve_md: str, check_md: str,
                              label: str, placement: str, eid: str) -> str:
    placement_cls = f"placement-{placement}"
    return (
        f'<div class="worked-example {placement_cls}" data-id="{eid}">'
        f'<div class="we-header">{html_mod.escape(label)}</div>'
        f'<div class="we-panel we-plan"><span class="we-step-label">Plan</span>{md_block(plan_md)}</div>'
        f'<div class="we-panel we-solve"><span class="we-step-label">Solve</span>{md_block(solve_md)}</div>'
        f'<div class="we-panel we-check"><span class="we-step-label">Check</span>{md_block(check_md)}</div>'
        f'</div>'
    )


_TRACK_VALUES = {"body", "float-left", "float-right", "breakout", "full-bleed"}


def _resolve_layout(fig_plan: dict | None) -> tuple[str, int, bool, str]:
    """Read R7.5 `layout` block from a figure entry. Falls back to legacy
    (image_pattern + image_size) only when `layout` is absent.

    Returns (track, width_pct_rounded, clear_before, caption_position).
    """
    if fig_plan and isinstance(fig_plan.get("layout"), dict):
        L = fig_plan["layout"]
        track = L.get("track", "body")
        if track not in _TRACK_VALUES:
            track = "body"
        width = int(L.get("width_pct", 100))
        width = max(8, min(100, width))
        width = round(width / 5) * 5  # round to nearest 5%
        clear_before = bool(L.get("clear_before", False))
        cap_pos = fig_plan.get("caption_position", "below")
        return track, width, clear_before, cap_pos

    # Legacy fallback: derive a sensible track + width from old enum fields.
    if fig_plan is None:
        return "body", 70, False, "below"
    legacy_track = {
        "column-centered":   ("body",        70),
        "column-full":       ("breakout",   100),
        "inline-flush-right":("float-right", 42),
        "inline-flush-left": ("float-left",  42),
        "margin-extension":  ("breakout",   100),
        "margin-thumbnail":  ("body",        25),
        "spread-bleed":      ("full-bleed", 100),
        "inline-icon":       ("body",         8),
        "small-multiples-grid": ("breakout", 100),
        "sequence-filmstrip":   ("breakout", 100),
    }
    pat = fig_plan.get("image_pattern", "column-centered")
    track, width = legacy_track.get(pat, ("body", 70))
    return track, width, False, fig_plan.get("caption_position", "below")


_RATIONALE_PREFIXES = (
    "demoted to", "required ", "carried by", "carries ", "supports ",
    "rationale:", "reason:", "anchor:", "fallback ",
)


# Tags that render as a breakout-full block and clear adjacent floats.
# A floated figure placed immediately before such an element ends up with no
# inline text to wrap around it — leaving an empty side-gutter in the column.
# This set is the truth source for the "is this paragraph a clearing block?"
# question used by _demote_float_if_no_wrap.
_CLEARING_TAGS = frozenset({"example", "callout"})


def _demote_float_if_no_wrap(fig_plan: dict | None, current_tag: str,
                              next_tag: str | None,
                              fallbacks: list[dict] | None = None,
                              asset_id: str = "") -> dict | None:
    """Auto-promote a `float-left/right` figure to a centred breakout when
    the surrounding text cannot wrap around it.

    Trigger: the anchor paragraph itself is a clearing breakout (callout /
    worked-example), or the next paragraph in the same phase is one. In
    either case a float would leave an empty column on the opposite side
    because the breakout has `clear: both`.

    Returns a shallow copy of fig_plan with `layout.track` set to "breakout"
    and a sensible width. Returns the original fig_plan untouched when no
    promotion is needed (or when fig_plan is None / has no float track).
    """
    if not fig_plan or not isinstance(fig_plan, dict):
        return fig_plan
    layout = fig_plan.get("layout")
    if not isinstance(layout, dict):
        return fig_plan
    track = layout.get("track", "")
    if track not in ("float-left", "float-right"):
        return fig_plan

    needs_demotion = (current_tag in _CLEARING_TAGS) or (next_tag in _CLEARING_TAGS)
    if not needs_demotion:
        return fig_plan

    promoted = {**fig_plan, "layout": {**layout, "track": "breakout",
                                         "width_pct": min(75, int(layout.get("width_pct", 70)) + 25)}}
    if fallbacks is not None:
        fallbacks.append({
            "asset_id": asset_id,
            "reason": (f"track-{track} demoted to breakout: anchor or next paragraph "
                        f"is a clearing block (avoid empty side-gutter)"),
        })
    return promoted


def _resolve_caption(asset_id: str, caption_arg: str, fig_plan: dict | None,
                     asset_notes: dict[str, str] | None) -> str:
    """Caption fallback chain (R7.5.1):
    1. fig.caption                     — explicit user-facing caption
    2. caption_arg (legacy call sites) — when callers pass a string directly
    3. fig.rationale_short             — only if it doesn't look like a designer note
    4. asset catalog notes             — descriptive title from 03_asset_cataloger
    5. ""                              — render no figcaption at all
    """
    if fig_plan and isinstance(fig_plan, dict):
        c = (fig_plan.get("caption") or "").strip()
        if c:
            return c

    c = (caption_arg or "").strip()
    if c:
        return c

    if fig_plan and isinstance(fig_plan, dict):
        r = (fig_plan.get("rationale_short") or "").strip()
        if r and not r.lower().startswith(_RATIONALE_PREFIXES):
            return r

    if asset_notes:
        n = asset_notes.get(asset_id, "").strip()
        if n:
            return n

    return ""


# Toggled by render_chapter via env / CLI flag. When False (default), missing
# captions render no <figcaption>; when True, the red [caption needed] aid prints.
_DRAFT_CAPTIONS = False


def paint_figure(asset_id: str, caption: str, fig_plan: dict | None, eid: str = "",
                 fallbacks: list[dict] | None = None,
                 asset_notes: dict[str, str] | None = None) -> str:
    """Paint a single figure from the plan's `layout` block (R7.5).

    Falls back to legacy `image_pattern + image_size` if `layout` is absent.
    Logs a fallback decision if neither is present.
    """
    if fig_plan is None or "layout" not in (fig_plan or {}):
        if fallbacks is not None:
            fallbacks.append({
                "asset_id": asset_id,
                "reason": "no `layout` block; legacy enum fallback" if fig_plan
                          else "no plan entry; default applied",
            })
    track, width_pct, clear_before, cap_pos = _resolve_layout(fig_plan)

    resolved_caption = _resolve_caption(asset_id, caption, fig_plan, asset_notes)
    if resolved_caption:
        figcap = f'<figcaption>{md_inline(resolved_caption)}</figcaption>'
    elif _DRAFT_CAPTIONS:
        figcap = '<figcaption><span class="caption-missing">[caption needed]</span></figcaption>'
    else:
        figcap = ""

    img_tag = (f'<img src="images/{html_mod.escape(asset_id)}" '
               f'alt="{html_mod.escape(resolved_caption[:120])}" loading="lazy">')
    inner = f'{figcap}{img_tag}' if cap_pos == "above" else f'{img_tag}{figcap}'

    style = "" if track == "full-bleed" else f' style="width: {width_pct}%;"'
    fig_html = (f'<figure class="fig track-{track}"{style} '
                f'data-id="{eid}" data-width-pct="{width_pct}">{inner}</figure>')
    if clear_before:
        return f'<div style="clear: both;"></div>{fig_html}'
    return fig_html


def paint_figure_group(grp: dict, eid: str = "") -> str:
    subrole = grp.get("subrole", "small-multiples")
    children = grp.get("child_asset_ids", [])
    grid = grp.get("grid_layout", "2x2")
    # Width + track come from the layout block (R7.5). Default to breakout 100%.
    track, width_pct, clear_before, _ = _resolve_layout(grp)
    if track in ("body", "float-left", "float-right"):
        track = "breakout"  # groups always clear surrounding floats
    style = f' style="width: {width_pct}%;"' if track != "full-bleed" else ""
    clear = '<div style="clear: both;"></div>' if clear_before else ""

    if subrole == "sequence-filmstrip":
        cells = "".join(
            f'<div class="strip-cell"><span class="strip-step-label">{i + 1}.</span>'
            f'<img src="images/{html_mod.escape(c)}" alt="" loading="lazy">'
            f'<figcaption>Step {i + 1}</figcaption></div>'
            for i, c in enumerate(children)
        )
        master_cap = grp.get("master_caption", "")
        return (
            f'{clear}<div class="img-sequence-filmstrip fig track-{track}"{style} data-id="{eid}">'
            f'{cells}<figcaption class="master-caption">{md_inline(master_cap)}</figcaption></div>'
        )
    # default: small-multiples grid
    cells = "".join(
        f'<div class="grid-cell">'
        f'<img src="images/{html_mod.escape(c)}" alt="" loading="lazy">'
        f'<figcaption></figcaption></div>'
        for c in children
    )
    master_cap = grp.get("master_caption", "")
    return (
        f'{clear}<div class="img-small-multiples-grid grid-{grid} fig track-{track}"{style} '
        f'data-id="{eid}">{cells}'
        f'<figcaption class="master-caption">{md_inline(master_cap)}</figcaption></div>'
    )


# ─────────────────────────────────────────────────────────────────────────────
# Margin column painters
# ─────────────────────────────────────────────────────────────────────────────
def paint_pull_quote(add: dict) -> str:
    return f'<blockquote class="pull-quote">{md_inline(add.get("quote_text_verbatim", ""))}</blockquote>'


def paint_key_term_gloss(add: dict) -> str:
    return (
        f'<div class="key-term-gloss">'
        f'<span class="kterm">{html_mod.escape(add.get("term", ""))}</span>'
        f'<span class="kdef">{md_inline(add.get("gloss", ""))}</span></div>'
    )


def paint_cross_ref(add: dict) -> str:
    return f'<div class="cross-ref">→ {md_inline(add.get("target_text", ""))}</div>'


def paint_addition(add: dict) -> str:
    kind = add.get("kind")
    if kind == "pull-quote":
        return paint_pull_quote(add)
    if kind == "key-term-gloss":
        return paint_key_term_gloss(add)
    if kind == "cross-ref":
        return paint_cross_ref(add)
    return ""


# ─────────────────────────────────────────────────────────────────────────────
# Tail-page components
# ─────────────────────────────────────────────────────────────────────────────
def paint_glossary(entries: list[dict]) -> str:
    rows = []
    for e in entries:
        term_en = html_mod.escape(e.get("term", ""))
        hi = e.get("term_hi")
        hi_html = f'<span class="glossary-term-hi">{html_mod.escape(hi)}</span>' if hi else ""
        rows.append(
            f'<div class="glossary-entry"><dt>'
            f'<span class="glossary-term-en">{term_en}</span>{hi_html}</dt>'
            f'<dd>{md_inline(e.get("gloss", ""))}</dd></div>'
        )
    return (
        f'<div class="glossary-block placement-breakout-full">'
        f'<div class="glossary-block-header">Glossary</div>'
        f'<dl>{"".join(rows)}</dl></div>'
    )


def paint_slip_ups(items: list[dict]) -> str:
    rows = []
    for it in items:
        rows.append(
            f'<div class="slip-up-entry">'
            f'<span class="slip-code">{html_mod.escape(it.get("code", ""))}</span>'
            f'<span>{md_inline(it.get("summary", ""))}</span></div>'
        )
    return (
        f'<div class="slip-up-block placement-breakout-full">'
        f'<div class="slip-up-header">Common slip-ups.</div>{"".join(rows)}</div>'
    )


def paint_capability_checklist(items: list[str]) -> str:
    lis = "".join(f'<li><span class="checkbox">&#9744;</span>{md_inline(i)}</li>' for i in items)
    return (
        f'<div class="capability-checklist placement-breakout-full">'
        f'<div class="checklist-title">What you should now be able to do</div>'
        f'<ul class="capability-list">{lis}</ul></div>'
    )


def paint_ncert_crosswalk(mapping: dict) -> str:
    """Render the back-of-chapter NCERT↔Singularity crosswalk panel.

    Reads `10_ncert_book_mapping.json` shape produced by Stage 07.8.
    """
    meta = mapping.get("mapping_metadata", {}) or {}
    edition = meta.get("ncert_edition", "")
    ncert_ch = meta.get("ncert_chapter", "")
    ncert_title = meta.get("ncert_chapter_title", "")
    meta_line = " · ".join(s for s in [
        f"NCERT edition: {html_mod.escape(str(edition))}" if edition else "",
        f"NCERT Chapter {html_mod.escape(str(ncert_ch))}: {html_mod.escape(str(ncert_title))}" if ncert_title else "",
    ] if s)

    rows: list[str] = []
    for m in mapping.get("mappings", []):
        relation = (m.get("relation") or "").strip()
        bucket = (m.get("confidence_bucket") or "").strip()
        ncert_entries = m.get("ncert") or []
        sing_entries = m.get("singularity") or []

        def _fmt_ncert(entries):
            if not entries:
                return '<span class="ref">—</span><span class="pages">no NCERT counterpart</span>'
            parts = []
            for e in entries:
                heading = html_mod.escape(e.get("heading", ""))
                pgs = ""
                if e.get("page_start"):
                    if e.get("page_end") and e["page_end"] != e["page_start"]:
                        pgs = f'pp. {e["page_start"]}–{e["page_end"]}'
                    else:
                        pgs = f'p. {e["page_start"]}'
                parts.append(
                    f'<span class="ref">{heading}</span>'
                    f'<span class="pages">{html_mod.escape(pgs)}</span>'
                )
            return "".join(parts)

        def _fmt_sing(entries):
            if not entries:
                return '<span class="ref">—</span><span class="pages">Singularity-original</span>'
            parts = []
            for e in entries:
                title = html_mod.escape(e.get("title", e.get("block_id", "")))
                bid = html_mod.escape(e.get("block_id", ""))
                pgs = ""
                if e.get("page_start"):
                    if e.get("page_end") and e["page_end"] != e["page_start"]:
                        pgs = f'pp. {e["page_start"]}–{e["page_end"]}'
                    else:
                        pgs = f'p. {e["page_start"]}'
                parts.append(
                    f'<span class="ref">{bid} · {title}</span>'
                    f'<span class="pages">{html_mod.escape(pgs)}</span>'
                )
            return "".join(parts)

        teacher_note = md_inline(m.get("teacher_note", ""))
        rel_class = bucket if bucket in {"high", "moderate", "low", "weak"} else ""
        rows.append(
            f'<div class="ncert-row">'
            f'<div class="ncert-side"><span class="label">NCERT</span>{_fmt_ncert(ncert_entries)}</div>'
            f'<div class="singularity-side"><span class="label">Singularity</span>{_fmt_sing(sing_entries)}</div>'
            f'<div class="ncert-relation {rel_class}">{html_mod.escape(relation or bucket)}</div>'
            + (f'<div class="ncert-teacher-note">{teacher_note}</div>' if teacher_note else "")
            + '</div>'
        )

    uncovered = mapping.get("uncovered_ncert_sections") or []
    uncovered_html = ""
    if uncovered:
        items = []
        for u in uncovered:
            heading = html_mod.escape(u.get("heading", ""))
            reason = html_mod.escape(u.get("reason", ""))
            items.append(f'<li>{heading} — {reason}</li>')
        uncovered_html = (
            f'<div class="ncert-uncovered">'
            f'<span class="uncovered-title">NCERT sections without a Singularity counterpart</span>'
            f'<ul>{"".join(items)}</ul></div>'
        )

    return (
        f'<div class="ncert-crosswalk placement-breakout-full">'
        f'<div class="ncert-crosswalk-header">Maps to NCERT</div>'
        + (f'<div class="ncert-crosswalk-meta">{meta_line}</div>' if meta_line else "")
        + "".join(rows) + uncovered_html +
        f'</div>'
    )


def paint_practice_block(label: str, items: list[dict]) -> str:
    li_parts = []
    for n, q in enumerate(items, 1):
        stem = md_inline(q.get("stem", ""))
        opts = q.get("options") or []
        opts_html = ""
        if opts:
            opts_html = '<ol class="mcq-options" type="a">' + "".join(
                f'<li>{md_inline(o.get("text", ""))}</li>' for o in opts
            ) + "</ol>"
        li_parts.append(
            f'<li class="practice-item"><span class="q-num">{n}.</span>'
            f'<div>{stem}{opts_html}</div></li>'
        )
    return (
        f'<div class="practice-block placement-breakout-full">'
        f'<div class="practice-header">{html_mod.escape(label)}</div>'
        f'<ol class="practice-list">{"".join(li_parts)}</ol></div>'
    )


# ─────────────────────────────────────────────────────────────────────────────
# Main entry
# ─────────────────────────────────────────────────────────────────────────────
def render_chapter(run_dir: Path) -> Path:
    draft = json.loads((run_dir / "05_clean_room_author.json").read_text(encoding="utf-8"))
    practice = {}
    pp = run_dir / "06_example_generator.json"
    if pp.exists():
        practice = json.loads(pp.read_text(encoding="utf-8"))

    plan_path = run_dir / "09_design_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8")) if plan_path.exists() else {}
    plan_lookups = _build_plan_lookups(plan) if plan else None

    # Asset notes from the cataloger — used as a last-resort caption fallback
    # so figures don't render as "[caption needed]" when the designer omits caption text.
    if plan_lookups is not None:
        cat_path = run_dir / "03_asset_cataloger.json"
        if cat_path.exists():
            try:
                cat = json.loads(cat_path.read_text(encoding="utf-8"))
                plan_lookups["asset_notes_by_id"] = {
                    a.get("id", ""): (a.get("notes") or "").strip()
                    for a in cat.get("assets", [])
                    if a.get("id")
                }
            except (json.JSONDecodeError, OSError):
                pass

    # subject + grade
    chapter_id = draft.get("chapter_id", "math_c?_ch?")
    m = re.match(r"^([a-z_]+)_c(\d+)_ch(\d+)$", chapter_id)
    subject = m.group(1) if m else "math"
    grade = m.group(2) if m else "?"
    chapter_num = m.group(3) if m else "?"
    subject_class = (plan.get("chapter", {}).get("subject_class")
                     or {"math": "subject-math", "science": "subject-science",
                         "social_science": "subject-sst", "english": "subject-english",
                         "hindi": "subject-hindi"}.get(subject, "subject-math"))

    enc_count = [0]
    fallback_decisions: list[dict] = []

    def fix(s: str) -> str:
        return _repair(s or "", enc_count)

    out_dir = run_dir / "preview"
    out_dir.mkdir(parents=True, exist_ok=True)
    _copy_images(run_dir, out_dir)

    # Block titles from plan (or fallback to concept names)
    part_titles_short = (plan.get("chapter_level", {}).get("part_titles_short") or [])
    if not part_titles_short:
        cg_path = run_dir / "02_concept_extractor.json"
        if cg_path.exists():
            cg = json.loads(cg_path.read_text(encoding="utf-8"))
            cname = {c["id"]: c.get("name", "") for c in cg.get("concepts", []) if c.get("id")}
            for blk in draft.get("blocks", []):
                t = blk.get("title")
                if not t:
                    for cid in blk.get("concept_ids") or []:
                        if cname.get(cid):
                            t = cname[cid]; break
                if t:
                    part_titles_short.append(t)

    sections_html: list[str] = []

    # Build per-block page-break list and per-page layout map (must precede first _wrap_page call).
    block_page_breaks: dict[str, bool] = {}
    block_first_page: dict[str, int] = {}
    page_layout: dict[int, str] = {}
    page_side: dict[int, str] = {}
    if plan_lookups and plan_lookups.get("page_meta"):
        for pn, page_entry in plan_lookups["page_meta"].items():
            page_layout[pn] = page_entry.get("layout", "two-column")
            page_side[pn] = page_entry.get("side", "")
        last_page_of_block: dict[str, int] = {}
        for eid, pn in plan_lookups["page_of_element"].items():
            for prefix in [b.get("id", "") for b in draft.get("blocks", [])]:
                if prefix and (eid.startswith(prefix + ".") or eid.startswith(prefix + "_") or eid == prefix):
                    last_page_of_block[prefix] = max(last_page_of_block.get(prefix, 0), pn)
                    block_first_page.setdefault(prefix, pn)
                    break
        block_ids_in_order = [b.get("id", "") for b in draft.get("blocks", [])]
        for i, bid_ in enumerate(block_ids_in_order):
            if i + 1 >= len(block_ids_in_order):
                continue
            next_bid = block_ids_in_order[i + 1]
            if (bid_ in last_page_of_block and next_bid in block_first_page
                    and last_page_of_block[bid_] != block_first_page[next_bid]):
                block_page_breaks[bid_] = True

    def _wrap_page(html: str, page_num: int | None) -> str:
        if page_num is None:
            page_num = 1
        layout = page_layout.get(page_num, "two-column")
        side = page_side.get(page_num, "recto" if page_num % 2 else "verso")
        return (f'<div class="book-page page-{page_num} side-{side} layout-{layout}" '
                f'data-page="{page_num}">{html}</div>')

    # Chapter opener — single-column header
    title = fix(draft.get("title", ""))
    opener_treatment = (plan.get("chapter_level", {}).get("opener_treatment") or "framed")
    sections_html.append(_wrap_page(
        f'<header class="part-row"><div class="main-col">'
        f'<div class="chapter-eyebrow">Class {grade} · Chapter {chapter_num}</div>'
        f'<h1 class="chapter-title">{html_mod.escape(title)}</h1>'
        f'</div><div class="margin-col"></div></header>', 1
    ))

    # Hook
    hook = draft.get("hook") or {}
    hook_main: list[str] = []
    hook_asset = hook.get("asset_id")
    if hook_asset:
        # plan figure entry by asset
        fig_plan = plan_lookups["figures_by_asset"].get(hook_asset) if plan_lookups else None
        # opener_treatment override: spread-bleed wins
        if opener_treatment == "spread-bleed":
            fig_plan = {**(fig_plan or {}), "image_pattern": "spread-bleed",
                        "image_size": "spread", "placement": "full-page"}
        hook_main.append(paint_figure(hook_asset, "", fig_plan, eid="hook-figure",
                                      fallbacks=fallback_decisions,
                                      asset_notes=plan_lookups["asset_notes_by_id"] if plan_lookups else None))
    for i, p in enumerate(hook.get("paragraphs", [])):
        text = fix(p.get("text", ""))
        # plan lookup for hook paragraphs uses block_id="HOOK", phase="hook"
        el_plan = plan_lookups["elements_by_ref"].get(_ref_key("HOOK", "hook", i)) if plan_lookups else None
        if el_plan:
            role = el_plan.get("role", "body")
            subrole = el_plan.get("subrole", "core")
            placement = el_plan.get("placement", "inline")
        else:
            tag = p.get("tag", "core")
            role, subrole, placement = ("body", "intuition", "inline") if tag == "intuition" else ("body", "core", "inline")
            fallback_decisions.append({"ref": f"HOOK|hook|{i}", "reason": "no plan entry"})
        hook_main.append(paint_paragraph(text, role, subrole, placement, eid=f"hook-p{i}"))
    sections_html.append(_wrap_page(
        f'<section class="part-row"><div class="main-col">{"".join(hook_main)}</div>'
        f'<div class="margin-col"></div></section>', 1
    ))

    # Introduction — sits between the hook and the first block. Two paragraphs:
    # one on why this chapter matters (`introduction-why`), one on the
    # capabilities the chapter delivers (`introduction-capabilities`). Painted
    # as `body` paragraphs with their tag as the subrole, in a `placement-
    # breakout-full` row so the CSS gives them their distinct visual register.
    introduction = draft.get("introduction") or {}
    intro_paras = introduction.get("paragraphs") or []
    if intro_paras:
        intro_main: list[str] = []
        for ii, p in enumerate(intro_paras):
            text = fix(p.get("text", ""))
            tag = p.get("tag", "introduction-why")
            # Stage 7.5 may override; prefer plan entry when present.
            ref_key = _ref_key("INTRODUCTION", "introduction", ii)
            el_plan = (plan_lookups["elements_by_ref"].get(ref_key)
                       if plan_lookups else None)
            if el_plan:
                role = el_plan.get("role", "body")
                subrole = el_plan.get("subrole", tag)
                placement = el_plan.get("placement", "breakout-full")
            else:
                role, subrole, placement = "body", tag, "breakout-full"
            intro_main.append(paint_paragraph(text, role, subrole, placement,
                                                eid=f"intro-p{ii}"))
        sections_html.append(_wrap_page(
            f'<section class="part-row introduction"><div class="main-col">'
            f'{"".join(intro_main)}</div><div class="margin-col"></div></section>',
            1
        ))

    # Blocks
    for bi, blk in enumerate(draft.get("blocks", [])):
        bid = blk.get("id", "")
        block_title = fix(blk.get("title") or (part_titles_short[bi] if bi < len(part_titles_short) else ""))
        main: list[str] = []
        if block_title:
            main.append(f'<h2 class="part-title">{html_mod.escape(block_title)}</h2>')

        # Block-scoped dedup: once an asset has been painted inside this block
        # (whether from the plan figures[] or an author asset_ref), skip any
        # later occurrence of the same asset_id (R7.5.3 rule 6).
        seen_in_block: set[str] = set()

        # Walk phases × paragraphs
        for ph in blk.get("phases", []):
            pname = ph.get("phase", "")
            paragraphs = ph.get("paragraphs", []) or []
            for pi, p in enumerate(paragraphs):
                ref_key = _ref_key(bid, pname, pi)
                text = fix(p.get("text", ""))
                current_tag = p.get("tag", "core")
                next_tag = paragraphs[pi + 1].get("tag", "core") if pi + 1 < len(paragraphs) else None

                # Figures anchored to this paragraph (plan-level), painted before the body
                if plan_lookups:
                    for fig in plan_lookups["figures_by_anchor"].get(ref_key, []):
                        aid = fig.get("ref", {}).get("asset_id", "")
                        if aid and aid not in plan_lookups["grouped_asset_ids"]:
                            # In-block dedup: skip a second figure pointing to the same asset
                            # within the same anchor block (R7.5.3 rule 6).
                            if aid in seen_in_block:
                                fallback_decisions.append({
                                    "asset_id": aid, "block": bid,
                                    "reason": "duplicate same-asset figure in block; suppressed",
                                })
                                continue
                            seen_in_block.add(aid)
                            fig = _demote_float_if_no_wrap(fig, current_tag, next_tag,
                                                            fallbacks=fallback_decisions,
                                                            asset_id=aid)
                            main.append(paint_figure(aid, "", fig,
                                                     eid=f"{bid}-{pname}-fig-{pi}",
                                                     fallbacks=fallback_decisions,
                                                     asset_notes=plan_lookups["asset_notes_by_id"]))
                    for grp in plan_lookups["groups_by_anchor"].get(ref_key, []):
                        main.append(paint_figure_group(grp, eid=grp.get("element_id", f"{bid}-grp")))

                # If plan has this paragraph, use its decisions
                if plan_lookups and ref_key in plan_lookups["elements_by_ref"]:
                    el = plan_lookups["elements_by_ref"][ref_key]
                    role = el.get("role", "body")
                    subrole = el.get("subrole", "core")
                    placement = el.get("placement", "inline")
                else:
                    # fallback: derive from author tag (no heuristic for callouts)
                    tag = p.get("tag", "core")
                    if tag == "callout":
                        role, subrole, placement = "callout", "watch-out", "inline"
                        fallback_decisions.append({"ref": ref_key, "reason": "callout without plan; defaulted to watch-out"})
                    elif tag == "intuition":
                        role, subrole, placement = "body", "intuition", "inline"
                    elif tag == "summary":
                        role, subrole, placement = "body", "core", "inline"
                    elif tag == "example":
                        role, subrole, placement = "worked-example", "plan-solve-check", "breakout-full"
                    else:
                        role, subrole, placement = "body", "core", "inline"

                main.append(paint_paragraph(text, role, subrole, placement, eid=f"{bid}-{pname}-{pi}"))

                # Walk author asset_refs that aren't already painted via plan
                for aref in (p.get("asset_refs") or []):
                    if plan_lookups:
                        if aref in plan_lookups["grouped_asset_ids"]:
                            continue
                        if any(f.get("ref", {}).get("asset_id") == aref
                               for f in plan_lookups["figures_by_anchor"].get(ref_key, [])):
                            continue
                        if aref in seen_in_block:
                            fallback_decisions.append({
                                "asset_id": aref, "block": bid,
                                "reason": "asset_ref duplicates a figure already in block; suppressed",
                            })
                            continue
                        fig_plan = plan_lookups["figures_by_asset"].get(aref)
                    else:
                        fig_plan = None
                    if plan_lookups:
                        seen_in_block.add(aref)
                    fig_plan = _demote_float_if_no_wrap(fig_plan, current_tag, next_tag,
                                                          fallbacks=fallback_decisions,
                                                          asset_id=aref)
                    main.append(paint_figure(aref, "", fig_plan,
                                             eid=f"{bid}-{pname}-{pi}-asset-{aref}",
                                             fallbacks=fallback_decisions,
                                             asset_notes=plan_lookups["asset_notes_by_id"] if plan_lookups else None))

        # Margin column for this block: only reserved when a key-term gloss
        # is present. Thumb rule — no glossary, no gutter. Pull-quotes,
        # cross-refs and part-nav alone do not reserve the margin.
        margin: list[str] = []
        adds = plan_lookups["additions_by_anchor_block"].get(bid, []) if plan_lookups else []
        has_gloss = any(a.get("kind") == "key-term-gloss" for a in adds)
        if has_gloss:
            for add in adds:
                margin.append(paint_addition(add))

        margin_html = "".join(margin).strip()
        margin_class = " has-margin" if margin_html else ""
        # Margin-col emitted FIRST in DOM so float-right makes body flow
        # around the gloss; once the float ends, body fills full width.
        if margin_html:
            section_inner = (
                f'<div class="margin-col">{margin_html}</div>'
                f'<div class="main-col">{"".join(main)}</div>'
            )
        else:
            section_inner = f'<div class="main-col">{"".join(main)}</div>'
        sections_html.append(_wrap_page(
            f'<section class="part-row{margin_class}" data-block="{bid}">'
            f'{section_inner}</section>',
            block_first_page.get(bid)
        ))
        if block_page_breaks.get(bid):
            sections_html.append('<div class="page-break"></div>')

    # Summary — plan can promote to a callout via SUMMARY/summary/<index>
    if draft.get("summary"):
        body_parts: list[str] = []
        for si, p in enumerate(draft["summary"].get("paragraphs", [])):
            text = fix(p.get("text", ""))
            ref_key = _ref_key("SUMMARY", "summary", si)
            if plan_lookups and ref_key in plan_lookups["elements_by_ref"]:
                el = plan_lookups["elements_by_ref"][ref_key]
                role = el.get("role", "body")
                subrole = el.get("subrole", "core")
                placement = el.get("placement", "inline")
            else:
                role, subrole, placement = "body", "core", "inline"
            body_parts.append(paint_paragraph(text, role, subrole, placement,
                                              eid=f"SUMMARY-{si}"))
        sections_html.append(_wrap_page(
            f'<section class="part-row"><div class="main-col">'
            f'<h2 class="part-title">Bringing it together</h2>{"".join(body_parts)}'
            f'</div><div class="margin-col"></div></section>',
            max(page_layout) if page_layout else None
        ))

    # Practice + worked examples
    we = practice.get("worked_examples") or []
    if we:
        we_html_parts = []
        for idx, w in enumerate(we):
            scenario = fix(w.get("scenario", ""))
            steps = "\n".join(f"- {s.get('text', '')}" for s in (w.get("steps") or []))
            answer = w.get("answer", "")
            cw = w.get("common_wrong_answer") or {}
            cw_md = (f"\n*A common wrong answer:* {cw.get('value', '')} "
                     f"— misconception code `{cw.get('misconception_code', '')}`."
                     if cw else "")
            we_html_parts.append(paint_worked_example_psc(
                fix(scenario),
                fix(steps + (f"\n\n**Answer:** {answer}" if answer else "") + cw_md),
                fix("Check the answer is consistent with the question."),
                f"Example {idx + 1}.", "breakout-full",
                w.get("id", f"WE{idx}")
            ))
        sections_html.append(_wrap_page(
            f'<section class="part-row"><div class="main-col">'
            f'<h2 class="part-title">Worked examples</h2>{"".join(we_html_parts)}'
            f'</div><div class="margin-col"></div></section>',
            max(page_layout) if page_layout else None
        ))
    pq = practice.get("practice") or []
    if pq:
        sections_html.append(_wrap_page(
            f'<section class="part-row"><div class="main-col">'
            f'<h2 class="part-title">Practice</h2>'
            f'{paint_practice_block("Block 1 · Apply", pq)}'
            f'</div><div class="margin-col"></div></section>',
            max(page_layout) if page_layout else None
        ))

    # Glossary
    if draft.get("key_words"):
        sections_html.append(_wrap_page(
            f'<section class="part-row"><div class="main-col">'
            f'{paint_glossary([{**kw, "gloss": fix(kw.get("gloss", ""))} for kw in draft["key_words"]])}'
            f'</div></section>',
            max(page_layout) if page_layout else None
        ))

    # Misconceptions
    if draft.get("misconception_glossary"):
        items = [{"code": m["code"], "summary": fix(m.get("summary", ""))}
                 for m in draft["misconception_glossary"]]
        sections_html.append(_wrap_page(
            f'<section class="part-row"><div class="main-col">'
            f'{paint_slip_ups(items)}</div></section>',
            max(page_layout) if page_layout else None
        ))

    # Capability checklist
    cg_path = run_dir / "02_concept_extractor.json"
    if cg_path.exists():
        cg = json.loads(cg_path.read_text(encoding="utf-8"))
        objs = []
        for c in cg.get("concepts", []):
            for lo in c.get("learning_objectives", []):
                objs.append(lo)
        if objs:
            sections_html.append(_wrap_page(
                f'<section class="part-row"><div class="main-col">'
                f'{paint_capability_checklist([fix(o) for o in objs])}'
                f'</div></section>',
                max(page_layout) if page_layout else None
            ))

    # NCERT crosswalk — emitted only when Stage 07.8 has produced a mapping.
    ncert_map_path = run_dir / "10_ncert_book_mapping.json"
    if ncert_map_path.exists():
        ncert_mapping = json.loads(ncert_map_path.read_text(encoding="utf-8"))
        sections_html.append(_wrap_page(
            f'<section class="part-row"><div class="main-col">'
            f'{paint_ncert_crosswalk(ncert_mapping)}'
            f'</div></section>',
            max(page_layout) if page_layout else None
        ))

    head_comments = []
    if enc_count[0]:
        head_comments.append(f"<!-- encoding-repair: {enc_count[0]} replacements -->")
    if not plan:
        head_comments.append("<!-- design-plan: missing; renderer fell back to author tags -->")
    if fallback_decisions:
        head_comments.append(f"<!-- fallback-decisions: {len(fallback_decisions)} -->")

    # Single-page only — sections render in document order, one .book-page each.
    # Standalone page-break divs are kept (redundant with .book-page page-break-after,
    # but harmless on screen and explicit in print).

    full = _SHELL.format(
        title=html_mod.escape(title), grade=html_mod.escape(grade), subject=subject,
        subject_class=subject_class, chapter_num=chapter_num,
        css=_CSS_TEXT, head_comments="\n  ".join(head_comments),
        body="\n".join(sections_html),
    )
    status = _self_validate(full)
    full = full.replace("<!-- render-status: PENDING -->",
                        f"<!-- render-status: {status} -->")

    (out_dir / "index.html").write_text(full, encoding="utf-8")
    (out_dir / "chapter.html").write_text(full, encoding="utf-8")
    (out_dir / "styles.css").write_text(_CSS_TEXT, encoding="utf-8")

    _write_render_manifest(run_dir, draft, practice, status,
                           enc_count[0], fallback_decisions, plan)
    _try_pdf(out_dir / "index.html", out_dir / "chapter.pdf")
    return out_dir / "index.html"


_SHELL = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} — Singularity Class {grade}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,300..900;1,8..60,300..900&family=Inter:wght@400;500;600;700&family=Tiro+Devanagari+Hindi&family=Mukta:wght@400;600;700&display=swap" rel="stylesheet">
  <script>
  window.MathJax = {{
    tex: {{ tags: 'ams', packages: {{'[+]': ['ams','mhchem','cancel']}} }},
    output: {{ font: 'mathjax-stix2', linebreaks: {{ inline: false, width: '100%' }} }},
    svg: {{ fontCache: 'global' }}
  }};
  </script>
  <script src="https://cdn.jsdelivr.net/npm/mathjax@4/tex-svg.js" async></script>
  {head_comments}
  <!-- render-status: PENDING -->
  <style>{css}</style>
</head>
<body class="chapter {subject_class}">
  <article class="chapter-body" data-subject="{subject}" data-grade="{grade}" data-chapter="{chapter_num}">
{body}
  </article>
</body>
</html>
"""


def _self_validate(html: str) -> str:
    fails: list[str] = []
    if any(seq in html for seq in ("â€", "âˆ", "Ã—", "Ã·")):
        fails.append("encoding-residue")
    for token in (".we-plan", ".callout.watch-out", ".callout.big-idea",
                  ".callout.discrepant-spark", ".subject-math",
                  ".glossary-block", ".slip-up-block"):
        if token not in html:
            fails.append(f"css-missing:{token}")
    if 'class="chapter subject-' not in html:
        fails.append("subject-skin-missing")
    return "PASS" if not fails else "FAIL: " + ", ".join(sorted(set(fails)))


def _copy_images(run_dir: Path, out_dir: Path) -> None:
    src = run_dir / "images"
    if not src.exists():
        return
    dest = out_dir / "images"
    dest.mkdir(parents=True, exist_ok=True)
    for p in src.iterdir():
        if p.is_file():
            (dest / p.name).write_bytes(p.read_bytes())


def _write_render_manifest(run_dir: Path, draft: dict, practice: dict, status: str,
                           encoding_repairs: int, fallback_decisions: list[dict],
                           plan: dict) -> None:
    n_paras = sum(len(ph.get("paragraphs", []))
                  for blk in draft.get("blocks", [])
                  for ph in blk.get("phases", []))
    manifest = {
        "title": draft.get("title"),
        "render_status": status,
        "encoding_repairs": encoding_repairs,
        "design_plan_present": bool(plan),
        "design_plan_ready_for_render": (plan.get("self_audit", {})
                                         .get("ready_for_render") if plan else None),
        "fallback_decisions_count": len(fallback_decisions),
        "fallback_decisions": fallback_decisions[:50],
        "blocks_rendered": len(draft.get("blocks", [])),
        "paragraphs_rendered": n_paras,
        "questions_rendered": len(practice.get("practice", [])),
        "worked_examples_rendered": len(practice.get("worked_examples", [])),
        "plan_elements": len(plan.get("elements", [])),
        "plan_figures": len(plan.get("figures", [])),
        "plan_figure_groups": len(plan.get("figure_groups", [])),
        "plan_additions": len(plan.get("additions", [])),
        "plan_pages": len(plan.get("pages", [])),
        "plan_total_pages": plan.get("chapter", {}).get("total_pages"),
        "plan_fill_percent_avg": plan.get("self_audit", {}).get("fill_percent_avg"),
        "plan_layout_counts": _count_layouts(plan),
    }
    (run_dir / "09_render_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8")


def _count_layouts(plan: dict) -> dict:
    counts = {"two-column": 0, "full-width": 0, "unset": 0}
    for page in plan.get("pages", []):
        layout = page.get("layout")
        if layout in counts:
            counts[layout] += 1
        else:
            counts["unset"] += 1
    return counts


def _try_pdf(html_path: Path, pdf_path: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto(html_path.as_uri())
            page.wait_for_load_state("networkidle", timeout=10000)
            page.pdf(path=str(pdf_path), format="A4",
                     margin={"top": "18mm", "bottom": "22mm", "left": "22mm", "right": "28mm"},
                     print_background=True)
            browser.close()
    except Exception:
        pass
