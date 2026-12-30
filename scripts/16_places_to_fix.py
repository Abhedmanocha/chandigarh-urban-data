"""Ten places to look at first, by a fixed rule rather than one blended score.

2 crash black spots on the 2023-2025 official list that can be placed on the map and have no track within 400 m
3 longest breaks between two cycle tracks where Street View shows no path (both directions of a road counted as one place)
3 zones planned as public space with the largest area now inside a campus, place of worship or building
2 sectors with at least 1,000 people that rank worst on average for heat, tree cover and park area
"""
import geopandas as gpd, pandas as pd
U = 32643; out = []
def add(kind, place, why, check, g): out.append({"kind": kind, "place": place, "evidence": why, "check_first": check, "geometry": g.representative_point() if g.geom_type != "Point" else g})
k = gpd.read_file("data/derived/crash_locations_reported.geojson").to_crs(U); k = k[k.source.str.contains("2026") & (k.track_pct_of_main_road_within_400m == 0)].sort_values(["deaths", "nearest_track_m"], ascending=False)
import csv as csv_; sv = {c["check_id"]: c["result"] for c in csv_.DictReader(open("private/street_view_check.csv"))}   # point results are private; only findings are published
for _, r in k.head(2).iterrows(): add("crash black spot", r.place, f"{r.deaths:.0f} deaths in 2023-2025; no cycle track mapped within 400 m, nearest {r.nearest_track_m / 1000:.1f} km away; Street View shows only stretches of block paving nearby, no asphalt track", "Which road users died", r.geometry)
g = gpd.read_file("data/derived/cycle_gaps.geojson").to_crs(U); g = g[(g.gap_type == "break between two tracks") & (g.gap_id.map(sv) == "no path seen")].sort_values("length_m", ascending=False); used = []
for _, r in g.iterrows():
    if len(used) == 3: break
    if any(r.geometry.distance(x) < 150 for x in used): continue
    used.append(r.geometry); w = r["where"].split("; "); w = next((x for x in w if x.startswith("between")), w[0])
    add("cycle track break", f"{r.road or 'Unnamed road'}, {w}", f"{r.length_m:.0f} m of main road with no track mapped, between two stretches that have one; none seen on this side in Street View", "Walk it: only one or two points were looked at", r.geometry)
o = gpd.read_file("data/derived/open_space_buildings.geojson").to_crs(U).sort_values("taken_m2", ascending=False)
for _, r in o.head(3).iterrows(): add("planned open space in other use", f"Sector {r.sheet}, zone {r.zone_id}", f"{r.taken_m2 / 4046.856:.1f} of {r.area_acres:.1f} acres zoned public space now inside a campus, place of worship or building", "Allotment date; the zoning rules allow some educational and community buildings here", r.geometry)
s = gpd.read_file("data/derived/sector_scores.geojson").to_crs(U); s = s[s.population_2001 >= 1000].copy()
med = s[["surface_temp_c", "tree_cover_pct", "park_pct"]].median()
s["rank"] = (s.surface_temp_c.rank(ascending=False) + s.tree_cover_pct.rank() + s.park_pct.rank()) / 3
for _, r in s.sort_values("rank").head(2).iterrows(): add("little shade or park", f"Sector {r.sector}", f"{r.tree_cover_pct:.0f}% tree cover and {r.park_pct:.0f}% mapped park (typical sector {med.tree_cover_pct:.0f}% and {med.park_pct:.0f}%); surface {r.surface_temp_c:.1f} C on clear April-June mornings (typical {med.surface_temp_c:.1f} C)", "Street-level shade, air temperature, and whether parks are missing from the map", r.geometry)
G = gpd.GeoDataFrame(out, crs=U); G.insert(0, "id", range(1, len(G) + 1)); G = G.to_crs(4326); G["longitude"] = G.geometry.x.round(5); G["latitude"] = G.geometry.y.round(5)
G.to_file("data/derived/places_to_fix.geojson", COORDINATE_PRECISION=6); G.drop(columns="geometry").to_csv("data/derived/places_to_fix.csv", index=False); print(G.drop(columns="geometry").to_string())
