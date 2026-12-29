"""Shade, heat, parks and cycling by sector, and differences between the three planning phases."""
import json, os
import geopandas as gpd, numpy as np, pandas as pd, rasterio
from rasterio.features import rasterize
from shapely.geometry import Polygon
U = 32643
s = gpd.read_file("data/derived/sectors.geojson").to_crs(U)[["sector", "phase", "area_km2", "geometry"]]
def stat(name, f, band=1):
    with rasterio.open(f"data/raw/satellite/{name}.tif") as d: a = d.read(band).astype("float32"); a[a == d.nodata] = np.nan; T, sh = d.transform, d.shape
    lab = rasterize([(g, i + 1) for i, g in enumerate(s.geometry)], sh, transform=T, dtype="int16")
    ok = ~np.isnan(a); full = np.bincount(lab.ravel(), minlength=len(s) + 1)[1:]; seen = np.bincount(lab[ok], minlength=len(s) + 1)[1:]
    assert (seen >= .98 * full).all(), f"{name} does not cover every sector"
    if f is None:
        n = np.bincount(lab[ok], minlength=len(s) + 1)[1:]; return np.bincount(lab[ok], a[ok], minlength=len(s) + 1)[1:] / np.maximum(n, 1)
    n = np.bincount(lab[ok], minlength=len(s) + 1)[1:]; return 100 * np.bincount(lab[ok], f(a[ok]).astype(float), minlength=len(s) + 1)[1:] / np.maximum(n, 1)
s["tree_cover_pct"] = stat("tree_height_1m", lambda a: a >= 3).round(1)
s["green_pct"] = stat("ndvi_2026", lambda a: a >= .4).round(1)
s["surface_temp_c"] = stat("surface_temp", None).round(1)
for y in (2016, 2023): s[f"built_{y}_pct"] = stat(f"buildings_{y}", lambda a: a > .5).round(1)
s["built_change_points"] = (s.built_2023_pct - s.built_2016_pct).round(1)
P = []
for e in json.load(open("data/raw/osm/areas.json"))["elements"]:
    t = e["tags"]; c = [(q["lon"], q["lat"]) for q in e.get("geometry", [])]
    if len(c) > 3 and c[0] == c[-1] and t.get("leisure") in ("park", "garden", "playground") and t.get("access") not in ("private", "no"): P.append(Polygon(c))
P = gpd.GeoSeries(P, crs=4326).to_crs(U).make_valid().union_all()
s["park_acres"] = (s.intersection(P).area / 4046.856).round(1); s["park_pct"] = (100 * s.intersection(P).area / s.area).round(1)
pop = pd.read_csv("data/derived/population_by_sector_official.csv", dtype={"sector": str}).drop_duplicates("sector").set_index("sector")
s["population_2001"] = s.sector.map(pop.population_2001); big = s.population_2001 >= 1000
s["park_m2_per_person_2001"] = (s.park_acres * 4046.856 / s.population_2001).where(big).round(1)
# cycle tracks on the main roads around and inside the sector
r = gpd.read_file("data/derived/roads_osm.geojson").to_crs(U); c = gpd.read_file("data/derived/cycle_infrastructure_osm.geojson").to_crs(U); t = set(c[c.kind == "track"].osm_id)
m = r[r.v_class.isin(["V1", "V2", "V3"]) & ~r.highway.str.contains("link")]; tot = []; has = []
for g in s.geometry:
    q = m[m.intersects(g.buffer(60))]; L = q.intersection(g.buffer(60)).length; tot.append(L.sum() / 1000); has.append(L[q.osm_id.isin(t)].sum() / 1000)
s["main_road_km"] = np.round(tot, 1); s["main_road_with_track_pct"] = (100 * np.array(has) / np.where(np.array(tot) > .3, tot, np.nan)).round(0)
o = pd.read_csv("data/derived/open_space_buildings.csv", dtype={"sector": str}).groupby("sector")[["area_m2", "taken_m2"]].sum()
s["zoned_open_acres"] = s.sector.map(o.area_m2 / 4046.856).round(1); s["zoned_open_taken_pct"] = s.sector.map(100 * o.taken_m2 / o.area_m2).round(1)
s.drop(columns="geometry").to_csv("data/derived/sector_scores.csv", index=False); s.to_crs(4326).to_file("data/derived/sector_scores.geojson", COORDINATE_PRECISION=6)
v = ["tree_cover_pct", "green_pct", "surface_temp_c", "park_pct", "park_m2_per_person_2001", "main_road_with_track_pct", "built_2016_pct", "built_2023_pct"]
w = s.assign(k=s.area_km2); f = w.groupby("phase").apply(lambda g: pd.Series({x: np.average(g[x].dropna(), weights=g.loc[g[x].notna(), "k"]) for x in v} | {"sectors": len(g), "park_m2_per_person_2001": g.park_acres[g.population_2001 >= 1000].sum() * 4046.856 / g.population_2001[g.population_2001 >= 1000].sum()})).round(1)
f.to_csv("data/derived/phase_comparison.csv"); print(f.T.to_string()); print(s[["sector", "phase"] + v].sort_values("surface_temp_c").to_string()); print(s[["surface_temp_c", "tree_cover_pct", "green_pct", "built_2023_pct"]].corr().round(2))
