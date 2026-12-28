"""How much land zoned as public space has a building on it today?

Every public-space zone is shrunk by 5 m first, so that a small error in placing a sheet does not
count a neighbour's wall as a building on the open space. Footprints show ground cover only: not
height, use, ownership or whether something was allowed. The 1950s sheets let "public space" hold some
educational, community and public buildings.
"""
import json, os
import duckdb, geopandas as gpd, numpy as np, pandas as pd
from shapely.geometry import Point
U = 32643; INSET = 5
z = gpd.read_file("data/derived/zoning_use_zones.geojson").to_crs(U)
rev = pd.read_csv("metadata/zoning_review.csv").set_index("sheet")
p = z[z.use == "public space"].copy().reset_index(drop=True)
p["geometry"] = p.geometry.make_valid()
# neighbouring sheets can both draw the same green: keep it once
keep = []; done = None
for i in p.area.sort_values(ascending=False).index:
    g = p.geometry[i]; g = g if done is None else g.difference(done); p.loc[i, "geometry"] = g
    done = p.geometry[i] if done is None else done.union(p.geometry[i])
# where the same sheet draws private plots or another use over the green, leave that part out
other = z[z.use != "public space"][["sheet", "geometry"]]; pl = gpd.read_file("data/derived/zoning_plots.geojson").to_crs(U)[["sheet", "geometry"]]
cut = pd.concat([other, pl]); cut["geometry"] = cut.geometry.make_valid(); cut = cut.dissolve("sheet").geometry
p["geometry"] = [g.difference(cut[s]) if s in cut.index else g for g, s in zip(p.geometry, p.sheet)]
p["area_m2"] = p.area; p = p[p.area_m2 > 150].reset_index(drop=True); p["zone_id"] = [f"{s}-OS{n+1:02d}" for s, n in zip(p.sheet, p.groupby("sheet").cumcount())]
m = p.to_crs(4326).total_bounds
b = duckdb.connect().execute(f"select wkb from 'data/raw/overture/buildings_chandigarh.parquet' where x between {m[0]-.003} and {m[2]+.003} and y between {m[1]-.003} and {m[3]+.003}").df()
B = gpd.GeoDataFrame(geometry=gpd.GeoSeries.from_wkb([bytes(w) for w in b.wkb], crs=4326).to_crs(U)); B["geometry"] = B.geometry.make_valid()
inner = p[["zone_id"]].set_geometry(p.buffer(-INSET), crs=U); inner = inner[~inner.is_empty]
p["inner_m2"] = p.zone_id.map(inner.set_index("zone_id").area).fillna(0)
o = gpd.overlay(B.reset_index(names="b"), inner, how="intersection", keep_geom_type=True); o["a"] = o.area; o = o[o.a > 15]
u = o.dissolve("zone_id"); p["building_m2"] = p.zone_id.map(u.area).fillna(0); p["buildings"] = p.zone_id.map(o.groupby("zone_id").b.nunique()).fillna(0).astype(int)
p["largest_building_m2"] = p.zone_id.map(o.groupby("zone_id").a.max()).fillna(0)
p["built_pct"] = (100 * p.building_m2 / p.inner_m2.where(p.inner_m2 > 0)).round(1)
# campuses and parks as outlined in OpenStreetMap: a fenced campus takes more land than its buildings
from shapely.geometry import Polygon
rows = []
for e in json.load(open("data/raw/osm/areas.json"))["elements"]:
    t = e["tags"]; k = t.get("amenity") or t.get("leisure") or t.get("landuse"); c = [(q["lon"], q["lat"]) for q in e.get("geometry", [])]
    if len(c) > 3 and c[0] == c[-1]: rows.append(("campus" if k in ("school", "college", "university", "education", "kindergarten") else "worship" if k in ("place_of_worship", "religious") else "park" if k in ("park", "garden", "playground", "pitch", "recreation_ground", "grass", "forest") else None, Polygon(c)))
OA = gpd.GeoDataFrame(rows, columns=["k", "geometry"], crs=4326).to_crs(U).dropna(subset="k"); OA["geometry"] = OA.geometry.make_valid(); OA = OA.dissolve("k").geometry
for k in ("campus", "worship", "park"): p[f"{k}_osm_pct"] = (100 * p.area_m2.rdiv(p.intersection(OA[k]).area)).round(1)
bz = u.geometry; p["taken_m2"] = [round((bz[i].union(g.intersection(OA["campus"].union(OA["worship"]))) if i in bz.index else g.intersection(OA["campus"].union(OA["worship"]))).area) for i, g in zip(p.zone_id, p.geometry)]
p["taken_pct"] = (100 * p.taken_m2 / p.area_m2).round(1)
# what OpenStreetMap says is there
R = []
for e in json.load(open("data/raw/osm/places.json"))["elements"]:
    t = e["tags"]; k = t.get("amenity") or t.get("office") and "office" or t.get("building") if t.get("building") not in (None, "yes") or t.get("amenity") or t.get("office") else t.get("tourism") or t.get("man_made") or t.get("power")
    if (k or t.get("name")) and t.get("leisure") not in ("park", "garden", "pitch", "playground") and "highway" not in t and k not in ("parking", "bench", "waste_basket", "drinking_water", "parking_space", "shelter", "bicycle_rental"):
        c = e.get("center", e); R.append((k or "building", t.get("name", ""), Point(c["lon"], c["lat"])))
R = gpd.GeoDataFrame(R, columns=["kind", "nm", "geometry"], crs=4326).to_crs(U)
j = gpd.sjoin(R, p[["zone_id", "geometry"]], predicate="within")
p["mapped_there_osm"] = p.zone_id.map(j.assign(x=j.nm.where(j.nm != "", j.kind)).groupby("zone_id").x.agg(lambda s: "; ".join(sorted(set(s))[:6]))).fillna("")
# building change, Open Buildings 2.5D Temporal (4 m cells), if fetched
if all(os.path.exists(f"data/raw/satellite/buildings_{y}.tif") for y in range(2016, 2024)):
    import rasterio
    from rasterio.features import rasterize
    A = {}
    for y in range(2016, 2024):
        with rasterio.open(f"data/raw/satellite/buildings_{y}.tif") as s: A[y] = np.where(s.read(1) < 0, 0, s.read(1)); T, SH = s.transform, s.shape
    big = inner[inner.area > 300]; lab = rasterize([(g, i + 1) for i, g in enumerate(big.geometry)], SH, transform=T, dtype="int32")
    cnt = np.bincount(lab.ravel(), minlength=len(big) + 1)[1:]
    for y in A: p[f"built_{y}_pct"] = p.zone_id.map(dict(zip(big.zone_id, np.round(100 * np.bincount(lab.ravel(), (A[y] > .5).ravel(), minlength=len(big) + 1)[1:] / np.maximum(cnt, 1), 1))))
q = pd.read_csv("data/derived/zoning_sheet_quality.csv").set_index("sheet"); p["sheet_year"] = p.sheet.map(q.dated.astype(str).str[:4]).replace("nan", "")
for c in ("area_m2", "inner_m2", "building_m2", "largest_building_m2"): p[c] = p[c].round(0)
p["area_acres"] = (p.area_m2 / 4046.856).round(2); p["sector"] = p.sector.astype(str)
p = p.sort_values("taken_m2", ascending=False); front = ["zone_id", "sector", "sheet", "sheet_year", "name", "area_acres", "area_m2"]
p = p[front + [c for c in p if c not in front + ["use", "geometry"]] + ["geometry"]]
p.to_crs(4326).to_file("data/derived/open_space_buildings.geojson", COORDINATE_PRECISION=6); p.drop(columns="geometry").to_csv("data/derived/open_space_buildings.csv", index=False)
print(len(p), "zones", round(p.area_acres.sum()), "acres; inner", round(p.inner_m2.sum() / 4046.856), "acres; buildings", round(p.building_m2.sum() / 4046.856, 1), "acres; zones >10% built:", (p.built_pct > 10).sum())
print(p.drop(columns=["geometry", "name", "area_m2", "inner_m2"]).head(32).to_string())
print("campus or worship outline, or a building:", round(p.taken_m2.sum() / 4046.856), "acres of", round(p.area_m2.sum() / 4046.856))
s = p.groupby("sector")[["area_m2", "inner_m2", "building_m2", "taken_m2"]].sum(); s["pct"] = 100 * s.building_m2 / s.inner_m2; s["taken_pct"] = 100 * s.taken_m2 / s.area_m2; print(s.sort_values("pct", ascending=False).round(1).head(12))
