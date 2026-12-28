"""Join every accepted zoning sheet into city-wide layers, and run the checks that need more than one sheet.

Run zoning_sheet.py for each sheet first. metadata/zoning_review.csv records the review of each sheet: only rows with
include = yes go into the city layers. Sector 22 comes from its own files (08_sector22_plots.py).
"""
import glob, json, os
import duckdb, geopandas as gpd, numpy as np, pandas as pd
from shapely import STRtree
from shapely.ops import unary_union

SQYD = 0.83612736
rev = pd.read_csv("metadata/zoning_review.csv", dtype=str, keep_default_na=False).set_index("sheet")
sec = gpd.read_file("data/derived/sectors.geojson").to_crs(32643)
key = lambda s: (int(s.split("-")[0]), s)
read = lambda p: gpd.read_file(p).to_crs(32643) if os.path.exists(p) else None
P, Z, T, Q = [], [], [], []
old = {k: read(f"data/derived/sector22_{k}.geojson") for k in ("plots", "use_zones", "protected_trees")}
for s in sorted(rev.index, key=key):
    r = rev.loc[s]
    if s.startswith("22-"):
        p, z, t = (old[k][old[k].sheet == s].copy() for k in ("plots", "use_zones", "protected_trees")); rep = {}
        C = {}
    else:
        d = f"work/zoning/{s}"
        p, z, t = (read(f"{d}/{n}.geojson") for n in ("plots", "zones", "trees"))
        rep = json.load(open(f"{d}/report.json")) if os.path.exists(f"{d}/report.json") else {}
        C = json.load(open(f"metadata/zoning_config/{s}.json")) if os.path.exists(f"metadata/zoning_config/{s}.json") else {}
    f = rep.get("fit") if isinstance(rep.get("fit"), dict) else {}
    n = 0 if p is None else len(p)
    q = dict(sheet=s, sector=s.split("-")[0], included=r.include, plots=n, numbers_skipped_in_range=len(rep.get("missing_numbers", [])),
             m_per_point=f.get("scale"), street_points_inside_plots_pct=f.get("inside"), row_offset_median_m=f.get("row_offset_median_m", rep.get("row_offset_median_m")),
             building_zones_covered_today_pct=f.get("buildings_cover_pct"), drawing_no=C.get("drawing_no"), dated=C.get("dated"), review_note=r.note)
    if n:
        geoms = p.geometry.tolist(); tr = STRtree(geoms); a, b = tr.query(geoms, predicate="intersects")
        q["overlaps_within_sheet_over_5m2"] = int(sum(geoms[i].intersection(geoms[j]).area > 5 for i, j in zip(a, b) if i < j))
        own = unary_union(sec[sec.sector.str.fullmatch(rf"{q['sector']}[A-Z]?")].geometry.tolist())
        q["plots_outside_sector"] = int((p.intersection(own).area < .5 * p.area).sum())
    Q.append(q)
    if r.include != "yes" or not n: continue
    P.append(p)
    for L, g in ((Z, z), (T, t)):
        if g is not None and len(g): L.append(g)
P = pd.concat(P, ignore_index=True); Z = pd.concat(Z, ignore_index=True); T = pd.concat(T, ignore_index=True)
geoms = P.geometry.tolist(); tr = STRtree(geoms); a, b = tr.query(geoms, predicate="intersects")
cross = [(P.sheet[i], P.sheet[j]) for i, j in zip(a, b) if i < j and P.sheet[i] != P.sheet[j] and geoms[i].intersection(geoms[j]).area > 5]
print("plots overlapping a neighbouring sheet:", pd.Series(cross).value_counts().to_dict() if cross else 0)

B = duckdb.connect().execute("select wkb from 'data/raw/overture/buildings_chandigarh.parquet'").df()
foot = gpd.GeoSeries.from_wkb([bytes(x) for x in B.wkb], crs=4326).to_crs(32643).buffer(0)
bt = STRtree(foot.values)
cover = lambda g: unary_union([foot.values[k] for k in bt.query(g, predicate="intersects")] or [g.boundary]).intersection(g).area
P["area_m2"] = P.area.round(1); P["area_sqyd"] = (P.area / SQYD).round().astype(int)
P["covered_today_pct"] = [round(100 * cover(g) / g.area) for g in geoms]
R = gpd.read_file("data/derived/roads_osm.geojson").to_crs(32643)
R = R[R.highway.isin(["primary", "secondary", "tertiary", "residential", "unclassified", "living_street", "trunk"])]
rt = STRtree(R.geometry.values); core = P.buffer(-3).tolist()
P["street_crosses_today"] = [(not g.is_empty) and sum(R.geometry.values[k].intersection(g).length for k in rt.query(g, predicate="intersects")) > 5 for g in core]
P["sector"] = P.sheet.str.split("-").str[0]
P["plot_no"] = P.plot_no.fillna("")
P["plot_id"] = P.sheet + "/" + P.plot_no
dup = P.plot_id.duplicated(keep=False)
P.loc[dup, "plot_id"] += "#" + (P[dup].groupby("plot_id").cumcount() + 1).astype(str)
P = P[["plot_id", "sector", "sheet", "plot_no", "postal_no", "use", "area_m2", "area_sqyd", "building_zone_m2", "covered_today_pct", "street_crosses_today", "geometry"]]
assert P.plot_id.is_unique and P.is_valid.all()
Z["area_m2"] = Z.area.round(); Z["area_acres"] = (Z.area / 4046.856).round(2); Z["sector"] = Z.sheet.str.split("-").str[0]
Z["name"] = Z["name"] if "name" in Z else None
Z = Z[["sector", "sheet", "use", "name", "area_m2", "area_acres", "geometry"]]
T = T[["sheet", "geometry"]]; T = T.assign(sector=T.sheet.str.split("-").str[0])[["sector", "sheet", "geometry"]]
for g, n in ((P, "zoning_plots"), (Z, "zoning_use_zones"), (T, "zoning_protected_trees")):
    g.to_crs(4326).to_file(f"data/derived/{n}.geojson", driver="GeoJSON", COORDINATE_PRECISION=7)
P.drop(columns="geometry").to_csv("data/derived/zoning_plots.csv", index=False)
Q = pd.DataFrame(Q); Q.to_csv("data/derived/zoning_sheet_quality.csv", index=False)
print(Q.drop(columns="review_note").to_string())
print(len(P), "plots;", len(Z), "zones;", len(T), "trees;", P.sheet.nunique(), "sheets;", P.sector.nunique(), "sectors")
