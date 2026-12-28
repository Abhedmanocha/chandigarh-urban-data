# What is missing, and where it might come from

| Gap | Why it matters | Next step |
|---|---|---|
| Official cycle track alignment | Published totals range from about 70 to 200 km and none come with a map | Right to Information request to the UT Engineering Department |
| Official road list with V-class and width | V3 is inferred here, and widths are estimates | Same request; the Master Plan traffic chapter has road section drawings |
| 28 scanned zoning sheets | Only titles are captured | Read by OCR or by hand |
| Zoning sheets as map layers | 119 sheets are vector drawings, most at 80 feet to an inch, so plots could be georeferenced | Start with one sub-sector, such as 22-C |
| Final Master Plan annexures (128 MB) | Sector tables here use the 2013 draft | `python scripts/01_download.py --large`, then compare |
| Amendments since 2015 | The Master Plan has been amended, and more changes have been proposed | Collect gazette notifications |
| Zoning for other sectors | The official page has sector sheets for 33 sectors | Ask the Department of Urban Planning |
| Architectural control drawings | About 250 more PDFs are listed; the index is saved in `data/raw/web` | Same method as the zoning sheets |
| Google Earth imagery | Google's terms restrict bulk extraction and tracing | Use it to check by eye; use Sentinel-2 for open imagery |
| Traffic volumes, metro proposals, crashes | In the traffic chapter as text and tables | `scripts/cmp_text.py` already repairs that chapter's garbled font |

The live site no longer serves the Master Plan chapters: the old links return a general page. The copies used here are Internet Archive captures of the original chandigarh.gov.in files, pinned in `metadata/cmp2031_captures.csv`.
