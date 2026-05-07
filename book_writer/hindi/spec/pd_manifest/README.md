# Hindi PD Author Manifest

Full registry in `_shared/pd_manifest/pd_authors.json`.

## Filter for Hindi authors

```bash
jq '.hindi.authors[]' ../../_shared/pd_manifest/pd_authors.json
```

## Hindi PD asymmetry advantage

~50–55% of NCERT Hindi chapters across Cl 5–10 use authors who are PD as of
May 2026. This is the Hindi pipeline's structural advantage.

## Notable Hindi authors in PD (May 2026)

### Bhakti era (all PD long ago)
- Kabir (~1518), Tulsidas (~1623), Surdas (~1583), Mira (~1547), Raidas (~1520),
  Lalleshwari (~1392), Raskhan (~1628)

### Riti era (all PD)
- Bihari (1664), Bhushan (1715), Keshavdas (1617), Ghananand (1739),
  Padmakar (1833), Matiram (1717), Dev (1767)

### Adhunik kaal — Bharatendu yug
- Bharatendu Harishchandra (d. 1885 → PD long ago)
- Mahavir Prasad Dwivedi (d. 1938 → PD India 1998)

### Adhunik kaal — Dwivedi yug + early modern
- Maithili Sharan Gupt (d. 1964 → **PD India January 2025** — newly PD)
- Subramania Bharati (d. 1921 → PD long ago)

### Chhayavaad
- Jaishankar Prasad (d. 1937 → PD India 1997)
- Suryakant Tripathi 'Nirala' (d. 1961 → **PD India 2022** — recently PD)
- Sumitranandan Pant (d. 1977 → PD India 2037 — STILL IN COPYRIGHT)
- Mahadevi Verma (d. 1987 → PD India 2047 — STILL IN COPYRIGHT)

### Realist prose
- Munshi Premchand (d. 1936 → PD India 1996) — Cl 6/7/8 Malhar; PRIMARY pilot
- Subhadra Kumari Chauhan (d. 1948 → PD India 2008)
- Yashpal (d. 1976 → PD India 2036 — STILL IN COPYRIGHT)
- Bhagwati Charan Verma (d. 1981 → PD India 2041)
- Phanishwar Nath 'Renu' (d. 1977 → PD India 2037)

### Other prose
- Rahul Sankrityayan (d. 1963 → **PD India 2024** — recently PD)
- Hazari Prasad Dwivedi (d. 1979 → PD India 2039)

### Special: Translation works
- Jawaharlal Nehru *Bharat ki Khoj* — Nehru d. 1964 → English original PD India
  January 2025. Hindi translator status varies by edition. Verify before treating
  the Hindi as PD.

## STILL IN COPYRIGHT (must use IN_COPYRIGHT mode + substitute analysis)

- Harivansh Rai Bachchan (d. 2003 → PD 2063)
- Ramdhari Singh Dinkar (d. 1974 → PD 2034)
- Mahadevi Verma (d. 1987 → PD 2047)
- Sumitranandan Pant (d. 1977 → PD 2037)
- Agyeya / S.H. Vatsyayan (d. 1987 → PD 2047)
- Nagarjun (d. 1998 → PD 2058)
- Kunwar Narayan, Raghuvir Sahay, Trilochan, Shamsher, Bhavani Prasad Mishra
- All NCERT-commissioned modern verse (commissioned post-1995)
- All living authors

## Approved source domains for Hindi

- hindisamay.com (government-backed PD-only)
- kavitakosh.org (Hindi Samay-affiliated; bhakti + chhayavaad + later)
- archive.org (DLI explicit-PD only)

## NEVER source from

- ncert.nic.in
- ePathshala
- Modern critical editions (e.g., Hans Kumar Tiwari's annotated Premchand)
- Post-1965 Hindi translations of foreign works

See `hindi/tools/pd_sourcer/fetch.py` for fetcher.
