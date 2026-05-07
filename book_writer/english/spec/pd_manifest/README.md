# English PD Author Manifest

The full PD author registry lives in `_shared/pd_manifest/pd_authors.json`,
which contains both English and Hindi authors with their death years, PD
status, and approved source URLs.

This directory exists for any English-specific manifest tooling.

## Filter for English authors

```bash
jq '.english.authors[]' ../../_shared/pd_manifest/pd_authors.json
```

## English authors currently in PD (May 2026)

The full list is in `_shared/pd_manifest/pd_authors.json`. Notable English
authors on the manifest:

- **Robert Frost** (d. 1963 → PD India 2024) — *The Road Not Taken*, *Stopping
  by Woods on a Snowy Evening*, *Mending Wall*, *Dust of Snow*. Found in
  Cl 9 *Beehive*.
- **Rabindranath Tagore** (d. 1941 → PD India long ago) — *Vocation* and
  many shorter pieces. Found in Cl 5 *Santoor*.
- **Leo Tolstoy** (d. 1910 → PD globally) — *The Three Questions* and others.
- **William Wordsworth, John Keats, Shelley, Coleridge** — all PD.
- **Charles Dickens, Mark Twain, Jane Austen** — PD.
- **Lewis Carroll** — PD.
- **George Bernard Shaw** (d. 1950 → PD India 2010) — multiple plays.
- **Anton Chekhov** (d. 1904 → PD globally).
- **W.B. Yeats** (d. 1939 → PD India 1999).
- **Rudyard Kipling** (d. 1936 → PD India 1996) — caution: jingoistic poems
  not appropriate for Reasonify pedagogy regardless of PD status.

## Approved source domains for English

- gutenberg.org
- archive.org (PD only)
- wikisource.org
- poetryfoundation.org (verify per-poem)

See `english/tools/pd_sourcer/fetch.py` for fetcher implementation.
