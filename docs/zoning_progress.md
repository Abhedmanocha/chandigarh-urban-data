# Zoning sheets: progress (28 December 2026)

Work in progress. The city-wide layers are not built yet, so do not use `metadata/zoning_config/` as finished data.

Finished: Sector 22 (all four sheets) and Sector 17 (building blocks from the layout plan, `data/derived/sector17_blocks.geojson`).

| Stage | Sheets |
|---|---|
| Placement reviewed and accepted; plot edges, site names or zones still being completed | 2, 3, 4, 5, 7 (sub-sector 7-C only), 8-A, 8-C, 9-A to 9-D, 10-A to 10-D, 15-D, 16-A, 16-D, 18-A to 18-D, 20-A, 20-D, 23-A, 27-A, 27-B, 27-D, 28-A, 28-D, 30-A, 32-A, 32-D, 33-B, 33-D, 36-A to 36-D, 38-A, 38-B |
| Read and placed; looks right on a first look, details not reviewed | 35-D, 37-A, 37-B, 37-D, 39-C, 39-D |
| Started, not reviewed | 11-A to 11-D, 15-A to 15-C, 19-A, 19-B, 19-D, 21-A to 21-D, 23-D, 26, 29-A to 29-C, 32-B, 32-C, 33-A, 33-C, 34-C, 34-D, 35-A to 35-C, 38-C, 38-D, 40-A, 40-B, 40-D, 42-B, 46-A, 46-B |

Known points
- 22-D read again with the new tool: same 104 plots, but plot areas come out 8% smaller and centres about 3.7 m away from the published layer. The scale of 22-D must be settled from the printed dimensions. 22-B and 22-C agree within 0.5 m.
- Scale differs between sheets and must be checked against printed dimensions (36-B, 16-D, 35-D and the 37 sheets were off the usual value).
- North arrows on 10-A, 16-A and 18-D disagree with the road and junction labels.
- 10-B, 10-C and 23-A have too few streets for an automatic fit; they rest on printed road points and road spacing.

Next: finish the open sheets, fill `metadata/zoning_review.csv` (columns sheet, include, note), run `scripts/11_zoning_merge.py` (written, not yet run), update README, data dictionary and manifest, then the interactive map and findings.
