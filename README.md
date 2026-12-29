# Chandigarh urban data

Public space, cycle tracks, shade, roads, land use, population and zoning for Chandigarh, for research and journalism on its streets and open land. Built from official planning documents and open map data. Every file can be traced to a source and rebuilt with the scripts here.

![Land use polygons traced from the official Existing Land Use Plan](outputs/land_use.png)

![Main roads and cycle tracks](outputs/roads_cycle.png)

![Sector 22 as zoned in 1953, over today's streets and buildings](outputs/sector22_zoning.png)

## Main findings

- **Lost public space.** 73 of 727 acres zoned as public space (10%) are now inside a school or college campus, a place of worship or another building. Sectors 35, 22 and 34 have the highest shares. Buildings alone cover about 5%, and that barely changed between 2016 and 2023.
- **Broken cycle network.** 143 of 233 km of main road has a mapped track, counting each direction separately. Sixteen breaks between two tracks add up to about 6 km. Around Phase III sectors the share is 13%, against 80% in Phase II.
- **Crashes.** Two of the four official black spots for 2023-2025 could be placed, both on Madhya Marg. Neither has a mapped track within 400 m. This does not show cause.
- **Shade and heat.** Sector 45 is the clearest case: 13% tree cover and a surface about 1.4 C hotter than the typical sector.

`web/index.html` is an interactive map of all this. Open it through a local server: `python -m http.server -d web`. Ten places to look at first are in `places_to_fix.csv`, each with what to check before publishing.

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
| `zoning_plots`, `zoning_use_zones`, `zoning_protected_trees` | 20,006 plots, 1,123 use zones and 2,151 protected trees in 31 sectors | 83 zoning sheets |
| `zoning_sheet_quality.csv` | How well each sheet fits today's streets and buildings | Zoning sheets, Overture |
| `sector17_blocks` | Building blocks in Sector 17 | Layout plan |
| `open_space_buildings` | Each public space zone: area, buildings, campuses, built share by year | Zoning, Overture, OpenStreetMap, Google |
| `cycle_gaps`, `cycle_track_by_road.csv` | Stretches of main road with no mapped track; share by road | OpenStreetMap |
| `crash_locations_reported`, `crash_totals_reported.csv` | Black spots and yearly totals as reported | The Tribune |
| `sector_scores`, `phase_comparison.csv` | Trees, greenness, heat, parks, tracks and building cover by sector and phase | Combined |
| `places_to_fix` | Ten places chosen by a fixed rule | Combined |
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

- **Public space zones are planning categories.** The old rules allowed some educational and community buildings on them. A building there is a change of use to look into, not proof of a breach.
- **A cycle gap means no track in OpenStreetMap.** Check it on the ground first.
- **Tree heights come from images mostly taken between 2009 and 2020,** so recent planting in newer sectors is missed. Heat is surface temperature at about 10:55 am, not air temperature.
- **Crash figures are from news reports, and they conflict.** One report gives 78 fatal crashes in 2024; another implies about 72.
- **Zoning sheets show the plan on the date of each drawing.** Most sit within a few metres. 10-C may be off by 20 m; 10-B, 11-C and 23-A had few streets to match. Sheets 26, 32-B, 32-C and 42-B are left out. See `metadata/zoning_review.csv`.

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
python scripts/01b_city_sources.py
python scripts/10_sector17.py
for f in metadata/zoning_config/*.json; do python scripts/zoning_sheet.py $(basename $f .json); done
python scripts/11_zoning_merge.py
python scripts/12_satellite.py          # about 1 GB read, no account needed
python scripts/13_open_space.py
python scripts/14_cycle_network.py
python scripts/15_sector_scores.py
python scripts/16_places_to_fix.py
python scripts/17_web_map.py
```

`data/raw/` is never edited. `metadata/manifest.csv` records the URL, date, size and SHA-256 of each source file. OpenStreetMap changes daily, so a rebuild will give slightly different roads.

## Sources and licences

- Code: [MIT](LICENSE).
- Roads and cycle layers contain information from [OpenStreetMap](https://www.openstreetmap.org/copyright) and [Microsoft Road Detections](https://github.com/microsoft/RoadDetections), and are available under the [Open Database Licence 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- Sector, ward and city boundaries: [India Geodata](https://github.com/yashveeeeeeer/india-geodata), [CC BY-SA 2.5 India](https://creativecommons.org/licenses/by-sa/2.5/in/).
- Building footprints: [Overture Maps](https://docs.overturemaps.org/attribution/) (OpenStreetMap, Google and Microsoft), Open Database Licence.
- Building change: [Open Buildings 2.5D Temporal](https://sites.research.google/gr/open-buildings/temporal/), Google, CC BY 4.0.
- Tree height: Meta and World Resources Institute, CC BY 4.0.
- Heat: Landsat 8 and 9, U.S. Geological Survey. Greenness: contains modified Copernicus Sentinel data 2026.
- Crashes: The Tribune, [6 January 2025](https://tribuneindia.com/news/chandigarh/fatal-crashes-up-22-last-yr-pedestrians-most-vulnerable), [22 February 2026](https://www.tribuneindia.com/news/chandigarh/one-life-lost-on-chandigarh-roads-every-4-days/) and [7 January 2017](https://www.tribuneindia.com/news/archive/features/3-years-15-spots-83-dead-347020). Facts only.
- Bhuvan NUIS roads: via India Geodata, which lists them as CC0.
- Master Plan 2031 and zoning sheets: Chandigarh Administration. The zoning sheets are marked copyright. The PDFs are linked in the manifest, not copied here. No open licence was found for these documents, so check before reusing the traced land use or Sector 22 layers commercially.

The structure (untouched raw files, a manifest, rebuild scripts, stated caveats) follows the work of [skthewimp](https://github.com/skthewimp), especially [india-road-area](https://github.com/skthewimp/india-road-area) and [bengaluru-tree-census-data](https://github.com/skthewimp/bengaluru-tree-census-data).
