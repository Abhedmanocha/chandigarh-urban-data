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

## master_plan_amendments_2026.csv
`status` is approved, conditional, deferred or unchanged. All rows come from newspaper reports, not the official notification.

## metadata/sector22_fit.json
How each sheet was placed and how well it matches. `row_offset_*` is the gap between rows of plots and today's buildings, measured across the row.
