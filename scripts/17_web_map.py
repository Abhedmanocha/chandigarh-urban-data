"""Small, simplified layers for the map page in web/."""
import json, os
import geopandas as gpd, pandas as pd
U = 32643
def layer(g, cols, tol):
    g = g.to_crs(U).copy(); g["geometry"] = g.geometry.simplify(tol); g = g[~g.is_empty].to_crs(4326)
    f = json.loads(g[cols + ["geometry"]].to_json(na="null"))
    def r(c): return [round(c[0], 5), round(c[1], 5)] if isinstance(c[0], float) else [r(x) for x in c]
    return [{"p": x["properties"], "g": {"type": x["geometry"]["type"], "coordinates": r(x["geometry"]["coordinates"])}} for x in f["features"]]
rd = lambda n: gpd.read_file(f"data/derived/{n}.geojson")
s = rd("sector_scores"); r = rd("roads_osm"); c = rd("cycle_infrastructure_osm"); o = rd("open_space_buildings"); g = rd("cycle_gaps"); k = rd("crash_locations_reported"); t = rd("places_to_fix"); j = rd("traffic_junction_counts_reported")
c = c[c.kind == "track"].dissolve().explode(index_parts=False); c["x"] = 1
m = r[r.v_class.isin(["V1", "V2", "V3"])].dissolve().explode(index_parts=False); m["x"] = 1
k = k[k.source.str.contains("2026")]
D = {"sectors": layer(s, ["sector", "phase", "tree_cover_pct", "green_pct", "surface_temp_c", "park_pct", "park_m2_per_person_2001", "population_2001", "main_road_with_track_pct", "built_2016_pct", "built_2023_pct", "zoned_open_acres", "zoned_open_taken_pct"], 4),
     "roads": layer(m, [], 3), "tracks": layer(c, [], 3), "open": layer(o, ["zone_id", "sheet", "sheet_year", "area_acres", "taken_pct", "built_pct", "mapped_there_osm"], 2),
     "gaps": layer(g[g.gap_type == "break between two tracks"], ["gap_id", "road", "where", "length_m", "street_view"], 2), "crash": layer(k, ["place", "deaths", "nearest_track_m"], 0),
     "traffic": layer(j, ["junction", "roads", "peak_hour_vehicles"], 0),
     "places": layer(t, ["id", "kind", "place", "evidence", "check_first"], 0), "byroad": pd.read_csv("data/derived/cycle_track_by_road.csv").query("carriageway_km > 6 and road != '(unnamed)'")[["road", "track_pct"]].sort_values("track_pct").to_dict("records"), "phases": pd.read_csv("data/derived/phase_comparison.csv").to_dict("records")}
q = rd("walk_times_100m").to_crs(U); q["geometry"] = q.centroid; q = q.to_crs(4326)      # squares travel as centre points
D["walk"] = [[round(a.x, 5), round(a.y, 5), int(p), int(sc), int(b)] for a, p, sc, b in zip(q.geometry, q.park_min, q.school_min, q.bus_min)]
json.dump(D, open("web/data.json", "w"), separators=(",", ":"), allow_nan=False); print(os.path.getsize("web/data.json") // 1024, "KB", {a: len(b) for a, b in D.items()})
