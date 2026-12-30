# What is missing, and where it might come from

| Gap | Why it matters | Next step |
|---|---|---|
| Official cycle track alignment | Published totals range from about 70 to 200 km and none come with a map. OpenStreetMap misses tracks, most of all in Phase III; a December 2026 street survey estimates the true share | Right to Information request to the UT Engineering Department |
| Official road list with V-class and width | V3 is inferred here, and widths are estimates | Same request; the Master Plan traffic chapter has road section drawings |
| 28 scanned zoning sheets | Only titles are captured | Read by OCR or by hand |
| Exact position of zoning sheets 26, 32-B and 32-C | Placed by hand, 10 to 22 m uncertain | Ask for a georeferenced copy |
| Current plots in Sector 22 | The layer shows the 1953 layout; later splits, mergers and conversions are not in it | Estate Office records |
| Final Master Plan annexures (128 MB) | Sector tables here use the 2013 draft | `python scripts/01_download.py --large`, then compare |
| Official text of the 2026 amendments | The changes listed here come from newspaper reports | Ask the Department of Urban Planning for the notification |
| Amendments from 2015 to 2025 | Not collected | Gazette notifications |
| Zoning for the remaining sectors | No usable sheet was found for them on the official page | Ask the Department of Urban Planning |
| Architectural control drawings | About 250 more PDFs are listed; the index is saved in `data/raw/web` | Same method as the zoning sheets |
| Google Earth imagery | Google's terms restrict bulk extraction and tracing | Used to check places; findings are published, point-by-point observations are not; Sentinel-2 for open imagery |
| Traffic counts by road | Only peak-hour figures for five junctions, and 2009 capacity ratios for nine roads | Chandigarh Traffic Police and the RITES mobility study |
| Crash records with place and road user | Yearly totals and four black spots came from news reports; the police 2023 report did not download | Request the records from Chandigarh Traffic Police |
| When campuses were allotted on public space | Satellite series starts in 2016, after most were built | Estate Office allotment records |
| Shops and clinics | Too few are mapped to test walking access; the results were implausible, so they were left out | A street survey, or trade licence and clinic registers |
| Footpaths and crossings | About 80 km of footpath and 72 crossings mapped city-wide | Ground survey |
| Official bus stop list | Stops come from an unofficial timetable feed. Two shelters were confirmed in Street View | Chandigarh Transport Undertaking |
| Population by sector after 2001 | Per-person figures rest on 2001 | Census ward tables, or the next census |

The live site no longer serves the Master Plan chapters: the old links return a general page. The copies used here are Internet Archive captures of the original chandigarh.gov.in files, pinned in `metadata/cmp2031_captures.csv`.
