# Bhaavarth Eligibility — Gate Logic

> **Status:** Production gate. Enforced by Agent 5b (Bhaavarth Generator) and
> verified by Agent 7 (Compliance Auditor C9 check).
> **Legal anchor:** *Blackwood & Sons v. A.N. Parasuraman* (Mad HC 1959) +
> Indian Copyright Act §22 (life + 60yr).
> **Last review:** 2026-05-04. Next review: 2027-01-01 (annual PD calendar).

---

## The single hard rule

```python
def bhaavarth_eligibility(poem_author, current_year):
    """
    Returns one of:
      - PERMIT_FULL: bhaavarth permitted (still paired with §57 guard)
      - FORBID_USE_THEMATIC: bhaavarth forbidden, abstract analysis only
      - FORBID_FLAG_FOR_REVIEW: pipeline halts, human/legal review required
    """
    if poem_author.death_year is None:
        # Living author OR death year unknown
        return "FORBID_FLAG_FOR_REVIEW"

    if poem_author.death_year + 60 < current_year:
        # PD per §22 — bhaavarth permitted
        return "PERMIT_FULL"

    # Author still in copyright
    return "FORBID_USE_THEMATIC"
```

Bhaavarth (line-by-line poem explanation) is the most legally dangerous Hindi
pedagogy move. *Blackwood v. Parasuraman* is the precedent: commercial guidebooks
paraphrasing prescribed literary works = infringement. Bhaavarth IS line-by-line
paraphrase. So bhaavarth is permissible only when economic copyright has lapsed.

§57 moral rights are a SEPARATE concern (perpetual). PD authors still need §57
guard — but they pass the economic-copyright gate.

---

## The PD whitelist (May 2026 snapshot)

Authors whose bhaavarth is PERMITTED. All paired with §57 guard.

### Centuries-PD (no death year tracked beyond 60yr)

- Kabir Das (d. 1518)
- Tulsidas (d. 1623)
- Surdas (d. 1583)
- Mirabai (d. 1547)
- Raidas / Ravidas (d. 1540)
- Lalleshwari / Lal Ded (d. 1392)
- Raskhan (d. 1628)
- Bhushan (d. 1715)
- Bihari Lal (d. 1664)
- Keshavdas (d. 1617)
- Ghananand (d. 1739)
- Padmakar (d. 1833) — PD India 1894
- Matiram (d. 1718)
- Dev (Devdatt) (d. 1768)
- Bharatendu Harishchandra (d. 1885) — PD India 1946

### Old PD (life + 60 cleanly satisfied)

- Mahavir Prasad Dwivedi (d. 1938) — PD India 1999
- Premchand (d. 1936) — PD India 1997
- Jayshankar Prasad (d. 1937) — PD India 1998

### Recent PD (life + 60 satisfied, recently)

- Subhadra Kumari Chauhan (d. 1948) — PD India 2009
- (Sumitranandan Pant, d. 1977 — PD India 2038, **NOT YET**)

### Newly PD (still warm — verify ingestion is post-PD-date)

- **Suryakant Tripathi 'Nirala' (d. 1961) — PD India 2022**
- **Rahul Sankrityayan (d. 1963) — PD India 2024**
- **Maithili Sharan Gupt (d. 1964) — PD India 2025**

---

## The blacklist (FORBID_USE_THEMATIC)

Authors whose bhaavarth is FORBIDDEN until their PD year. Substitute analysis
schema only.

| Author | Death year | PD India year |
|---|---|---|
| Mohan Rakesh | 1972 | 2033 |
| Ramdhari Singh Dinkar | 1974 | 2035 |
| Sumitranandan Pant | 1977 | 2038 |
| Jagdish Chandra Mathur | 1978 | 2039 |
| Bhavani Prasad Mishra | 1985 | 2046 |
| Mahadevi Verma | 1987 | 2048 |
| Sachchidananda Hirananda Vatsyayan 'Agyeya' | 1987 | 2048 |
| Kanhaiyalal Mishra Prabhakar | 1995 | 2056 |
| Nirankar Dev Sevak | 1996 | 2057 |
| Nagarjun (Vaidyanath Mishra) | 1998 | 2059 |
| Harivansh Rai Bachchan | 2003 | 2064 |
| Leelavati Bhagwat | 2009 | 2070 |
| Shekhar Joshi | 2022 | 2083 |
| Yatindra Mishra | living | TBD + 60 |

For these authors, Agent 5 produces **substitute analysis**:

- Contextual framing (80-120 words)
- Abstract theme list (no plot reconstruction)
- Craft observations (chhand tag, alankar, voice, structure note)
- ≤15 शब्दार्थ entries — dictionary forms; **NO example sentences using poem
  syntax** (would risk verse-fragment leakage)
- HOTS questions about technique, period, comparison — NOT about plot/scene/arc
- Total chunk length ≤400 Hindi words
- N-gram overlap with known-poem corpus ≥6-token match → automatic REJECT

---

## The FLAG list (HUMAN_REVIEW required)

| Case | Reason | Action |
|---|---|---|
| Death year unknown | Cannot compute eligibility | Halt; legal team verifies birth/death dates |
| Living author with no death year | Definitionally still copyrighted | Halt; substitute analysis only |
| Pseudonym with multiple possible identifications | Author identity unclear | Halt; require attribution verification |
| Translator copyright unresolved (e.g., Nehru's Hindi *Bharat ki Khoj*) | Underlying author may be PD but translator may not be | Halt; either commission fresh translation OR verify translator's death |
| Previously-anthologised under different attribution | Attribution chain unclear | Halt; verify with NCERT publication record |

---

## Annual review (every January 1)

1. Compute current year.
2. For each author in `_shared/pd_manifest/pd_authors.json` blacklist, check if
   `death_year + 60 == current_year`. If yes → move to whitelist.
3. Update this gate logic file.
4. Re-run any IN_COPYRIGHT chunks for newly-PD authors? **NO** — they were
   correctly produced under the rules in force at the time. New chunks for those
   chapters going forward use PD mode.

---

## Implementation

The function is implemented in `tools/bhaavarth_gate/gate.py`:

```python
from datetime import datetime

CURRENT_YEAR = datetime.now().year

WHITELIST_AUTHORS = {
    "Kabir Das": 1518, "Tulsidas": 1623, "Surdas": 1583,
    "Mirabai": 1547, "Raidas": 1540, "Lalleshwari": 1392,
    "Raskhan": 1628, "Bhushan": 1715, "Bihari Lal": 1664,
    "Keshavdas": 1617, "Ghananand": 1739, "Padmakar": 1833,
    "Matiram": 1718, "Dev": 1768, "Bharatendu Harishchandra": 1885,
    "Mahavir Prasad Dwivedi": 1938, "Premchand": 1936,
    "Jayshankar Prasad": 1937,
    "Subhadra Kumari Chauhan": 1948,
    "Suryakant Tripathi 'Nirala'": 1961,
    "Rahul Sankrityayan": 1963,
    "Maithili Sharan Gupt": 1964,
}

def bhaavarth_eligibility(author_name, death_year=None):
    if death_year is None:
        # Try to look up
        death_year = WHITELIST_AUTHORS.get(author_name)
    if death_year is None:
        return "FORBID_FLAG_FOR_REVIEW", f"Death year unknown for {author_name}"
    if death_year + 60 < CURRENT_YEAR:
        return "PERMIT_FULL", f"PD: died {death_year}, PD since {death_year + 61}"
    return "FORBID_USE_THEMATIC", f"In copyright until {death_year + 60}"
```

Tests in `tools/bhaavarth_gate/test_gate.py` cover:
- Boundary case: author dies Dec 31, 1965 → PD Jan 1, 2026 (current year 2026 → PERMIT)
- Sankrityayan d. 1963 → PD 2024 → PERMIT in May 2026
- Pant d. 1977 → PD 2038 → FORBID in 2026
- Living author (death_year=None) → FORBID_FLAG_FOR_REVIEW
- Unknown author → FORBID_FLAG_FOR_REVIEW

Tested in CI on every commit.
