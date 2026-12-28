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
