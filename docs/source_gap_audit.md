# What is missing, and where it might come from

| Gap | Why it matters | Next step |
|---|---|---|
| Official cycle track alignment | Published totals range from about 70 to 200 km and none come with a map | Right to Information request to the UT Engineering Department |
| Official road list with V-class and width | V3 is inferred here, and widths are estimates | Same request; the Master Plan traffic chapter has road section drawings |
| 28 scanned zoning sheets | Only titles are captured | Read by OCR or by hand |
| Zoning sheets as map layers, other sectors | Sector 22 is done. Most other sheets are also vector drawings | `scripts/sheet22.py` needs new map frames, colours and size limits for each sheet |
| Current plots in Sector 22 | The layer shows the 1953 layout; later splits, mergers and conversions are not in it | Estate Office records |
| Final Master Plan annexures (128 MB) | Sector tables here use the 2013 draft | `python scripts/01_download.py --large`, then compare |
| Official text of the 2026 amendments | The changes listed here come from newspaper reports | Ask the Department of Urban Planning for the notification |
| Amendments from 2015 to 2025 | Not collected | Gazette notifications |
| Zoning for other sectors | The official page has sector sheets for 33 sectors | Ask the Department of Urban Planning |
| Architectural control drawings | About 250 more PDFs are listed; the index is saved in `data/raw/web` | Same method as the zoning sheets |
| Google Earth imagery | Google's terms restrict bulk extraction and tracing | Use it to check by eye; use Sentinel-2 for open imagery |
| Traffic volumes, metro proposals, crashes | In the traffic chapter as text and tables | `scripts/cmp_text.py` already repairs that chapter's garbled font |

The live site no longer serves the Master Plan chapters: the old links return a general page. The copies used here are Internet Archive captures of the original chandigarh.gov.in files, pinned in `metadata/cmp2031_captures.csv`.
