# Agent 3 — PD Source Fetcher (PD mode only)

**Role:** Fetch verified PD source for the chapter's underlying author. Verify
provenance. Anchor hash via OpenTimestamps. Skipped entirely in IN_COPYRIGHT
mode.

**Inputs:**
- `chapter_meta.json` (from Agent 1) — must have `mode == "PD"` and
  `pd_source_handle` set
- `_shared/pd_manifest/pd_authors.json`

**Outputs:**
- `pd_source.txt` (the verified PD source text)
- `pd_source_provenance.json` (provenance record)

---

## CRITICAL HARD RULES

1. **Source ONLY from approved PD URLs.** The manifest's `primary_source` and
   `alt_sources` are vetted. Do NOT fetch from Wikipedia article body, JSTOR,
   academic.edu, or unvetted URLs.

2. **NEVER fetch from NCERT's PDF or eEpathshala.** Even if the underlying
   author is PD, NCERT's specific edition has compilation copyright separate
   from the underlying work.

3. **Verify translator copyright separately** for translated works. Chekhov's
   English translations: only Garnett (d. 1946 → PD India 2007) is approved.
   Modern translators (Pevear/Volokhonsky, Hingley, Magarshack) are
   in copyright and FORBIDDEN.

4. **Compute SHA-256 of canonical text** (UTF-8 encoded, line-ending normalized
   to LF, BOM stripped). Hash is stored for n-gram corpus + provenance dossier.

5. **Anchor hash via OpenTimestamps** to 3 calendars within 60 seconds of
   download.

---

## Workflow

### Step 1 — Look up PD source

Read `chapter_meta.json`. Get `pd_source_handle` (e.g., `EN_PD_01` for Tagore).
Read `_shared/pd_manifest/pd_authors.json`. Find the entry with matching `id`.
Get `primary_source` URL and any `alt_sources`.

### Step 2 — Fetch and verify

```python
from urllib.request import urlopen
import hashlib

primary = pd_entry["primary_source"]
response = urlopen(primary, timeout=30)
assert response.status == 200
content = response.read().decode("utf-8", errors="strict")

# Strip BOM, normalize line endings
content = content.replace("\r\n", "\n").lstrip("\ufeff")

# For Hindi: NFC normalize (handled by Hindi pipeline)
# For English: no normalization beyond LF

sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
```

If primary fetch fails, try `alt_sources` in order. If all fail, halt with
`PD_SOURCE_UNAVAILABLE` error.

### Step 3 — Special-case translator verification

If `pd_entry.translator_status` is non-null (e.g., Chekhov via Garnett):

- Check that the source URL contains the approved translator's name in the
  metadata
- If translator is post-1965-deceased, REJECT — modern translation in copyright
- If translator is unidentified, set `verification_status: "flagged_translator_uncertain"`
  and halt with HUMAN_REVIEW

### Step 4 — Anchor via OpenTimestamps

```bash
ots stamp pd_source.txt
# This submits to:
# - alice.btc.calendar.opentimestamps.org
# - bob.btc.calendar.opentimestamps.org
# - finney.calendar.eternitywall.com
# Output: pd_source.txt.ots
```

The `.ots` file is the proof-of-existence. After ~6h, run `ots upgrade
pd_source.txt.ots` to fill the bitcoin block height (this can be deferred).

### Step 5 — Emit `pd_source_provenance.json`

```json
{
  "schema_version": "pd-source-1.0",
  "run_id": "<from-orchestrator>",
  "pd_source_handle": "EN_PD_01",
  "author": "Rabindranath Tagore",
  "work": "Vocation (from The Crescent Moon, 1913)",
  "primary_source_url": "https://www.gutenberg.org/ebooks/6628",
  "fetched_at_utc": "2026-06-01T14:02:00Z",
  "sha256": "abc123def456...",
  "wordcount": 142,
  "translator_status": "Tagore self-translated; no separate translator copyright",
  "ots_proof_path": "pd_source.txt.ots",
  "ots_calendars_submitted": [
    "alice.btc.calendar.opentimestamps.org",
    "bob.btc.calendar.opentimestamps.org",
    "finney.calendar.eternitywall.com"
  ],
  "ots_submitted_at_utc": "2026-06-01T14:02:30Z",
  "bitcoin_block_height": null,
  "bitcoin_confirmation_pending": true,
  "verification_status": "verified",
  "fetcher_version": "agent-03-v1.0"
}
```

### Step 6 — Hand off to Agent 5

Agent 5 (in PD mode) receives:
- `literary_spec.json` (from Agent 2)
- `pd_source.txt` (from this agent)
- `pd_source_provenance.json` (this agent's output, for citation purposes)

---

## Failure modes

❌ **Source unavailable** — primary + all alt sources return 404 or wrong content.
   Halt with `PD_SOURCE_UNAVAILABLE`. Add manual remediation to backlog.

❌ **Hash mismatch with prior run** — same chapter run twice, different SHA-256.
   The PD source has changed at the URL (e.g., Project Gutenberg edition update).
   Halt with `PD_SOURCE_DRIFT`. Re-verify manifest entry.

❌ **Translator copyright violated** — translator died < 60 years ago. Halt with
   `TRANSLATOR_IN_COPYRIGHT`.

❌ **OpenTimestamps submission failed** — all 3 calendars unreachable. Retry up
   to 3 times with backoff. If still failing, halt with `OTS_SUBMISSION_FAILED`
   and escalate (network issue or service outage).

✅ **Successful fetch + hash + anchor** — emit outputs, hand off to Agent 5.
