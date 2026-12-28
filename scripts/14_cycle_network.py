"""Where do cycle tracks stop on the main roads, and what do the reported crash locations show?

Main roads are the V2 and V3 carriageways. A dual carriageway counts once per direction. "No track" means that
OpenStreetMap shows none: it may be unmapped, so gaps are places to check on the ground.
"""
import json, re
import geopandas as gpd, numpy as np, pandas as pd
from shapely.geometry import Point
from shapely.ops import linemerge
U = 32643
r = gpd.read_file("data/derived/roads_osm.geojson").to_crs(U)
c = gpd.read_file("data/derived/cycle_infrastructure_osm.geojson").to_crs(U)
sec = gpd.read_file("data/derived/sectors.geojson").to_crs(U)
rb = {e["id"] for e in json.load(open("data/raw/osm/places.json"))["elements"] if e["tags"].get("junction") == "roundabout"}
tr = set(c[c.kind == "track"].osm_id); ln = set(c[c.kind != "track"].osm_id) - tr
sep = c[c.side == "separate way"].geometry.union_all().buffer(20)
m = r[r.v_class.isin(["V1", "V2", "V3"]) & ~r.highway.str.contains("link") & ~r.osm_id.isin(rb)].explode(index_parts=False).reset_index(drop=True)
m["has"] = np.where(m.osm_id.isin(tr) | (m.intersection(sep).length > .7 * m.length), "track", np.where(m.osm_id.isin(ln), "lane", "none"))
m["km"] = m.length / 1000

# --- by road
def corridor(g):
    """Sectors on either side, for roads without a name."""
    b = g.interpolate(.5, normalized=True).buffer(120); s = sec[sec.intersects(b)].sector.tolist()
    return "between Sectors " + " and ".join(sorted(s, key=lambda v: (len(v), v))[:2]) if len(s) > 1 else ("edge of Sector " + s[0] if s else "outside the sectors")
m["road"] = m.name.where(m.name.notna() & ~m.name.fillna("").str.match(r"(?i)jun|under"), None)
m["where"] = [corridor(g) for g in m.geometry]
t = m.assign(road=m.road.fillna("(unnamed)")).pivot_table(index="road", columns="has", values="km", aggfunc="sum", fill_value=0)
t["carriageway_km"] = t.sum(axis=1); t["track_pct"] = 100 * t.track / t.carriageway_km
t = t.rename(columns={"track": "track_km", "lane": "lane_km", "none": "none_mapped_km"}).round(1).sort_values("carriageway_km", ascending=False)
t[t.carriageway_km > 1].to_csv("data/derived/cycle_track_by_road.csv"); print(t[t.carriageway_km > 1].to_string()); print("all", m.groupby("has").km.sum().round(1).to_dict())

# --- gaps: runs of main carriageway with no track or lane, joined end to end
def head(g, end):
    p = np.array(g.coords)[:, :2]; a, b = (p[max(-len(p), -3)], p[-1]) if end else (p[0], p[min(len(p) - 1, 2)]); return np.degrees(np.arctan2(*(b - a)[::-1]))
turn = lambda a, b: abs((a - b + 180) % 360 - 180)
S = np.array([g.coords[0][:2] for g in m.geometry]); E = np.array([g.coords[-1][:2] for g in m.geometry]); HS = np.array([head(g, 0) for g in m.geometry]); HE = np.array([head(g, 1) for g in m.geometry])
def follow(i, d):
    """The next carriageway straight on within 110 m, across a junction or roundabout if need be."""
    P, Q, h = (E[i], S, HE[i]) if d > 0 else (S[i], E, HS[i]); v = Q - P; L = np.hypot(*v.T); k = HS if d > 0 else HE
    ok = [j for j in np.where(L < 110)[0] if j != i and turn(k[j], h) < 40 and (L[j] < 3 or turn(np.degrees(np.arctan2(v[j][1], v[j][0])) + (0 if d > 0 else 180), h) < 40)]
    return min(ok, key=lambda j: L[j] + turn(k[j], h)) if ok else None
nx = [follow(i, 1) for i in range(len(m))]; pv = [follow(i, -1) for i in range(len(m))]; seen = set(); out = []
for i in range(len(m)):
    if m.has[i] != "none" or i in seen: continue
    run = [i]; seen.add(i); a = b = None
    while (j := nx[run[-1]]) is not None and j not in seen and m.has[j] == "none": run.append(j); seen.add(j)
    b = nx[run[-1]]
    while (j := pv[run[0]]) is not None and j not in seen and m.has[j] == "none": run.insert(0, j); seen.add(j)
    a = pv[run[0]]; both = [x is not None and m.has[x] == "track" for x in (a, b)]
    g = m.loc[run]; names = g.dropna(subset="road").groupby("road").km.sum(); w = list(dict.fromkeys(g["where"]))
    out.append({"road": names.idxmax() if len(names) else "", "where": "; ".join(w[:4]), "length_m": round(g.length.sum()), "track_before": both[0], "track_after": both[1], "geometry": g.geometry.union_all()})
G = gpd.GeoDataFrame(out, crs=U); G["gap_type"] = np.where(G.track_before & G.track_after, "break between two tracks", np.where(G.track_before | G.track_after, "track ends", "no track either side"))
G = G[G.length_m >= 60].sort_values(["gap_type", "length_m"], ascending=[True, False]).reset_index(drop=True); G.insert(0, "gap_id", [f"G{i+1:03d}" for i in range(len(G))])
G.to_crs(4326).to_file("data/derived/cycle_gaps.geojson", COORDINATE_PRECISION=6); G.drop(columns="geometry").to_csv("data/derived/cycle_gaps.csv", index=False)
print(G.groupby("gap_type").length_m.agg(["count", "sum"])); print(G[G.gap_type == "break between two tracks"].drop(columns="geometry").head(25).to_string())

# --- reported crash locations
def corner(*s):
    q = sec[sec.sector.isin(s)]; P = [g for g in q.geometry]; c0 = np.mean([[g.centroid.x, g.centroid.y] for g in P], 0)
    from scipy.optimize import minimize
    x = minimize(lambda v: sum(g.distance(Point(v)) ** 2 for g in P) + 1e-6 * ((v - c0) ** 2).sum(), c0, method="Nelder-Mead").x; return Point(x)
ll = lambda a, b: gpd.GeoSeries([Point(b, a)], crs=4326).to_crs(U).iloc[0]
A = "The Tribune, 22 Feb 2026 (official data, 2023-2025)"; B = "The Tribune, 7 Jan 2017 (three years to 2016)"
X = [("Hallomajra to Poultry Farm Chowk, NH-05", 9, 9, A, None), ("Kalagram, Madhya Marg", 5, None, A, ll(30.71009, 76.82623)), ("Housing Board light point, Madhya Marg", 5, None, A, ll(30.70823, 76.83741)), ("Milk Colony (Dhanas) light point", 5, None, A, None),
     ("Kalagram light point", 10, None, B, ll(30.71009, 76.82623)), ("Poultry Farm Chowk", 10, None, B, None), ("Sector 45/46/49/50 light point", 8, None, B, corner("45", "46", "49", "50")), ("Airport light point", 7, None, B, None), ("Hallo Majra light point", 6, None, B, None),
     ("Sector 46/47/48/49 light point", 6, None, B, corner("46", "47", "48", "49")), ("Housing Board light point", 6, None, B, ll(30.70823, 76.83741))]
K = []
near = c[c.kind == "track"].geometry.union_all()
for n, d, k, src, p in X:
    row = {"place": n, "deaths": d, "fatal_or_serious_crashes": k, "source": src, "geometry": p}
    if p is not None:
        w = m[m.distance(p) < 400]; w = w.assign(l=w.intersection(p.buffer(400)).length); row |= {"track_pct_of_main_road_within_400m": round(100 * w[w.has == "track"].l.sum() / w.l.sum()), "nearest_track_m": round(p.distance(near))}
    K.append(row)
K = gpd.GeoDataFrame(K, crs=U); K.to_crs(4326)[K.geometry.notna()].to_file("data/derived/crash_locations_reported.geojson", COORDINATE_PRECISION=5); q = K.to_crs(4326); K["longitude"] = [g.x.__round__(5) if g else None for g in q.geometry]; K["latitude"] = [g.y.__round__(5) if g else None for g in q.geometry]
K.drop(columns="geometry").to_csv("data/derived/crash_locations_reported.csv", index=False); print(K.drop(columns=["geometry", "source"]).to_string())
pd.DataFrame([(2022, 79, 83, 23, None), (2023, 64, 67, 28, None), (2024, 78, 81, 27, 7), (2025, 83, 86, None, None)], columns=["year", "fatal_crashes", "deaths", "pedestrian_deaths", "cyclist_deaths"]).assign(source=["The Tribune, 6 Jan 2025"] * 3 + ["The Tribune, 22 Feb 2026"]).to_csv("data/derived/crash_totals_reported.csv", index=False)
