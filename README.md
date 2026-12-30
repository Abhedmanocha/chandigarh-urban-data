# Chandigarh urban data

Public space, cycle tracks, shade, crashes, land use and zoning for Chandigarh, for research and journalism on its streets and open land. Built from official planning documents, satellite images and open map data. Every file can be traced to a source and rebuilt with the scripts here.

**[Open the interactive map](https://abhedmanocha.github.io/chandigarh-urban-data/)**

**In short:** a tenth of the land zoned as public space is now inside a campus, temple or other building. About three quarters of main road length has a cycle track or similar path beside it, but it stops and starts: seven breaks show no path in Street View. The newest sectors have the fewest tall trees. Four in ten people killed on the roads in 2025 were walking.

None of this has been checked on the ground yet. The cycle breaks, the ten places and 283 points on main roads were looked at in Google Street View and Google Earth in December 2026. Only the findings are published here, not the point-by-point observations. Each section says what to verify before publishing.

## What the data shows

### 1. A tenth of the planned public space is in other use

![Map of zoned public space, with zones that are at least 20% in other use in dark green, and the ten sectors with the highest share](outputs/lost_public_space.png)

- 75 of 750 acres zoned as public space now fall inside a school or college campus, a place of worship or another building.
- Sector 35 has the highest share (34%), then Sectors 22 (31%), 34 (27%) and 19 (24%).
- The largest single case is in Sector 35-D: 9.8 acres of a 14.8 acre green.
- Little of it is recent. Buildings alone cover about 5% of this land, and yearly satellite estimates stay near 4% from 2016 to 2023.

*Before publishing:* find out when the land was allotted. The old zoning rules allowed some educational and community buildings on public space, so this is change of use, not proof of a breach.

### 2. Cycle tracks stop and start again

![Map of cycle tracks with the breaks marked, and mapped track share for each main road](outputs/cycle_breaks.png)

- OpenStreetMap shows 16 breaks between two tracks, about 6 km in all. Street View shows no path on seven of them (2.6 km), a path on part of three (2.0 km) and a path on three (1.1 km). Three are unclear.
- The longest with no path seen are on Pashchim Marg by Sector 25 (about 700 m) and on Chandi Path between Sectors 29 and 30 (about 660 m).
- A second, blind look agreed: at none of the seven did a new view show a path.

![Mapped track share against the street survey estimate, for the city and three groups of sectors](outputs/cycle_survey.png)

- **About 77% of main road length has a track or similar path beside it** (likely range 73 to 80%), counting each direction separately. OpenStreetMap shows 62%.
- On stretches where the map shows no track, a path is there about half the time.
- The gap between old and new sectors is much smaller than the map suggests: about 68% around Sectors 48 to 63 (60 to 85%) and 88% around Sectors 31 to 47 (80 to 90%). The ranges overlap slightly, so do not lead with it.
- Madhya Marg stands out: no path at any of the 12 points on its unmapped stretches, about 2.7 km.

**How the survey was done:** 283 points, about 250 m apart, on every main road stretch with no mapped track. AI agents scored the left roadside in Google Street View without knowing the map's answer or each other's; 29 points were unclear and are left out. As tests, a path was seen at 25 of 30 points where the map shows one, and 30 of 32 repeat looks agreed. So the estimate is more likely low than high. "Path" includes 10 points with block paving set back from the road. The ranges cover sampling only.

*Before publishing:* walk the break. Only one to three points were looked at on each, some photos date from 2022, and a photo cannot show whether a path is officially a cycle track.

### 3. The newest sectors have the fewest tall trees

![Tree cover and park share for Phases I, II and III](outputs/phases.png)

- Tree cover is 15% in Phase III and 27% in Phase I. Some of that gap is age, because the tree images are mostly from 2009 to 2020.

**Correction, 29 December 2026:** this section used to say that Phase III has cycle track on 13% of its main roads, against 80% in Phase II. That is withdrawn: most of the difference was in the map, not the city. See section 2 for the survey figures.

### 4. Shade is uneven, and Sector 45 stands out

![Maps of tree cover and surface temperature by sector](outputs/shade_heat.png)

- Sector 45 has 13% tree cover, under 1% mapped park and a surface of 41.3 °C, about 1.4 °C hotter than the typical sector.
- Sectors with more trees tend to be cooler (correlation -0.62). That is a pattern across sectors, not proof of cause.
- Heat differs by only half a degree between phases, but by several degrees between single sectors.

*Before publishing:* this is ground surface temperature at about 10:55 am, not air temperature.

### 5. Pedestrians are four in ten road deaths

![Road deaths from 2021 to 2025 and peak-hour vehicles at five junctions](outputs/crashes_traffic.png)

- In 2025, 35 of the 86 people killed were walking: [41%, against about 20% nationally](https://www.tribuneindia.com/news/chandigarh/accident-deaths-chandigarh-roads-second-safest-pedestrian-toll-a-concern/).
- [Deaths fell](https://www.tribuneindia.com/news/chandigarh/460-dead-39-lakh-challans-issued-on-ut-roads-in-over-5-yrs/) from 96 in 2021 to 67 in 2023, then rose to 86 in 2025. Another 53 people died between 1 January and 16 August 2026.
- Two of the [five busiest junctions counted](https://www.tribuneindia.com/news/chandigarh/5-chandigarh-intersections-take-maximum-traffic-load-413144), Tribune Chowk and Transport Chowk, are on Purv Marg.
- Two of four official black spots could be placed: Kalagram and Housing Board on Madhya Marg, five deaths each in 2023 to 2025. Neither has a mapped track within 400 m, and Street View shows only stretches of block paving nearby. This does not show cause.

### 6. Taller buildings are proposed where the city is thinnest

![Building heights today against the proposed limit, and possible extra sewage against spare treatment capacity](outputs/height_changes.png)

- In September 2026 the city approved taller, denser housing on vacant Phase III land: up to 30 m, with 2.5 times the floor space. It is **not in force yet** and [awaits the Union Home Ministry](https://www.tribuneindia.com/news/chandigarh/looking-back-at-2026-year-of-freehold-cheer-ramsar-glory-infrastructural-blues-for-city-beautiful).
- 90% of built land in Phase III is under about 13 m today. Sectors 1 to 30 do not change.
- Phase III already has the fewest tall trees and the least mapped park.
- If all the named housing land filled at 250 people per acre, the extra sewage would slightly exceed today's spare treatment capacity. This is a what-if sum, not a forecast.

*Before publishing:* read [the full note](docs/master_plan_changes.md), and check whether the ministry has notified the changes.

### 7. Parks and schools are close to home, buses less so

![Map of walking minutes to the nearest bus stop, with the share of homes near a park, school and bus stop](outputs/walkability.png)

- 97% of homes are within a 10 minute walk of a park and 98% of a school. For 94% and 96%, there is one inside their own sector, so no main road to cross. On this test, the original sector plan still works.
- 91% are within 10 minutes of a bus stop, but only 29% within 5. At a slower pace (3.6 km/h) the 10 minute share falls to 69%.
- Bus access is weakest in Sectors 48 (29%) and 49 (47%). The other Phase III sectors reach 93%.
- Close is not the same as enough: 92% of homes in Sector 45 are near a park, yet the sector has about 0.2 sq m of it per person (2001 census).

*Before publishing:* some gaps are in the map, not the city. Homes in Sectors 25, 52 and 55 look far from a park in OpenStreetMap, but the Master Plan map shows open space nearby. This also measures distance, not the quality of the walk. OpenStreetMap maps only about 80 km of footpath, so footpaths, crossings, gates and shade are not judged. The bus stops come from an unofficial build of CTU's timetable; two stops at the edge of Sectors 48 and 49 were confirmed in Street View, and no shelter was seen on the road between them, though those photos are from 2022.

**In progress:** until 13 January 2027 a [scheduled job](.github/workflows/bus-counts.yml) counts live buses at each stop, to compare with the timetable. Only counts are kept, on the `bus-counts` branch: no bus positions or number plates. Live bus data: CTU, via [reclaim.city](https://maps.reclaim.city/tricity/).

### 8. Ten places to look at first

![Map of ten places chosen by a fixed rule](outputs/ten_places.png)

[`places_to_fix.csv`](data/derived/places_to_fix.csv) gives the evidence for each place and what to check.

### Behind it: the zoning sheets, read plot by plot

![Plots and use zones in 33 sectors](outputs/zoning.png)

The administration publishes its zoning as separate drawings. Here 85 of them are turned into one map layer: 20,478 plots and 1,165 use zones in 33 sectors.

### Interactive map

**[Open the map](https://abhedmanocha.github.io/chandigarh-urban-data/)**. It has five views: [lost public space](https://abhedmanocha.github.io/chandigarh-urban-data/#open), [the cycle network](https://abhedmanocha.github.io/chandigarh-urban-data/#cycle), [shade and heat](https://abhedmanocha.github.io/chandigarh-urban-data/#shade), [the ten-minute walk](https://abhedmanocha.github.io/chandigarh-urban-data/#walk) and [the ten places](https://abhedmanocha.github.io/chandigarh-urban-data/#ten-places). To run it on your own computer, use `python -m http.server -d web`.

### Sector map for your own article

[Boundaries, data and pop-up text](outputs/datawrapper/README.md) for an interactive map in Datawrapper, which can be embedded in Substack and most news sites.

### More maps

- [Existing land use, traced from the Master Plan](outputs/land_use.png)
- [Main roads and cycle tracks](outputs/roads_cycle.png)
- [Sector 22 as zoned in 1953, over today's streets](outputs/sector22_zoning.png)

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
| `zoning_plots`, `zoning_use_zones`, `zoning_protected_trees` | 20,478 plots, 1,165 use zones and 2,151 protected trees in 33 sectors | 85 zoning sheets |
| `zoning_sheet_quality.csv` | How well each sheet fits today's streets and buildings | Zoning sheets, Overture |
| `sector17_blocks` | Building blocks in Sector 17 | Layout plan |
| `open_space_buildings` | Each public space zone: area, buildings, campuses, built share by year | Zoning, Overture, OpenStreetMap, Google |
| `cycle_track_survey.csv` | Estimated share of main road with a track, city and phases | Street survey, OpenStreetMap |
| `cycle_gaps`, `cycle_track_by_road.csv` | Stretches of main road with no mapped track; share by road | OpenStreetMap |
| `crash_locations_reported`, `crash_totals_reported.csv` | Black spots, and yearly crashes, deaths and injuries, 2021 to August 2026 | Chandigarh Traffic Police and road ministry, via The Tribune |
| `traffic_junction_counts_reported` | Peak-hour vehicles at five junctions | RITES, via The Tribune |
| `road_volume_capacity_2009.csv` | How full nine main roads were | Master Plan 2031, traffic chapter |
| `sector_scores`, `phase_comparison.csv` | Trees, greenness, heat, parks, tracks and building cover by sector and phase | Combined |
| `places_to_fix` | Ten places chosen by a fixed rule | Combined |
| `sector22_plots` | 1,455 plots in Sector 22 with plot and postal numbers, area and 1953 limits | Zoning sheets 22-A to 22-D |
| `sector22_use_zones`, `sector22_protected_trees` | Commercial, public building and public space zones, and protected trees | Zoning sheets 22-A to 22-D |
| `master_plan_amendments_2026.csv` | Changes to the Master Plan approved in September 2026, not yet in force | The Tribune |
| `building_heights_by_sector.csv` | Estimated building heights in 2023 | Google Open Buildings |
| `growth_scenario_2026.csv` | What-if people and sewage on the named housing land | Calculated from news reports and a tribunal filing |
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
- **Changes to the Master Plan were approved in September 2026 but are not in force yet.** Land use tables and the land use map here show the plan without them. Sector 22 is not affected. See [docs/master_plan_changes.md](docs/master_plan_changes.md).
- **Sector 22 plots show the 1953 zoning, not today's plots, use or building rules.** They are not a legal survey. Rows of houses sit within about 1 to 1.5 m of today's buildings at the median, measured across the row. Position along a row is less certain, by up to about 8 m on sheet 22-C.
- **Public space zones are planning categories.** The old rules allowed some educational and community buildings on them. A building there is a change of use to look into, not proof of a breach.
- **A cycle gap means no track in OpenStreetMap,** which misses many. Do not compare track shares between sectors, phases or roads.
- **Tree heights come from images mostly taken between 2009 and 2020,** so recent planting in newer sectors is missed. Heat is surface temperature at about 10:55 am, not air temperature.
- **Crash and traffic figures are from news reports of official data.** The 2024 total was first reported as 81 deaths, then settled at 75. The 2024 pedestrian and cyclist counts date from the earlier figure. Junction counts were published in 2022 with no survey date.
- **Zoning sheets show the plan on the date of each drawing.** Most sit within a few metres. 10-C may be off by 20 m; 10-B, 11-C and 23-A had few streets to match. Sheets 26, 32-B and 32-C were placed by hand from road junctions and printed dimensions, so allow 10 to 22 m. See `metadata/zoning_review.csv`.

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
python scripts/14b_traffic_and_crashes.py
python scripts/15_sector_scores.py
python scripts/16_places_to_fix.py
python scripts/22_walk_sources.py
python scripts/23_walkability.py
python scripts/24_walk_chart.py
python scripts/17_web_map.py
python scripts/18_readme_charts.py
python scripts/19_height_changes.py
python scripts/20_social_cards.py
```

`data/raw/` is never edited. `metadata/manifest.csv` records the URL, date, size and SHA-256 of each source file. OpenStreetMap changes daily, so a rebuild will give slightly different roads.

## Sources and licences

- Code: [MIT](LICENSE).
- Roads and cycle layers contain information from [OpenStreetMap](https://www.openstreetmap.org/copyright) and [Microsoft Road Detections](https://github.com/microsoft/RoadDetections), and are available under the [Open Database Licence 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- Sector, ward and city boundaries: [India Geodata](https://github.com/yashveeeeeeer/india-geodata), [CC BY-SA 2.5 India](https://creativecommons.org/licenses/by-sa/2.5/in/).
- Building footprints: [Overture Maps](https://docs.overturemaps.org/attribution/) (OpenStreetMap, Google and Microsoft), Open Database Licence.
- Building change: [Open Buildings 2.5D Temporal](https://sites.research.google/gr/open-buildings/temporal/), Google, CC BY 4.0.
- Tree height: Meta and World Resources Institute, CC BY 4.0.
- Bus stops and timetable: CTU's published timetables, built into an [unofficial feed by reclaim.city](https://github.com/reclaimchennai/India_GTFS). No licence is stated, so the feed itself is not copied here.
- Schools and other places: [Overture Maps](https://overturemaps.org) places and OpenStreetMap.
- Heat: Landsat 8 and 9, U.S. Geological Survey. Greenness: contains modified Copernicus Sentinel data 2026.
- Traffic counts and crashes: The Tribune, [17 July 2022](https://www.tribuneindia.com/news/chandigarh/5-chandigarh-intersections-take-maximum-traffic-load-413144), [22 June 2024](https://www.tribuneindia.com/news/chandigarh/road-crash-count-in-chandigarh-dips-by-over-20-632935), [30 August 2026](https://www.tribuneindia.com/news/chandigarh/460-dead-39-lakh-challans-issued-on-ut-roads-in-over-5-yrs/), [13 December 2026](https://www.tribuneindia.com/news/chandigarh/accident-deaths-chandigarh-roads-second-safest-pedestrian-toll-a-concern/), [6 January 2025](https://tribuneindia.com/news/chandigarh/fatal-crashes-up-22-last-yr-pedestrians-most-vulnerable), [22 February 2026](https://www.tribuneindia.com/news/chandigarh/one-life-lost-on-chandigarh-roads-every-4-days/) and [7 January 2017](https://www.tribuneindia.com/news/archive/features/3-years-15-spots-83-dead-347020). Facts only.
- Bhuvan NUIS roads: via India Geodata, which lists them as CC0.
- Master Plan 2031 and zoning sheets: Chandigarh Administration. The zoning sheets are marked copyright. The PDFs are linked in the manifest, not copied here. No open licence was found for these documents, so check before reusing the traced land use or Sector 22 layers commercially.

The structure (untouched raw files, a manifest, rebuild scripts, stated caveats) follows the work of [skthewimp](https://github.com/skthewimp), especially [india-road-area](https://github.com/skthewimp/india-road-area) and [bengaluru-tree-census-data](https://github.com/skthewimp/bengaluru-tree-census-data).
