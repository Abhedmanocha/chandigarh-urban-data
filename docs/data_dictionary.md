# Data dictionary

Lengths are measured in UTM zone 43N. One acre is 4,046.86 square metres.

## roads_osm
| Column | Meaning |
|---|---|
| `osm_id` | OpenStreetMap way. Not unique if clipping split a way |
| `highway`, `name`, `ref`, `lanes`, `surface`, `cycleway:*` and similar | OpenStreetMap tags, unchanged except two street name spellings |
| `road_group` | arterial, collector, local, service, pedestrian, cycleway or construction |
| `v_class`, `v_class_basis` | V2 if the Master Plan names it, V3 if inferred, otherwise blank |
| `sector` | Sector containing the midpoint. Blank for most roads between sectors |
| `length_m` | Length inside the Union Territory |
| `est_width_m` | Median Microsoft width estimate within 15 m, running in the same direction |
| `est_width_coverage` | Share of the road with a matching estimate. Below 0.5 the width is left blank |

## cycle_infrastructure_osm
`kind` is `track` (separated), `lane` (painted) or `shared_lane`. `side` is left, right or separate way. Geometry is the road's centreline unless `side` is separate way.

## sector_profile.csv
| Column | Meaning |
|---|---|
| `area_km2`, `area_acres` | Measured from the polygon |
| `street_km` | Arterial, collector and local streets inside the polygon, counted per carriageway |
| `cycle_track_km_within_50m` | Tracks inside or within 50 m. A track between two sectors counts for both, so do not add these up |
| `official_*_acres` | From the Master Plan annexures. Sectors 26 and 26E are combined there, so both are blank here |
| `population_2001`, `holding_capacity_2031` | From the same annexures |
| `zoning_sheets` | Number of official sector zoning sheets |

## zoning_sheets.csv
| Column | Meaning |
|---|---|
| `kind` | sector, single site, retail outlet or technology park |
| `text_layer` | `digital` was read by script. `scan` needs reading by hand |
| `original_date` | Date of the original drawing. Blank when only the 2006-07 redrawing date was found |
| `site_area_m2` | Converted from square yards where needed |
| `ground_coverage_pct`, `far`, `max_height_m` | Single sites only. `1.5/1.75` means a later note on the sheet gives a second value |
| `coverage_slabs_pct` | Sector sheets: allowed coverage for the first 250, next 250 and remaining square yards. Order may vary |

## land_use_map_existing
`land_use` follows the plan's legend. Defence land is drawn in the same colour as public and semi-public, so it falls in that class. Text and street outlines were filled from the surrounding colour.

## sector22_plots
One row per plot drawn on the zoning sheets of February 1953 (redrawn by computer in 2006-07).
| Column | Meaning |
|---|---|
| `plot_id`, `sheet`, `plot_no` | Sheet and plot number as printed. Not unique for the slips below |
| `postal_no` | House number on its street, as printed. Blank for 149 plots, mostly where a dimension covers it |
| `area_m2`, `area_sqyd` | Measured from the drawing after placing it on the map; expect errors of a few per cent |
| `building_zone_m2` | Part of the plot where the house could stand, inside the front and rear setbacks |
| `max_coverage_1953_m2` | 50% of the first 250 square yards plus 33% of the next 250, as the sheets state |
| `max_height_1953_ft`, `max_storeys_1953` | 35 feet and two storeys, excluding a barsati or mumty. Later rules may differ |
| `special_area` | Sheet 22-B only: inside the red outline, where an architectural control sheet applies |
| `building_today_pct_of_zone` | Share of the building zone under a footprint today. A low value can also mean the footprint is missing |
| `crosses_through_road_today` | The plot lies on a through road in OpenStreetMap |

Slips on the sheets themselves: 22-B prints 404 and 512 twice and leaves out 405, 455 and 515. 22-C prints 387 twice and leaves out 386, and draws no line between 214 and 215, so they are one row here.

Plots 43 to 50 on sheet 22-A fall where there are no buildings today, beside the Sector 16-17-22-23 roundabout, and a road crosses two of them. They may never have been built, or were taken for the road; the sheets do not say.

## sector22_use_zones
`use` follows the sheet's hatching: ruled lines are commercial, a grid is a public building, dots are public space. `permitted_1953` gives the sheet's wording. Edges come from the hatching, so they can be 1 to 5 m short. `overlap_removed_m2` is area dropped because another sheet or a plot already covered it. The commercial zones include the parking and forecourts around the shops, so their 28.5 acres is more than the 17.46 acres in the Master Plan annexures. Government housing in the north of the sector is not zoned on these sheets.

## sector22_protected_trees
Outlines of trees or groups of trees marked as protected in 1953. Trees near the join of two sheets can appear twice. This does not show which trees survive.

## building_heights_by_sector.csv
From satellite estimates on a 4 m grid, June 2023. Weighted by built area, not by number of buildings.

## growth_scenario_2026.csv
Arithmetic, not a forecast: acres x 250 people x sewage per person (232 million litres a day over 13 lakh people).

## master_plan_amendments_2026.csv
`legal_status` says whether the change is in force. `status` is approved, conditional, deferred or unchanged. All rows come from newspaper reports, not the official notification.

## metadata/sector22_fit.json
How each sheet was placed and how well it matches. `row_offset_*` is the gap between rows of plots and today's buildings, measured across the row.

## zoning_plots, zoning_use_zones, zoning_protected_trees
Same meaning as the Sector 22 layers, for all sheets. `covered_today_pct` is the share of the plot's building zone under a footprint today. `street_crosses_today` marks plots a mapped street runs through. `use` on zones can also be institutional, reserved, recreational, government construction or group housing; `name` is a site name where the sheet prints one.

## zoning_sheet_quality.csv
`m_per_point` is the drawing scale, `street_points_inside_plots_pct` the share of street points that fall inside plots (lower is better), `row_offset_median_m` the gap between plot rows and today's buildings. `numbers_skipped_in_range` counts plot numbers absent between the lowest and highest on a sheet; many sheets skip numbers on purpose.

## open_space_buildings
| Column | Meaning |
|---|---|
| `area_m2` | Zone area after removing private plots and other uses drawn over it |
| `inner_m2`, `building_m2`, `built_pct` | The zone shrunk by 5 m, the building footprint in it, and the share |
| `campus_osm_pct`, `worship_osm_pct`, `park_osm_pct` | Share of the zone inside such an outline in OpenStreetMap |
| `taken_m2`, `taken_pct` | Inside a campus or worship outline, or a building |
| `built_2016_pct` to `built_2023_pct` | Share of 4 m cells scored above 0.5 for building presence. Noisy for small zones: do not read a single year |
| `mapped_there_osm` | Names or types of places mapped in the zone |

## cycle_track_survey.csv
Results of the December 2026 street survey. Point-by-point observations are not published.

| Column | Meaning |
|---|---|
| `main_road_km`, `mapped_track_km`, `no_track_mapped_km` | Carriageway length, by what OpenStreetMap shows. The rest has a painted lane mapped |
| `points`, `points_scored` | Survey points on stretches with no mapped track; scored leaves out unclear ones |
| `path_seen_pct`, `path_seen_low`, `path_seen_high` | Length-weighted share of scored points with an asphalt, concrete or block-paved path set back from the road, with a 95% range from resampling whole road stretches |
| `asphalt_only_pct` | The same without block paving |
| `mapped_share_pct` | Mapped track as a share of main road |
| `estimated_share_pct`, `estimated_low`, `estimated_high` | Mapped track plus the surveyed share of the unmapped length. Mapped tracks are taken as they are |

Phases use main roads within 60 m of their sectors, so a border road can count twice.

## cycle_gaps
`gap_type` is a break between two tracks, a track that ends, or no track on either side. Each direction of a divided road is a separate row. `where` names the nearest sectors.

## crash_locations_reported, crash_totals_reported.csv
Copied from news reports of official data. Blank coordinates mean the place could not be located with confidence. In the totals, `period` marks 2026 as a part year. `pedestrian_deaths` and `cyclist_deaths` come from other reports, named in `road_user_source`. The 2024 ones were counted when the year stood at 81 deaths, later settled at 75, so do not divide one by the other.

## traffic_junction_counts_reported
`peak_hour_vehicles` is as printed; the report gives no survey date. Kisan Bhawan Chowk has no coordinates because the two roads named in the report do not meet on the map.

## road_volume_capacity_2009.csv
Traffic volume divided by road capacity, from a 2009 study quoted in the Master Plan. 1 means full. Two roads are only described as above 1.

## sector_scores
`tree_cover_pct` is land under trees 3 m or taller. `green_pct` is land with a vegetation index of 0.4 or more in October-November 2026. `surface_temp_c` is the median of 24 clear April-June days, 2023-2026. `park_m2_per_person_2001` uses 2001 population and is blank below 1,000 people. `main_road_with_track_pct` covers main roads within 60 m of the sector. It is a minimum, and not safe for comparing sectors or phases: see `cycle_track_survey.csv`.

## walkability_by_sector and walk_times_100m
Homes are buildings of 20 sq m or more on land the Master Plan map shows as residential, weighted by estimated floor area. Walks follow OpenStreetMap streets and paths at 4.8 km/h (10 minutes is 800 m); `slow` uses 3.6 km/h (600 m). `same_sector` counts only places reached without leaving the sector. `frequent_bus` is a stop with four or more buses an hour, all routes together, between 8 and 10 am. Parks are 1 acre or more and count as reached at any point within 25 m of a street, so a wall or locked gate would make the walk longer. Private streets are assumed open to walkers. Areas with fewer than 50 home buildings are left out of the table.

In `walk_times_100m`, each 100 m square holds the median walk in minutes for the homes in it; 99 means none was reached.
