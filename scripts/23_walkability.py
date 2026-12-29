"""How many homes are within a 10 minute walk of a park, a school and a bus stop?

Walks follow OpenStreetMap streets and paths. A second run cuts every street at the sector edge, so it
counts only what can be reached without crossing a main road. Run from the repo root after script 22.

Shops and clinics were tried and left out: too few are mapped (no clinic near any home in Sector 48, for example).
"""
import collections, glob, json, zipfile
import geopandas as gpd, numpy as np, pandas as pd, rasterio, shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

UTM, WALK, SNAP, STEP = 32643, 800, 100, 20      # metres; 800 m is 10 minutes at 4.8 km/h
ACRE = 4046.856
sec = gpd.read_file("data/derived/sector_scores.geojson").to_crs(UTM)[["sector", "phase", "population_2001", "geometry"]]

# --- walking network, cut into short pieces -------------------------------------------------------------
lines, seen = [], set()
for f in sorted(glob.glob("data/raw/osm/highways-*.json")):
    for e in json.load(open(f))["elements"]:
        t = e.get("tags", {})
        if e["type"] != "way" or e["id"] in seen or len(e.get("geometry", [])) < 2:
            continue
        seen.add(e["id"])
        if t["highway"] in ("construction", "bus_stop", "motorway", "proposed") or t.get("foot") == "no":
            continue
        lines.append((e["nodes"], [(p["lon"], p["lat"]) for p in e["geometry"]]))
flat = np.array([p for _, g in lines for p in g])
pt = gpd.GeoSeries(gpd.points_from_xy(flat[:, 0], flat[:, 1]), crs=4326).to_crs(UTM)
flat = np.c_[pt.x, pt.y]
nid, xy, A, B, D, k = {}, [], [], [], [], 0
def node(key, p):
    if key not in nid:
        nid[key] = len(xy); xy.append(p)
    return nid[key]
for ids, g in lines:
    P = flat[k:k + len(g)]; k += len(g)
    for i in range(len(g) - 1):
        L = float(np.hypot(*(P[i + 1] - P[i]))); n = max(1, int(np.ceil(L / STEP))); prev = node(ids[i], P[i])
        for j in range(1, n + 1):
            cur = node(ids[i + 1], P[i + 1]) if j == n else node((ids[i], ids[i + 1], i, j), P[i] + (P[i + 1] - P[i]) * j / n)
            A.append(prev); B.append(cur); D.append(max(L / n, .01)); prev = cur
xy = np.array(xy); A, B, D = map(np.array, (A, B, D)); N = len(xy)
ns = gpd.GeoDataFrame(geometry=gpd.points_from_xy(xy[:, 0], xy[:, 1]), crs=UTM).sjoin(sec[["sector", "geometry"]], how="left", predicate="within")
nsec = ns[~ns.index.duplicated()].sector.fillna("").to_numpy()
def graph(keep):                                     # one edge per pair, or repeated ways would add up
    e = pd.DataFrame({"a": np.minimum(A, B)[keep], "b": np.maximum(A, B)[keep], "d": D[keep]}).groupby(["a", "b"], as_index=False).d.min()
    return coo_matrix((e.d, (e.a, e.b)), shape=(N, N)).tocsr()
full = graph(np.ones(len(A), bool)); cut = graph((nsec[A] == nsec[B]) & (nsec[A] != ""))
lab = connected_components(full, directed=False)[1]; main = lab == np.bincount(lab).argmax()     # skip stray paths joined to nothing
far = xy.copy(); far[~main] = 1e9
tree = cKDTree(far)

# --- homes: buildings on land the Master Plan map shows as residential, weighted by floor area -----------
b = pd.read_parquet("data/raw/overture/buildings_chandigarh.parquet")
h = gpd.GeoDataFrame(geometry=shapely.from_wkb(b.wkb), crs=4326).to_crs(UTM); h["area"] = h.area
h["geometry"] = h.representative_point()
lu = gpd.read_file("data/derived/land_use_map_existing.geojson").to_crs(UTM)
h = h.sjoin(lu.loc[lu.land_use == "residential", ["geometry"]], predicate="within").drop(columns="index_right")
h = h[~h.index.duplicated()].sjoin(sec, predicate="within").drop(columns="index_right"); h = h[~h.index.duplicated() & (h["area"] >= 20)]
with rasterio.open("data/raw/satellite/buildings_2023.tif") as r:
    q = h.to_crs(r.crs).geometry; v = np.array([s for s in r.sample(zip(q.x, q.y))], float)
HB = 1 if v.shape[1] > 1 else 0
h["height"] = np.clip(np.nan_to_num(v[:, HB]), 3, 30)
h["w"] = h["area"] * np.maximum(1, np.round(h.height / 3.2))
P = np.c_[h.geometry.x, h.geometry.y]

# --- destinations ----------------------------------------------------------------------------------------
osm = json.load(open("data/raw/osm/walk_destinations.json"))["elements"]
def geom(e):
    if e["type"] == "node": return shapely.Point(e["lon"], e["lat"])
    if "geometry" in e:
        c = [(p["lon"], p["lat"]) for p in e["geometry"]]
        return shapely.Polygon(c) if len(c) > 3 and c[0] == c[-1] else shapely.LineString(c) if len(c) > 1 else None
    b = e.get("bounds"); return shapely.box(b["minlon"], b["minlat"], b["maxlon"], b["maxlat"]).centroid if b else None
def from_osm(test, els=osm):
    return gpd.GeoSeries([g for e in els if test(e.get("tags", {})) and (g := geom(e)) is not None], crs=4326).to_crs(UTM)
ov = pd.read_parquet("data/raw/overture/places_chandigarh.parquet"); ov = ov[ov.confidence >= .7]
def from_ov(kinds):
    d = ov[ov.detail.isin(kinds)]; return gpd.GeoSeries(gpd.points_from_xy(d.x, d.y), crs=4326).to_crs(UTM)
parks = from_osm(lambda t: t.get("leisure") in ("park", "garden", "playground") and t.get("access") not in ("private", "no", "customers"),
                 json.load(open("data/raw/osm/areas.json"))["elements"])
parks = parks[parks.area >= ACRE].buffer(0)
z = zipfile.ZipFile("data/raw/gtfs/bus.zip"); G = lambda n: pd.read_csv(z.open(n + ".txt"), dtype=str)
st, tm = G("stops"), G("stop_times").merge(G("trips")[["trip_id", "route_id"]])
hr = tm.departure_time.str[:2].astype(int); peak = tm[hr.isin([8, 9])].groupby("stop_id").size() / 2
plan_open = lu[lu.land_use == "organised open space"].geometry.explode(); plan_open = plan_open[plan_open.area >= ACRE].buffer(0)
stops = gpd.GeoSeries(gpd.points_from_xy(st.stop_lon.astype(float), st.stop_lat.astype(float)), crs=4326).to_crs(UTM)
served = st.stop_id.isin(tm.stop_id).to_numpy(); per_hour = st.stop_id.map(peak).fillna(0).to_numpy()
SCH = ["school", "high_school", "elementary_school", "middle_school", "private_school", "public_school"]
school_osm = from_osm(lambda t: t.get("amenity") == "school")
dest = {"park": parks, "open": pd.concat([parks, plan_open]), "school": pd.concat([school_osm, from_ov(SCH)]),
        "bus": stops[served], "frequent_bus": stops[per_hour >= 4]}

def sources(gs, same_sector):
    """Street points beside each place. Polygons can be entered from any street within 25 m of their edge."""
    out = set(); gd = gpd.GeoDataFrame(geometry=gpd.GeoSeries(gs.values, crs=UTM)); c = gd.copy(); c["geometry"] = c.representative_point()
    where = c.sjoin(sec[["sector", "geometry"]], how="left", predicate="within"); where = where[~where.index.duplicated()].sector.fillna("")
    for g, s in zip(gd.geometry, where):
        if g.geom_type == "Point":
            d, i = tree.query([g.x, g.y], k=40); i = i[d <= SNAP]
            if same_sector: i = i[nsec[i] == s]
            out.update(i[:1])
        else:
            x0, y0, x1, y1 = g.bounds; i = np.array(tree.query_ball_point([(x0 + x1) / 2, (y0 + y1) / 2], np.hypot(x1 - x0, y1 - y0) / 2 + 30), int)
            if len(i): i = i[shapely.dwithin(g, shapely.points(xy[i]), 25)]
            if same_sector and len(i): i = i[nsec[i] == s]
            if len(i): out.update(i)
            else:
                d, j = tree.query([g.centroid.x, g.centroid.y]); out.update([j] if d <= SNAP * 2 and not (same_sector and nsec[j] != s) else [])
    return np.array(sorted(out), int)

def reach(gr, src):
    return dijkstra(gr, directed=False, indices=src, min_only=True, limit=6000)

dd, near = tree.query(P, k=12)                       # nearest street point, preferring the home's own sector
own = nsec[near] == h.sector.to_numpy()[:, None]; pick = np.where(own.any(1), own.argmax(1), 0); r_ = np.arange(len(h))
hn, hd = near[r_, pick], dd[r_, pick]
for name, gs in dest.items():
    h[name + "_m"] = np.minimum(reach(full, sources(gs, False))[hn] + hd, 9999)
    if name not in ("bus", "frequent_bus"):
        h[name + "_own_m"] = np.minimum(reach(cut, sources(gs, True))[hn] + hd, 9999)
h["school_osm_m"] = np.minimum(reach(full, sources(school_osm, False))[hn] + hd, 9999)
h["park_straight_m"] = shapely.STRtree(parks.values).query_nearest(h.geometry.values, return_distance=True, all_matches=False)[1]

def share(col, metres=WALK, d=h):
    return round(100 * d.w[d[col] <= metres].sum() / d.w.sum(), 1)

if __name__ == "__main__":
    print(len(h), "home buildings;", {k: len(v) for k, v in dest.items()})
    cols = {"park_10min_pct": ("park_m", 800), "school_10min_pct": ("school_m", 800), "bus_10min_pct": ("bus_m", 800),
            "frequent_bus_10min_pct": ("frequent_bus_m", 800), "bus_5min_pct": ("bus_m", 400),
            "park_10min_slow_pct": ("park_m", 600), "school_10min_slow_pct": ("school_m", 600), "bus_10min_slow_pct": ("bus_m", 600),
            "park_same_sector_10min_pct": ("park_own_m", 800), "school_same_sector_10min_pct": ("school_own_m", 800)}
    def row(area, phase, d):
        w = d.sort_values("bus_m"); med = w.bus_m.iloc[np.searchsorted(w.w.cumsum(), w.w.sum() / 2)]
        return {"area": area, "phase": phase, "home_buildings": len(d), **{c: share(m, k, d) for c, (m, k) in cols.items()}, "bus_median_walk_min": round(med / 80, 1)}
    out = [row("All homes", "", h)] + [row(f"Phase {p}", p, h[h.phase == p]) for p in ("I", "II", "III")]
    names = sorted(h.sector.unique(), key=lambda s: (not s[0].isdigit(), int("".join(filter(str.isdigit, s)) or 0), s))
    out += [row(f"Sector {s}" if s[0].isdigit() else s, h[h.sector == s].phase.iloc[0], h[h.sector == s]) for s in names if (h.sector == s).sum() >= 50]
    T = pd.DataFrame(out); T.to_csv("data/derived/walkability_by_sector.csv", index=False); print(T.head(4).T.to_string())
    # 100 m squares of homes, for the web map: typical walk in minutes
    c = h.assign(cx=np.floor(P[:, 0] / 100), cy=np.floor(P[:, 1] / 100)).groupby(["cx", "cy"])[["park_m", "school_m", "bus_m"]].median().div(80).round(0).clip(upper=99).astype(int).reset_index()
    sq = gpd.GeoDataFrame(c.rename(columns={"park_m": "park_min", "school_m": "school_min", "bus_m": "bus_min"}).drop(columns=["cx", "cy"]),
                          geometry=[shapely.box(x * 100, y * 100, x * 100 + 100, y * 100 + 100) for x, y in zip(c.cx, c.cy)], crs=UTM)
    sq.to_crs(4326).to_file("data/derived/walk_times_100m.geojson", driver="GeoJSON", coordinate_precision=5); print(len(sq), "squares")
