"""Add Microsoft's width estimates to OSM roads, then build one table per sector."""
import json
from pathlib import Path
import geopandas as gpd, numpy as np, pandas as pd
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
OUT, UTM = ROOT / "data/derived", 32643
ms = gpd.GeoDataFrame([{"w": float(j["properties"]["WidthMeters"]), "geometry": shape(j["geometry"])} for j in
                       map(json.loads, open(ROOT / "data/raw/microsoft-roads/roads.geojsonl"))], crs=4326).to_crs(UTM)
r = gpd.read_file(OUT / "roads_osm.geojson").to_crs(UTM)
r = r.drop(columns=[c for c in ("est_width_m", "est_width_coverage") if c in r])


def pieces(g, step=20):
    """Points every 20 m with the local bearing, so crossing roads are not matched."""
    out = []
    for i, geom in zip(g.index, g.geometry):
        for part in getattr(geom, "geoms", [geom]):
            n = max(int(part.length // step), 1)
            for d in (np.arange(n) + 0.5) * part.length / n:
                a, b = part.interpolate(max(d - 3, 0)), part.interpolate(min(d + 3, part.length))
                out.append((i, part.interpolate(d), np.degrees(np.arctan2(b.y - a.y, b.x - a.x)) % 180))
    return gpd.GeoDataFrame({"i": [o[0] for o in out], "brg": [o[2] for o in out]}, geometry=[o[1] for o in out], crs=UTM)


p, m = pieces(r), pieces(ms)
m["w"] = ms.w.loc[m.i].values
j = gpd.sjoin(p, m[["brg", "w", "geometry"]].set_geometry(m.buffer(15)), predicate="within", rsuffix="ms")
turn = (j.brg_left - j.brg_ms).abs()
j = j[np.minimum(turn, 180 - turn) < 20]
per_point = j.groupby(level=0).w.median()
p["w"] = per_point
r["est_width_m"] = p.groupby("i").w.median().round(1)
r["est_width_coverage"] = p.groupby("i").w.apply(lambda s: s.notna().mean()).round(2)
r.loc[r.est_width_coverage < 0.5, "est_width_m"] = np.nan
r.to_crs(4326).to_file(OUT / "roads_osm.geojson", driver="GeoJSON", COORDINATE_PRECISION=6)
r.drop(columns="geometry").to_csv(OUT / "roads_osm.csv", index=False)
q = r[r.est_width_m.notna()]
print(q.groupby(q.v_class.fillna(q.road_group)).est_width_m.describe()[["count", "25%", "50%", "75%"]])
have = r[r.road_group.isin(["arterial", "collector", "local"])]
print("share of street length with a width:", round(have[have.est_width_m.notna()].length_m.sum() / have.length_m.sum(), 2))

# --- one row per sector
s = gpd.read_file(OUT / "sectors.geojson").to_crs(UTM)
c = gpd.read_file(OUT / "cycle_infrastructure_osm.geojson").to_crs(UTM)
c = c[c.kind.isin(["track", "lane"])]
near = gpd.overlay(c[["kind", "geometry"]], s.set_geometry(s.buffer(50))[["sector", "geometry"]], keep_geom_type=True)
km = near.assign(km=near.length / 1000).pivot_table(index="sector", columns="kind", values="km", aggfunc="sum", fill_value=0)
s["cycle_track_km_within_50m"] = s.sector.map(km["track"]).fillna(0).round(2)
s["cycle_lane_km_within_50m"] = s.sector.map(km["lane"]).fillna(0).round(2)
lu = pd.read_csv(OUT / "land_use_by_sector_official.csv").drop(columns=["phase", "unexplained_acres"])
lu.columns = ["sector"] + ["official_" + x.removesuffix("_acres") + "_acres" for x in lu.columns[1:]]
pop = pd.read_csv(OUT / "population_by_sector_official.csv").drop(columns="area_acres")
z = pd.read_csv(OUT / "zoning_sheets.csv", dtype={"sector": "string"})
z = z[z.kind == "sector"].groupby("sector").size().rename("zoning_sheets")
s = s.merge(lu, how="left").merge(pop, how="left").merge(z, how="left", left_on="sector", right_index=True)
s["zoning_sheets"] = s.zoning_sheets.fillna(0).astype(int)
s.drop(columns="geometry").to_csv(OUT / "sector_profile.csv", index=False)
d = s.area_acres / s.official_total_acres - 1
print("GIS vs official sector area: median %.1f%%, within 10%%: %d of %d" % (d.median() * 100, (d.abs() < .1).sum(), d.notna().sum()))
print(s.assign(d=d.round(2))[d.abs() >= .1][["sector", "area_acres", "official_total_acres", "d"]].to_string())
