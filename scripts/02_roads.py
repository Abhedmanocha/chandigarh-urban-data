"""Roads, cycle infrastructure and sector layers, clipped to the Union Territory."""
import glob, json, re
from pathlib import Path
import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data/raw", ROOT / "data/derived"
OUT.mkdir(exist_ok=True)
UTM = 32643  # metres; lengths below are measured in UTM zone 43N

ut = gpd.read_file(RAW / "boundaries/Chandigarh_Boundary.geojson").to_crs(UTM)

# --- sectors
s = gpd.read_file(RAW / "boundaries/Chandigarh_Sectors.geojson").to_crs(UTM)
s = s.rename(columns={"Sector_nam": "sector", "Ward_name": "ward", "Zone_name": "zone"})[["sector", "ward", "zone", "geometry"]]
s["area_km2"] = (s.area / 1e6).round(4)
s["area_acres"] = (s.area / 4046.8564224).round(1)
num = s.sector.str.extract(r"^(\d+)")[0].astype(float)
# Master Plan section 13.2: Phase I is Sectors 1-30, II is 31-47, III is 48-56 plus 61 and 63.
s["phase"] = pd.cut(num, [0, 30, 47, 70], labels=["I", "II", "III"]).astype(object)

# --- OSM roads
ways = {}
for f in sorted(glob.glob(str(RAW / "osm/highways-*.json"))):
    for e in json.load(open(f))["elements"]:
        ways[e["id"]] = e  # a way crossing two tiles is returned twice
KEEP = ["highway", "name", "ref", "oneway", "lanes", "width", "surface", "maxspeed", "bridge", "tunnel", "lit",
        "sidewalk", "bicycle", "foot", "cycleway", "cycleway:left", "cycleway:right", "cycleway:both"]
rows = []
for e in ways.values():
    if len(e["geometry"]) > 1:
        rows.append({"osm_id": e["id"], **{k: e["tags"].get(k) for k in KEEP},
                     "geometry": LineString([(p["lon"], p["lat"]) for p in e["geometry"]])})
r = gpd.GeoDataFrame(rows, crs=4326).to_crs(UTM)
r = r[~r.highway.isin(["bus_stop"])]
r = gpd.clip(r, ut.geometry.union_all(), keep_geom_type=True)

GROUP = {**dict.fromkeys(["trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link"], "arterial"),
         **dict.fromkeys(["tertiary", "tertiary_link", "unclassified"], "collector"),
         **dict.fromkeys(["residential", "living_street"], "local"), "service": "service", "track": "service",
         **dict.fromkeys(["footway", "path", "pedestrian", "steps", "bridleway"], "pedestrian"),
         "cycleway": "cycleway", "construction": "construction"}
r = r[r.length > 1].reset_index(drop=True)  # slivers left by clipping
r["road_group"] = r.highway.map(GROUP).fillna("other")
r["name"] = r.name.replace({"Himalya Marg": "Himalaya Marg", "Parv Marg": "Purv Marg"})

# The Master Plan names six V2s (12.3); its land use map labels Udyog Path and Vikas Marg V2 too. V3 is inferred, not published:
# an arterial that is not a V2 and has most of its length within 60 m of a sector edge.
V2 = {"Madhya Marg", "Dakshin Marg", "Jan Marg", "Himalaya Marg", "Uttar Marg", "Purv Marg", "Udyog Path", "Vikas Marg"}
edges = s.boundary.union_all().buffer(60)
near = r.geometry.intersection(edges).length / r.length
r["v_class"], r["v_class_basis"] = None, None
v3 = (r.road_group == "arterial") & (near > 0.6)
r.loc[v3, ["v_class", "v_class_basis"]] = ["V3", "inferred: arterial on sector edge"]
r.loc[r.name.isin(V2), ["v_class", "v_class_basis"]] = ["V2", "named V2 in Master Plan 2031"]
r["length_m"] = r.length.round(1)
mid = gpd.GeoDataFrame(geometry=r.geometry.interpolate(0.5, normalized=True), crs=UTM)
j = gpd.sjoin(mid, s[["sector", "geometry"]], how="left", predicate="within")
r["sector"] = j[~j.index.duplicated()]["sector"]


# --- cycle infrastructure: one row per side of road that has it
def cycle_rows(x):
    if x.highway == "cycleway":
        yield "separate way", "track"
        return
    left, right, both, any_ = x["cycleway:left"], x["cycleway:right"], x["cycleway:both"], x["cycleway"]
    for side, v in (("left", left or both or any_), ("right", right or both or any_)):
        if v in ("track", "lane", "shared_lane"):
            yield side, v


c = [{"osm_id": x.osm_id, "road_name": x["name"], "on_highway": x.highway, "side": side, "kind": kind,
      "sector": x.sector, "v_class": x.v_class, "length_m": x.length_m, "geometry": x.geometry}
     for _, x in r.iterrows() for side, kind in cycle_rows(x)]
c = gpd.GeoDataFrame(c, crs=UTM)

# --- Bhuvan NUIS roads, an official but older layer
b = gpd.read_parquet(RAW / "bhuvan-nuis/roads.parquet").to_crs(UTM)[["id", "Class", "Name_1", "geometry"]]
b = gpd.clip(b, ut.geometry.union_all(), keep_geom_type=True).rename(columns={"Class": "surface_class", "Name_1": "source_name"})
b["length_m"] = b.length.round(1)


def save(g, name):
    g = g.to_crs(4326)
    g.to_file(OUT / f"{name}.geojson", driver="GeoJSON", COORDINATE_PRECISION=6)
    g.drop(columns="geometry").to_csv(OUT / f"{name}.csv", index=False)


save(r, "roads_osm"); save(c, "cycle_infrastructure_osm"); save(b, "roads_bhuvan_nuis")

# --- sector summary
motor = r[r.road_group.isin(["arterial", "collector", "local"])]
inside = gpd.overlay(motor[["road_group", "geometry"]], s[["sector", "geometry"]], keep_geom_type=True)
s["street_km"] = s.sector.map(inside.length.groupby(inside.sector).sum() / 1000).round(2)
s["street_km_per_km2"] = (s.street_km / s.area_km2).round(1)
save(s, "sectors")

print(r.groupby("road_group").length_m.sum().div(1000).round(1))
print(r.groupby(["v_class"]).length_m.sum().div(1000).round(1))
print(c.groupby(["kind", "side"]).length_m.sum().div(1000).round(1))
print("streets excl. service km", round(motor.length.sum() / 1000, 1), "| NUIS km", round(b.length_m.sum() / 1000, 1))
