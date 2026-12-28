"""Sector 22 plots, use zones and protected trees as map layers, from the four zoning sheets of February 1953.

Each sheet is read by sheet22.py, then placed on the map by a rigid fit (one scale, one rotation, one shift) that
keeps the OpenStreetMap streets clear of the drawn plots. Building footprints are not used in the fit; they are the check.
Needs data/raw/zoning/ZPSector22a-d.pdf, 02_roads.py outputs and data/raw/overture/buildings_sector22.parquet.
"""
import collections, json, os, sys
import cv2, duckdb, geopandas as gpd, numpy as np, pandas as pd
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.optimize import minimize
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, unary_union
sys.path.insert(0, os.path.dirname(__file__))
from sheet22 import MAP, RED, close, ext, read

BUILDINGS = "data/raw/overture/buildings_sector22.parquet"
RELEASE = "2026-12-16.0"
SQYD, SQFT = 0.83612736, 0.09290304
# starting placement: scale (m per point), rotation (degrees), shift; from the junctions named on the sheets
START = json.load(open("metadata/sector22_start.json"))
PERMIT = {"residential": "Residential buildings and ancillary buildings",
          "commercial": "Commercial-cum-residential buildings as per architectural control sheet",
          "public building": "Public building",
          "public space": "Landscape features; educational, public and community buildings; public amenities"}
DRAWING = {"a": (55, "1953-02-25"), "b": (54, "1953-02-27"), "c": (57, "1953-02-25"), "d": (56, "1953-02-25")}

if not os.path.exists(BUILDINGS):
    os.makedirs(os.path.dirname(BUILDINGS), exist_ok=True)
    c = duckdb.connect()
    c.execute("install httpfs; load httpfs; install spatial; load spatial; set s3_region='us-west-2'")
    c.execute(f"""copy (select id, sources[1].dataset src, height, ST_AsWKB(geometry) wkb from read_parquet(
        's3://overturemaps-us-west-2/release/{RELEASE}/theme=buildings/type=building/*')
        where bbox.xmin between 76.755 and 76.785 and bbox.ymin between 30.720 and 30.748) to '{BUILDINGS}'""")
b = duckdb.connect().execute(f"select wkb from '{BUILDINGS}'").df()
foot = gpd.GeoSeries.from_wkb([bytes(x) for x in b.wkb], crs=4326).to_crs(32643)
sec = gpd.read_file("data/derived/sectors.geojson").to_crs(32643)
S22 = sec[sec.sector == "22"].geometry.iloc[0]
foot = foot[foot.intersects(S22.buffer(20))]
built = unary_union(foot.buffer(0).tolist())
roads = gpd.read_file("data/derived/roads_osm.geojson").to_crs(32643)
st = roads[roads.highway.isin(["residential", "service", "tertiary", "unclassified", "living_street"]) & roads.intersects(S22.buffer(-25))]
pts = np.array([g.interpolate(v).coords[0] for g in st.explode().geometry for v in np.arange(2, g.length, 3)])
arterial = roads[roads.highway.isin(["primary", "secondary", "trunk", "tertiary"]) & roads.intersects(S22.buffer(60))]


def place(q, rows):
    x0, y0, x1, y1 = MAP[q]
    s0, th0, tx, ty = START[q]
    ctr = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    rot = lambda s, th: s * np.array([[np.cos(th), np.sin(th)], [np.sin(th), -np.cos(th)]])
    t0 = rot(s0, th0) @ ctr + [tx, ty]
    k = 4
    im = np.zeros((int((y1 - y0) * k) + 1, int((x1 - x0) * k) + 1), np.uint8)
    U = unary_union([r["plot_geom"] for r in rows])
    for g in getattr(U, "geoms", [U]):
        cv2.fillPoly(im, [np.array([((a - x0) * k, (c - y0) * k) for a, c in g.exterior.coords]).round().astype(int)], 1)
    sd = (distance_transform_edt(1 - im) - distance_transform_edt(im)) / k

    def par(u):
        return rot(s0 * (1 + u[0] / 1000), th0 + u[1] / 1000), t0 + np.array(u[2:4])

    def clear(u):
        A, t = par(u)
        X = (np.linalg.inv(A) @ (pts - t).T).T + ctr
        X = X[(X[:, 0] > x0) & (X[:, 0] < x1) & (X[:, 1] > y0) & (X[:, 1] < y1)]
        v = map_coordinates(sd, [(X[:, 1] - y0) * k, (X[:, 0] - x0) * k], order=1) * s0
        return v[v < 14]
    cost = lambda u: -np.clip(clear(u), -6, 4).mean()
    best = None
    for dx in (-6, -3, 0, 3, 6):
        for dy in (-6, -3, 0, 3, 6):
            u0 = np.array([0, 0, dx, dy], float)
            o = minimize(cost, u0, method="Nelder-Mead", options=dict(maxiter=500, xatol=.02, fatol=1e-5,
                         initial_simplex=u0 + np.vstack([np.zeros(4), np.diag([8, 8, 3, 3])])))
            if best is None or o.fun < best.fun: best = o
    A, t = par(best.x)
    v = clear(best.x)
    return (lambda xy: (A @ (np.asarray(xy, float)[:, :2] - ctr).T).T + t), dict(
        m_per_point=round(s0 * (1 + best.x[0] / 1000), 4), street_points=len(v), street_points_inside_plots_pct=round(100 * float((v < -.5).mean()), 1))


def move(g, f):
    if g.geom_type != "Polygon":
        return unary_union([move(x, f) for x in g.geoms])
    return Polygon(f(g.exterior.coords), [f(r.coords) for r in g.interiors]).buffer(0)


def sideways(block):
    """Offset between a row of plots and the footprints on it, measured across the row (m).

    Along the row it cannot be measured, because the houses form one continuous strip."""
    c = np.array(block.minimum_rotated_rectangle.exterior.coords[:3])
    L, W = sorted((c[1] - c[0], c[2] - c[1]), key=lambda v: -np.hypot(*v))
    n, m = W / np.hypot(*W), np.array(block.centroid.coords[0])
    d = np.arange(-14, 14.1)
    cover = np.array([LineString([m + n * x - L * .42, m + n * x + L * .42]).intersection(built).length for x in d]) / (np.hypot(*L) * .84)
    k = cover > .5 * cover.max()
    return abs(d[k].mean()) if cover.max() > .5 else None


P22, Z22, T22, fits = [], [], [], {}
for q in "abcd":
    page, P, rows, zones, trees = read(q)
    f, info = place(q, rows)
    special = [p for p in polygonize(unary_union([ext(s, 1.3) for d in P if d["type"] == "s" and close(d["color"], RED) and d["width"] > .6
                                                  for s in d["seg"]])) if p.area < 3000] if q == "b" else []
    count = collections.Counter(r["number"][0] for r in rows)
    for r in rows:
        n, note = r["number"][0], []
        label = str(n)
        if q == "c" and n in (214, 215):
            label = "214-215"; note.append("two plot numbers in one box; dividing line not drawn on the sheet")
        elif count[n] > 1:
            note.append("number printed on two plots on the sheet")
        g, z = move(r["plot_geom"], f), move(r["build"], f)
        dep = [d * info["m_per_point"] for d in r["depths"]]
        sq = g.area / SQYD
        P22.append(dict(plot_id=f"22-{q.upper()}/{label}", sheet=f"22-{q.upper()}", plot_no=label, postal_no=r["postal"], use="residential",
                        area_m2=round(g.area, 1), area_sqyd=round(sq), building_zone_m2=round(z.area, 1),
                        max_coverage_1953_m2=round((.5 * min(sq, 250) + .33 * min(max(sq - 250, 0), 250)) * SQYD, 1),
                        max_height_1953_ft=35, max_storeys_1953=2,
                        special_area=any(p.contains(r["build"].centroid) for p in special),
                        building_today_pct_of_zone=round(100 * z.intersection(built).area / z.area),
                        crosses_through_road_today=bool(arterial.intersects(g.buffer(-3)).any()),
                        note="; ".join(note), geometry=g))
    use = []
    for z in zones:
        use.append(dict(sheet=f"22-{q.upper()}", use=z["use"], geometry=move(z["geom"], f)))
    Z22 += use
    T22 += [dict(sheet=f"22-{q.upper()}", geometry=move(t, f)) for t in trees]
    # check, block by block: neighbouring plots merged
    blocks = unary_union([move(r["plot_geom"], f).buffer(.6) for r in rows])
    zone = unary_union([move(r["build"], f).buffer(.05) for r in rows])
    sh = [x for x in map(sideways, getattr(blocks, "geoms", [blocks])) if x is not None]
    fits[f"22-{q.upper()}"] = dict(info, drawing=DRAWING[q][0], dated=DRAWING[q][1], plots=len(rows),
        building_zone_covered_by_footprints_pct=round(100 * zone.intersection(built).area / zone.area),
        plots_touching_a_footprint_pct=round(100 * float(np.mean([p["geometry"].intersects(built) for p in P22 if p["sheet"] == f"22-{q.upper()}"]))),
        rows_checked=len(sh), row_offset_median_m=round(float(np.median(sh)), 1), row_offset_90th_pct_m=round(float(np.percentile(sh, 90)), 1), row_offset_max_m=round(float(max(sh)), 1))
    print(q, fits[f"22-{q.upper()}"])

plots = gpd.GeoDataFrame(P22, crs=32643)
plots["postal_no"] = plots.postal_no.astype("Int64")
# a zone drawn on two sheets is kept once, from the first sheet; nothing overlaps a plot
allp = unary_union(plots.geometry.buffer(.05).tolist())
keep, taken = [], allp
for r in sorted(Z22, key=lambda r: ("commercial", "public building", "public space").index(r["use"])):
    g = r["geometry"].difference(taken).buffer(-.3).buffer(.3)
    r["overlap_removed_m2"] = round(r["geometry"].area - g.area)
    if g.area > 40:
        taken = unary_union([taken, g]); r["geometry"] = g; keep.append(r)
zones = gpd.GeoDataFrame(keep, crs=32643)
zones["area_m2"] = zones.area.round(0); zones["permitted_1953"] = zones.use.map(PERMIT)
trees = gpd.GeoDataFrame(T22, crs=32643); trees["area_m2"] = trees.area.round(0)
over = plots.sindex.query(plots.geometry.buffer(-.5), predicate="intersects"); print("plots overlapping another", int((over[0] != over[1]).sum() / 2))
for g, n in ((plots, "plots"), (zones, "use_zones"), (trees, "protected_trees")):
    g.to_crs(4326).to_file(f"data/derived/sector22_{n}.geojson", driver="GeoJSON", COORDINATE_PRECISION=7)
plots.drop(columns="geometry").to_csv("data/derived/sector22_plots.csv", index=False)
json.dump(fits, open("metadata/sector22_fit.json", "w"), indent=1)
print(plots.groupby("sheet").agg(n=("plot_id", "size"), ids=("plot_id", "nunique"), area=("area_sqyd", "median"), mn=("area_sqyd", "min"), mx=("area_sqyd", "max"),
      special=("special_area", "sum"), road=("crosses_through_road_today", "sum"), nob=("building_today_pct_of_zone", lambda s: (s < 5).sum()), nopost=("postal_no", lambda s: s.isna().sum())))
print("on road", plots[plots.crosses_through_road_today].plot_id.tolist())
ac = lambda d: (d.area.groupby(d.use).sum() / 4046.856).round(2).to_dict()
print("acres", ac(plots), ac(zones), "trees", len(trees)); print("zone overlap dropped", zones.groupby(["sheet", "use"]).overlap_removed_m2.sum().to_dict())

# record the building extract in the manifest (01_download.py rewrites that file, so this runs every time)
import hashlib, datetime
m = pd.read_csv("metadata/manifest.csv", dtype=str)
raw = open(BUILDINGS, "rb").read()
m = m[m.file != BUILDINGS]
m.loc[len(m) + 1] = ["overture", f"Building footprints around Sector 22, release {RELEASE}", BUILDINGS,
    f"s3://overturemaps-us-west-2/release/{RELEASE}/theme=buildings/type=building/", "ok", str(len(raw)), hashlib.sha256(raw).hexdigest(),
    datetime.date.fromtimestamp(os.path.getmtime(BUILDINGS)).isoformat()]
m.to_csv("metadata/manifest.csv", index=False, lineterminator="\r\n")
