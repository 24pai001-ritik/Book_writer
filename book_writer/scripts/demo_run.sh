#!/usr/bin/env bash
# Reasonify pipeline — end-to-end demo run.
#
# Runs the full English production pipeline against a tiny test fixture
# using the MOCK LLM client (no API calls, no API key required).
#
# Use this to:
#   - Validate that all agent wiring is correct after a fresh install
#   - Sanity-check the orchestrator flow before paying for real LLM tokens
#   - Verify that a new env (Docker, CI) has all dependencies in place
#
# To run with REAL LLM:
#   1. export ANTHROPIC_API_KEY=sk-ant-...
#   2. unset REASONIFY_USE_MOCK
#   3. swap the test fixture for a real NCERT PDF
#   4. ./scripts/demo_run.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# ---- Mock mode (default) ----
export REASONIFY_USE_MOCK="${REASONIFY_USE_MOCK:-1}"
export PYTHONPATH="$ROOT"

if [[ "$REASONIFY_USE_MOCK" == "1" ]]; then
    echo "Running in MOCK mode (no LLM API calls)."
    echo "  To use real Claude: unset REASONIFY_USE_MOCK and export ANTHROPIC_API_KEY"
else
    if [[ -z "${ANTHROPIC_API_KEY:-}" ]]; then
        echo "ERROR: ANTHROPIC_API_KEY not set and REASONIFY_USE_MOCK != 1"
        exit 1
    fi
    echo "Running with real Claude API."
fi

# ---- Test fixture ----
FIXTURE_PDF="$ROOT/_shared/test_fixtures/sample_chapter.pdf"
FIXTURE_IMAGES="$ROOT/_shared/test_fixtures/sample_images"

if [[ ! -f "$FIXTURE_PDF" ]]; then
    echo "Fixture PDF missing — generating a tiny test PDF..."
    mkdir -p "$(dirname "$FIXTURE_PDF")" "$FIXTURE_IMAGES"
    python3 -c "
import io
from pathlib import Path
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    p = Path('$FIXTURE_PDF')
    c = canvas.Canvas(str(p), pagesize=A4)
    c.setFont('Helvetica', 14)
    c.drawString(100, 750, 'Vocation')
    c.drawString(100, 720, 'by Rabindranath Tagore')
    c.drawString(100, 680, 'When the gong sounds ten in the morning')
    c.drawString(100, 660, 'and I walk to school by our lane,')
    c.drawString(100, 640, 'every day I meet the hawker crying,')
    c.drawString(100, 620, 'Bangles, crystal bangles!')
    c.drawString(100, 580, 'Working with the poem:')
    c.drawString(100, 560, '1. What does the speaker want to be when he grows up?')
    c.drawString(100, 540, '2. Why does the speaker envy the hawker?')
    c.save()
    print('  Generated:', p)
except ImportError:
    # Fallback: create a placeholder text file (extractor will use OCR or fail gracefully)
    Path('$FIXTURE_PDF').write_bytes(b'%PDF-1.4\n%minimal placeholder\n')
    print('  reportlab not installed; wrote placeholder PDF stub')
"
fi

OUT_DIR="$ROOT/runs/demo_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUT_DIR"

echo "Output directory: $OUT_DIR"
echo "Pipeline starting..."
echo

python3 english/runtime/orchestrator/run_chapter_production.py \
    --grade 5 \
    --textbook Santoor \
    --chapter-id ch9_vocation \
    --ncert-pdf "$FIXTURE_PDF" \
    --image-folder "$FIXTURE_IMAGES" \
    --output "$OUT_DIR" \
    --ncert-edition "Santoor-2024" \
    --language english || rc=$?

rc=${rc:-0}

echo
echo "=========================================="
echo "Pipeline exit code: $rc"
echo "Outputs:"
ls -la "$OUT_DIR"
echo
echo "Pipeline status:"
if [[ -f "$OUT_DIR/pipeline_status.json" ]]; then
    cat "$OUT_DIR/pipeline_status.json"
fi
echo
echo "Audit verdict (if reached):"
if [[ -f "$OUT_DIR/audit_report.json" ]]; then
    python3 -c "import json; r=json.load(open('$OUT_DIR/audit_report.json')); print(' overall_verdict:', r.get('overall_verdict')); [print(f'  {c[\"name\"]}: {c[\"verdict\"]}') for c in r.get('checks', [])]"
fi

echo
if [[ $rc -eq 0 ]]; then
    echo "DEMO PASSED."
elif [[ $rc -eq 1 ]]; then
    echo "DEMO COMPLETED WITH BORDERLINE VERDICT (acceptable in mock mode)."
else
    echo "DEMO FAILED with exit code $rc"
    echo "  2 = HUMAN_REVIEW required (mode determination)"
    echo "  3 = WALL_VERIFICATION_FAILED"
    echo "  4 = AGENT5_POST_CHECK_FAILED"
    echo "  5 = AGENT7_FAIL_MAX_RETRIES"
    echo "  6 = DEVANAGARI_FAIL (Hindi only)"
    echo "  7 = MORAL_RIGHTS_FAIL (Hindi only)"
    echo "  8 = TRANSLATION_DETECTED (Hindi only)"
fi
exit $rc
