# Chandigarh urban data

Roads, cycle tracks, sectors, land use, population and zoning for Chandigarh, built from official planning documents and open map data. Every file can be traced to a source and rebuilt with the scripts here.

![Land use polygons traced from the official Existing Land Use Plan](outputs/land_use.png)

![Main roads and cycle tracks](outputs/roads_cycle.png)

![Sector 22 as zoned in 1953, over today's streets and buildings](outputs/sector22_zoning.png)

## What is here

All files are in `data/derived/`. Map layers are GeoJSON in WGS84, most with a CSV copy of the attributes. Columns are explained in [docs/data_dictionary.md](docs/data_dictionary.md).

| File | Contents | Source |
|---|---|---|
| `sector_profile.csv` | One row per sector: area, street length, cycle tracks, official land use, population | Combined |
| `sectors` | 63 sector and locality polygons with phase, ward and zone | India Geodata |
| `land_use_map_existing` | Land use polygons in 11 classes | Traced from the Master Plan's Existing Land Use Plan |
| `land_use_by_sector_official.csv` | Acres of each use in 62 sectors and areas | Master Plan annexures, 2013 draft |
| `land_use_existing_official.csv` | Existing use by phase and periphery | Master Plan 2031, chapter 13 |
| `land_use_proposed_pockets.csv` | Proposed use in the 17 periphery pockets | Master Plan 2031, Table VII |
| `population_by_sector_official.csv` | 2001 population and 2031 holding capacity | Master Plan annexures, 2013 draft |
| `zoning_sheets.csv` | 147 zoning sheets: date, drawing number, coverage, floor area ratio, height | Department of Urban Planning |
| `sector22_plots` | 1,455 plots in Sector 22 with plot and postal numbers, area and 1953 limits | Zoning sheets 22-A to 22-D |
| `sector22_use_zones`, `sector22_protected_trees` | Commercial, public building and public space zones, and protected trees | Zoning sheets 22-A to 22-D |
| `master_plan_amendments_2026.csv` | Changes to the Master Plan approved in September 2026 | The Tribune |
| `roads_osm` | Every road and path, with class, V-class and estimated width | OpenStreetMap, Microsoft |
| `cycle_infrastructure_osm` | Cycle tracks and lanes, one row per side of road | OpenStreetMap |
| `roads_bhuvan_nuis` | Older official road centrelines | Bhuvan NUIS (ISRO) |

## Things to know before using it

- **Cycle tracks: 158 km here, but published figures disagree.** The [Tribune reports](https://www.tribuneindia.com/news/chandigarh/chandigarh-administration-mc-to-spend-202-cr-on-repair-recarpeting-of-roads-cycle-tracks/) 114.4 km under the Engineering Department, and other reports say about 200 km. This is what OpenStreetMap volunteers have mapped, counting each side of a road separately. It says nothing about condition.
- **Road length counts each carriageway.** A divided road is two lines, so the 1,545 km of streets here cannot be compared directly with official road length.
- **V2 roads are named in the Master Plan. V3 roads are inferred** from arterials that run along sector edges. V4 to V8 are not classified.
- **Widths are estimates from satellite images.** The narrowest value is about 7 metres, so narrow streets are overstated. 83% of street length has a width.
- **The land use map is a plan, not a survey.** It is undated, and shows some areas, such as IT Park Phase III, as already developed. Alignment is good inside the sector grid (90% of road points fall within 37 m of a mapped road). Near the city's outer edge it can be off by 100 m or more.
- **Zoning values were read by script.** A blank means not found, not that no rule applies. 28 sheets are scans and have only a title. Check the linked sheet before relying on any value.
- **Sector tables come from the September 2013 draft.** Phase totals are identical to the final plan, but individual rows have not been compared with the final annexures.
- **The Master Plan was amended in September 2026.** Land use tables and the land use map here show the plan before that. Sector 22 is not affected. See [docs/master_plan_changes.md](docs/master_plan_changes.md).
- **Sector 22 plots show the 1953 zoning, not today's plots, use or building rules.** They are not a legal survey. Rows of houses sit within about 1 to 1.5 m of today's buildings at the median, measured across the row. Position along a row is less certain, by up to about 8 m on sheet 22-C.

What is missing is listed in [docs/source_gap_audit.md](docs/source_gap_audit.md).

## How it was checked

- All 62 sector rows add up to their printed totals, and every column matches the printed phase totals.
- All 17 pocket rows and column totals match the plan.
- Sector areas measured from the map differ from official areas by a median of 0.2%. 46 of 57 are within 10%; the rest are mostly at the city's edge.
- Areas traced from the land use map, against the plan's tables: forest 1,900 acres against 2,114, residential 10,118 against 10,672, industrial and IT 1,619 against 1,326 (or 1,610 with the proposed IT park).
- Sector 22 plots: the plot count on each sheet matches its printed numbering, apart from the slips listed in the data dictionary. The sheets were fitted to streets only. Building footprints, kept out of the fit, cover 70 to 90% of the zones where houses were allowed.

## Rebuilding

Needs Python 3.13, `curl` and `unzip`. The first step downloads about 2.2 GB.

```sh
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python scripts/01_download.py            # add --large for the 128 MB final annexures
python scripts/02_roads.py
python scripts/03_zoning.py
python scripts/04_landuse_map.py
python scripts/05_official_tables.py
python scripts/06_widths_and_sectors.py
python scripts/07_maps.py
python scripts/08_sector22_plots.py
python scripts/09_sector22_map.py
```

`data/raw/` is never edited. `metadata/manifest.csv` records the URL, date, size and SHA-256 of each source file. OpenStreetMap changes daily, so a rebuild will give slightly different roads.

## Sources and licences

- Code: [MIT](LICENSE).
- Roads and cycle layers contain information from [OpenStreetMap](https://www.openstreetmap.org/copyright) and [Microsoft Road Detections](https://github.com/microsoft/RoadDetections), and are available under the [Open Database Licence 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- Sector, ward and city boundaries: [India Geodata](https://github.com/yashveeeeeeer/india-geodata), [CC BY-SA 2.5 India](https://creativecommons.org/licenses/by-sa/2.5/in/).
- Building footprints around Sector 22: [Overture Maps](https://docs.overturemaps.org/attribution/) (OpenStreetMap, Google and Microsoft), Open Database Licence.
- Bhuvan NUIS roads: via India Geodata, which lists them as CC0.
- Master Plan 2031 and zoning sheets: Chandigarh Administration. The zoning sheets are marked copyright. The PDFs are linked in the manifest, not copied here. No open licence was found for these documents, so check before reusing the traced land use or Sector 22 layers commercially.

The structure (untouched raw files, a manifest, rebuild scripts, stated caveats) follows the work of [skthewimp](https://github.com/skthewimp), especially [india-road-area](https://github.com/skthewimp/india-road-area) and [bengaluru-tree-census-data](https://github.com/skthewimp/bengaluru-tree-census-data).
