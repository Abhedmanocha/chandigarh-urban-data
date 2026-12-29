"""Turn one zoning sheet into map layers:  python scripts/zoning_sheet.py 8-A [--no-fit]

Settings come from metadata/zoning_config/<sheet>.json; anything left out uses DEFAULT below.
Writes work/zoning/<sheet>/: plots.geojson, zones.geojson, trees.geojson, report.json, read.png, placed.png

The sheet is placed on the map by a rigid fit (one scale, one rotation, one shift) to OpenStreetMap streets.
Building footprints are never used in the fit. They are only the check.
"""
import collections, json, os, re, sys
import cv2, duckdb, geopandas as gpd, numpy as np, pymupdf
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.optimize import minimize
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheet22 import ext, paths

BUILDINGS = "data/raw/overture/buildings_chandigarh.parquet"
DEFAULT = dict(
    file=None, sector=None, page=0,
    frame=None,                 # [x0,y0,x1,y1] of the map part, in points; None = guess
    plot_colors=[[1, 0, 0]],    # line colours of plot boundaries
    build_colors=[[0, 0, 1]],   # line colours of the building line inside plots
    color_tol=0.05,
    plot_ext=1.3, build_ext=0.3,  # run lines on by this many points, to close rounded corners and small gaps
    max_line_width=None, min_line_width=None,
    number_size=[0, 99],        # font size range of plot numbers
    number_regex=r"\d+",        # what a printed plot number looks like, e.g. r"\d+(-?[A-Z])?" or r"C-\d+"
    postal_size=None,           # font size range of postal numbers; None = not read
    min_area=20, max_area=1500, min_side=2.5,  # limits for the numbered part of a plot, in points
    need_number=True,           # False keeps unnumbered faces above the limits too
    rows=[],                    # plots entered by eye, one entry per row of plots: see row_plots()
    polys=[],                   # [{"number": "12", "ring": [[x,y],...], "build": [[x,y],...]}] single plots traced by eye; build optional
    labels=[],                  # [[x, y, "12"], ...] numbers typed in by eye, where text is drawn as shapes
    drop=[],                    # [[x, y], ...] faces containing these points are not plots
    merge_strips=True,          # join setback strips to the numbered part
    strip_max=1.1,              # a strip may be this many times the size of the numbered part (raise for large front yards)
    rule_colors=[[1, .75, .5], [.87, .65, .43]],  # hatch colours of commercial and public building zones
    rule_gap=9, grid_gap=9, dot_gap=9, rule_axis="h",
    dot_max=0.6, zone_open=21,
    use_names=dict(rule="commercial", grid="public building", dots="public space"),
    zone_polys=[],              # [{"use": "...", "name": "label printed on the site", "ring": [[x,y],...]}] zones traced by eye, in points
    drop_zones=[],              # [[x, y], ...] zones containing these points are not wanted (e.g. a planted traffic circle)
    zone_names=[],              # [[x, y, "VIVEK HIGH SCHOOL"], ...] label printed on the zone at this point
    skip_zones=[],              # hatch kinds to ignore: "rule", "grid", "dots"
    trees=True,
    scale_range=None,           # metres per point to search; None = from page size
    rotation=None,              # quarter turns to allow, e.g. [0, 1]; None = all four
    fixed=None,                 # placement set by hand from printed junctions or dimensions: sheet_point, world (EPSG:32643), scale, angle_deg
    hatched_trees=False,        # trees drawn as hatching, not outlines
    near=None,                  # [lon, lat, radius_m]: only accept placements centred here
    plot_use="residential",
    drawing_no=None, dated=None, rules={}, notes="")


def like(c, cols, tol):
    return c is not None and any(max(abs(a - b) for a, b in zip(c, k)) <= tol for k in cols)


def numbers(page, regex=r"\d+"):
    out = []
    for b in page.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                run = []
                for c in s["chars"] + [dict(c=" ")]:
                    if c["c"].strip():
                        run.append(c); continue
                    w = "".join(x["c"] for x in run)
                    if run and re.fullmatch(regex, w):
                        out.append((w, Point(np.mean([(x["bbox"][0] + x["bbox"][2]) / 2 for x in run]), np.mean([(x["bbox"][1] + x["bbox"][3]) / 2 for x in run])), s["size"]))
                    run = []
    return out


def guess_frame(page, P):
    """Map area: left of the title column and above the notes, from the long frame lines."""
    W, H = page.rect.width, page.rect.height
    vs = sorted({round(s[0][0]) for d in P for s in d["seg"] if abs(s[0][0] - s[1][0]) < .5 and abs(s[0][1] - s[1][1]) > .6 * H})
    hs = sorted({round(s[0][1]) for d in P for s in d["seg"] if abs(s[0][1] - s[1][1]) < .5 and abs(s[0][0] - s[1][0]) > .55 * W})
    x1 = min([v for v in vs if .6 * W < v < .9 * W], default=.82 * W)
    x0 = max([v for v in vs if v < .12 * W], default=.03 * W)
    y0 = max([h for h in hs if h < .15 * H], default=.03 * H)
    y1 = min([h for h in hs if .5 * H < h < .92 * H], default=.95 * H)
    return [x0, y0, x1, y1]


def row_plots(C):
    """Rows typed in from scans. corners: outer outline of the row, [first, along, opposite, back] in points, where first->along
    runs along the row; widths: plot widths along that side in any unit (scaled to fit); numbers: one per plot;
    depth: [setback, house, setback] across the row from the first side, in any unit."""
    out = []
    for w in C["rows"]:
        a, b, c, d = (np.array(q, float) for q in w["corners"]); n = len(w["numbers"])
        s = np.r_[0, np.cumsum(w.get("widths") or [1] * n)]
        assert len(s) == n + 1, f"row {w['numbers'][:2]}: {n} numbers but {len(s) - 1} widths"
        s = s / s[-1]; z = np.r_[0, np.cumsum(w.get("depth") or [0, 1, 0])]; z = z / z[-1]
        at = lambda u, v: tuple((a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v)
        for i, no in enumerate(w["numbers"]):
            if no in (None, ""): continue
            quad = lambda v0, v1: Polygon([at(s[i], v0), at(s[i + 1], v0), at(s[i + 1], v1), at(s[i], v1)])
            out.append(dict(build=quad(z[1], z[2]), plot=quad(0, 1), parts=[], number=[str(no)], postal=None))
    return out


def read_plots(C, page, P):
    fr = box(*C["frame"]); tol = C["color_tol"]
    ok = lambda d: d["type"] in ("s", "fs") and (C["max_line_width"] is None or d["width"] <= C["max_line_width"]) and \
        (C["min_line_width"] is None or d["width"] >= C["min_line_width"])
    L = []
    for d in P:
        if not ok(d): continue
        e = C["plot_ext"] if like(d["color"], C["plot_colors"], tol) else C["build_ext"] if like(d["color"], C["build_colors"], tol) else None
        if e is not None: L += [ext(s, e) for s in d["seg"]]
    faces = [f for f in polygonize(unary_union(L)) if 3 < f.area and f.within(fr.buffer(1))] if L else []
    a, b = C["number_size"]
    nums = [n for n in numbers(page, C["number_regex"]) if fr.contains(n[1])]
    big = [(str(n[0]), n[1]) for n in nums if a <= n[2] <= b] + [(str(l[2]), Point(l[0], l[1])) for l in C["labels"]]
    small = [(str(n[0]), n[1]) for n in nums if C["postal_size"] and C["postal_size"][0] <= n[2] <= C["postal_size"][1]]
    T, S = STRtree([n[1] for n in big]) if big else None, STRtree([n[1] for n in small]) if small else None
    hits = lambda tr, src, g: list(dict.fromkeys(src[i][0] for i in tr.query(g, predicate="contains"))) if tr else []
    drop = [Point(p) for p in C["drop"]]
    rows, rest = [], []
    for f in faces:
        c = f.minimum_rotated_rectangle.exterior.coords
        side = min(Point(c[0]).distance(Point(c[1])), Point(c[1]).distance(Point(c[2])))
        n = hits(T, big, f)
        if C["min_area"] <= f.area <= C["max_area"] and side >= C["min_side"] and (n or not C["need_number"]) and not any(f.contains(p) for p in drop):
            rows.append(dict(build=f, parts=[], number=n))
        elif f.area <= C["max_area"]:
            rest.append(f)
    if C["merge_strips"] and rows:
        tr = STRtree([r["build"] for r in rows])
        for s in rest:
            best, bl = None, 0
            for i in tr.query(s.buffer(.5)):
                l = rows[i]["build"].buffer(.25).intersection(s.exterior).length
                if l > bl: best, bl = i, l
            if best is None: continue
            ring = Polygon(s.exterior).contains(rows[best]["build"].centroid)   # building line inset on all sides
            if ring or (s.area < C["strip_max"] * rows[best]["build"].area and bl > .6 * min(np.sqrt(s.area), np.sqrt(rows[best]["build"].area))):
                rows[best]["parts"].append(s)
    for r in rows:
        r["plot"] = unary_union([r["build"].buffer(.05)] + [s.buffer(.05) for s in r["parts"]]).buffer(-.05)
        if r["plot"].geom_type != "Polygon": r["plot"] = max(r["plot"].geoms, key=lambda g: g.area)
        post = [x for s in r["parts"] for x in hits(S, small, s)]
        r["postal"] = post[0] if len(post) == 1 else None
    rows += row_plots(C)
    for w in C["polys"]:
        g = Polygon(w["ring"]).buffer(0)
        rows.append(dict(build=Polygon(w["build"]).buffer(0) if w.get("build") else g, plot=g, parts=[], number=[str(w["number"])] if w.get("number") else [], postal=None))
    return rows, [n for n in big if not any(rows[i]["build"].contains(n[1]) for i in range(len(rows)))] if len(big) < 3000 else []


def read_zones(C, P, rows, k=None):
    x0, y0, x1, y1 = C["frame"]
    k = k or 4000 / (x1 - x0); u = (x1 - x0) / 650   # u: sheet size relative to an A4-size page
    blank = lambda: np.zeros((int((y1 - y0) * k), int((x1 - x0) * k)), np.uint8)
    px = lambda p: (int(round((p[0] - x0) * k)), int(round((p[1] - y0) * k)))
    hor, ver, dot = blank(), blank(), blank()
    for d in P:
        c = d["color"]
        if c is None or d["type"] != "s": continue
        orange = like(c, C["rule_colors"], C["color_tol"])
        for s in d["seg"]:
            dx, dy = abs(s[0][0] - s[1][0]), abs(s[0][1] - s[1][1])
            if orange and dy < .1 * dx and dx > 1.5 * u: cv2.line(hor, px(s[0]), px(s[1]), 1)
            elif orange and dx < .1 * dy and dy > 1.5 * u: cv2.line(ver, px(s[0]), px(s[1]), 1)
            elif d["size"] < C["dot_max"] * u and (orange or c[1] > max(c[0], c[2]) + .1): cv2.circle(dot, px(s[0]), 1, 1, -1)
    if C["rule_axis"] == "v": hor, ver = ver, hor
    pad = 400

    def shut(im, w, h):
        return cv2.morphologyEx(cv2.copyMakeBorder(im, pad, pad, pad, pad, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE if w == h else cv2.MORPH_RECT, (max(int(w), 1), max(int(h), 1))))[pad:-pad, pad:-pad]
    rg, gg, dg = C["rule_gap"] * u * k, C["grid_gap"] * u * k, C["dot_gap"] * u * k
    H = shut(hor, 1, rg) if C["rule_axis"] == "h" else shut(hor, rg, 1)
    V = shut(ver, gg, 1) if C["rule_axis"] == "h" else shut(ver, 1, gg)
    done = blank()
    for r in rows: cv2.fillPoly(done, [np.array([px(p) for p in r["plot"].exterior.coords])], 1)
    grid = shut(H & V, 9, 9); rule = H & ~grid & 1
    space = shut(dot, dg, dg) & ~grid & ~rule & 1
    out = []
    for kind, im in (("rule", rule), ("grid", grid), ("dots", space)):
        if kind in C["skip_zones"]: continue
        n = C["zone_open"] if kind == "rule" else 9
        im = cv2.morphologyEx(im & ~done & 1, cv2.MORPH_OPEN, np.ones((n, n), np.uint8))
        cs, hi = cv2.findContours(im, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        for i, c in enumerate(cs):
            if hi[0][i][3] >= 0 or len(c) < 4: continue
            ring = lambda c: [(p[0][0] / k + x0, p[0][1] / k + y0) for p in c]
            holes = [ring(cs[j]) for j in range(len(cs)) if hi[0][j][3] == i and len(cs[j]) >= 4 and cv2.contourArea(cs[j]) > 40 * u * u * k * k]
            g = Polygon(ring(c), holes).buffer(0).simplify(.25 * u)
            if g.area > 40 * u * u: out.append(dict(use=C["use_names"][kind], geom=g))
    out += [dict(use=z["use"], name=z.get("name"), geom=Polygon(z["ring"]).buffer(0)) for z in C["zone_polys"]]
    for x, y, name in C["zone_names"]:
        for z in out:
            if z["geom"].contains(Point(x, y)): z["name"] = name
    return [z for z in out if not any(z["geom"].contains(Point(p)) for p in C["drop_zones"])]


def read_trees(C, P):
    u = (C["frame"][2] - C["frame"][0]) / 650; out = []
    for d in P:
        c = d["color"]
        if C["trees"] and c and c[1] >= .55 and c[0] < .5 and c[2] < .6 and c[1] - c[0] > .25 and len(d["seg"]) >= 6 and d["size"] > 3 * u:
            g = Polygon([d["seg"][0][0]] + [s[1] for s in d["seg"]]).buffer(0)
            if g.area > 3 * u * u and g.within(box(*C["frame"]).buffer(5)): out.append(g)
    return out


def hatched_trees(C, P):
    k = 6; x0, y0, x1, y1 = C["frame"]; im = np.zeros((int((y1 + 5) * k), int((x1 + 5) * k)), np.uint8)
    for d in P:
        c = d["color"]
        if c and c[1] >= .55 and c[0] < .5 and c[2] < .6 and c[1] - c[0] > .25:
            for a, b in d["seg"]:
                if x0 < a[0] < x1 and y0 < a[1] < y1: cv2.line(im, (int(a[0] * k), int(a[1] * k)), (int(b[0] * k), int(b[1] * k)), 1, 2)
    im = cv2.morphologyEx(im, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    out = [Polygon(c[:, 0] / k).buffer(0).simplify(.3) for c in cv2.findContours(im, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0] if len(c) >= 4]
    return [g for g in out if g.area > 6]


class Place:
    AXIS = np.radians(36.7)   # direction of the city grid

    def __init__(s, sector):
        sec = gpd.read_file("data/derived/sectors.geojson").to_crs(32643)
        s.sec = unary_union(sec[sec.sector.isin(sector)].geometry.tolist())
        roads = gpd.read_file("data/derived/roads_osm.geojson").to_crs(32643)
        near = roads[roads.intersects(s.sec.buffer(80))]
        st = near[near.highway.isin(["residential", "service", "tertiary", "unclassified", "living_street", "secondary", "primary", "trunk"])]
        s.streets = st
        s.pts = np.array([g.interpolate(v).coords[0] for g in st.explode().geometry for v in np.arange(1, g.length, 3)])
        b = duckdb.connect().execute(f"select wkb, x, y from '{BUILDINGS}'").df()
        x0, y0, x1, y1 = gpd.GeoSeries([s.sec.buffer(100)], crs=32643).to_crs(4326).total_bounds
        b = b[b.x.between(x0, x1) & b.y.between(y0, y1)]
        f = gpd.GeoSeries.from_wkb([bytes(w) for w in b.wkb], crs=4326).to_crs(32643).buffer(0)
        s.foot = f; s.built = unary_union(f.tolist())

    @staticmethod
    def rot(sc, th): return sc * np.array([[np.cos(th), np.sin(th)], [np.sin(th), -np.cos(th)]])

    def coarse(s, C, U, ctr):
        """Best placements over all quarter turns and scales, by cross-correlating plots with streets."""
        R = 2.0
        x0, y0, x1, y1 = s.sec.buffer(60).bounds; W, H = int((x1 - x0) / R), int((y1 - y0) / R); n = max(1024, 2 ** int(np.ceil(np.log2(max(W, H) + 1))))
        street = np.zeros((n, n), np.float32)
        i = ((s.pts - [x0, y0]) / R).astype(int); ok = (i >= 0).all(1) & (i[:, 0] < W) & (i[:, 1] < H)
        street[i[ok, 1], i[ok, 0]] = 1; FS = np.fft.rfft2(street)
        inside = np.zeros((n, n), np.uint8); g = s.sec.buffer(25)
        for q in getattr(g, "geoms", [g]): cv2.fillPoly(inside, [((np.array(q.exterior.coords) - [x0, y0]) / R).astype(np.int32)], 1)
        out = []; a, b = C["scale_range"]
        for turn in C["rotation"] if C["rotation"] is not None else range(4):
            for sc in np.arange(a, b * 1.0001, a * .015):
                A = s.rot(sc, s.AXIS + turn * np.pi / 2)
                im = np.zeros((n, n), np.uint8)
                for p in getattr(U, "geoms", [U]): cv2.fillPoly(im, [(((A @ (np.array(p.exterior.coords) - ctr).T).T) / R + n / 2).round().astype(np.int32)], 1)
                m = (im > 0)
                if not m.any(): continue
                sd = (distance_transform_edt(~m) - distance_transform_edt(m)) * R
                gain = np.where(sd > 12, 0, np.clip(sd, -8, 4) + 0).astype(np.float32); gain[m] *= 1.5
                cc = np.fft.irfft2(FS * np.conj(np.fft.rfft2(gain)), s=(n, n))   # shift of page centre
                FP = np.fft.irfft2(np.fft.rfft2(1.0 - inside) * np.conj(np.fft.rfft2(m.astype(np.float32))), s=(n, n))
                cc = np.roll(cc, (n // 2, n // 2), (0, 1)); FP = np.roll(FP, (n // 2, n // 2), (0, 1))
                cc = np.where(FP > .03 * m.sum(), -1e9, cc) / np.sqrt((np.abs(sd) < 12).sum())
                if C["near"]:
                    q = gpd.GeoSeries([Point(C["near"][:2])], crs=4326).to_crs(32643).iloc[0]
                    yy, xx = np.mgrid[:n, :n]; cc[np.hypot(xx * R + x0 - q.x, yy * R + y0 - q.y) > C["near"][2]] = -1e9
                for _ in range(3):
                    j = np.unravel_index(cc.argmax(), cc.shape)
                    if cc[j] < -1e8: break
                    out.append((float(cc[j]), turn, float(sc), j[1] * R + x0, j[0] * R + y0))
                    cc[max(j[0] - 15, 0):j[0] + 15, max(j[1] - 15, 0):j[1] + 15] = -1e9
        return sorted(out, reverse=True)

    def fine(s, C, U, ctr, starts):
        x0, y0, x1, y1 = C["frame"]; k = max(1, 2600 / (x1 - x0))
        im = np.zeros((int((y1 - y0) * k) + 1, int((x1 - x0) * k) + 1), np.uint8)
        for g in getattr(U, "geoms", [U]): cv2.fillPoly(im, [((np.array(g.exterior.coords) - [x0, y0]) * k).round().astype(np.int32)], 1)
        sd = (distance_transform_edt(1 - im) - distance_transform_edt(im)) / k
        res = []; a, b = C["scale_range"]
        for _, turn, sc, cx, cy in starts:
            th = s.AXIS + turn * np.pi / 2
            par = lambda u: (s.rot(sc * (1 + u[0] / 1000), th + u[1] / 1000), np.array([cx + u[2], cy + u[3]]))

            def clear(u):
                A, t = par(u); X = (np.linalg.inv(A) @ (s.pts - t).T).T + ctr
                X = X[(X[:, 0] > x0) & (X[:, 0] < x1) & (X[:, 1] > y0) & (X[:, 1] < y1)]
                if len(X) < 10: return np.array([-9.])
                v = map_coordinates(sd, [(X[:, 1] - y0) * k, (X[:, 0] - x0) * k], order=1) * sc
                return v[v < 14] if (v < 14).sum() > 10 else np.array([-9.])
            # the small second term centres blocks between wide streets, where the first is flat
            cost = lambda u: (lambda v: -np.clip(v, -6, 4).mean() - .04 * np.clip(v, 0, 10).mean())(clear(u)) + 400 * max(a - sc * (1 + u[0] / 1000), sc * (1 + u[0] / 1000) - b, 0) / a
            for d in ((0, 0), (4, 0), (-4, 0), (0, 4), (0, -4)):
                u0 = np.array([0, 0, *d], float)
                o = minimize(cost, u0, method="Nelder-Mead", options=dict(maxiter=450, xatol=.02, fatol=1e-5, initial_simplex=u0 + np.vstack([np.zeros(4), np.diag([8, 8, 3, 3])])))
                A, t = par(o.x); v = clear(o.x)
                res.append(dict(score=round(-float(o.fun), 3), turn=turn, scale=round(sc * (1 + o.x[0] / 1000), 4), rot=float(th + o.x[1] / 1000), t=[float(q) for q in t],
                                streets=len(v), inside=round(100 * float((v < -.5).mean()), 1)))
        res.sort(key=lambda r: -r["score"])
        keep = []
        for r in res:
            if all(np.hypot(*(np.array(r["t"]) - q["t"])) > 25 or r["turn"] != q["turn"] for q in keep): keep.append(r)
        return keep


def sideways(block, built):
    c = np.array(block.minimum_rotated_rectangle.exterior.coords[:3])
    L, W = sorted((c[1] - c[0], c[2] - c[1]), key=lambda v: -np.hypot(*v))
    n, m = W / np.hypot(*W), np.array(block.centroid.coords[0]); d = np.arange(-14, 14.1)
    cover = np.array([LineString([m + n * x - L * .42, m + n * x + L * .42]).intersection(built).length for x in d]) / (np.hypot(*L) * .84)
    k = cover > .5 * cover.max()
    return abs(d[k].mean()) if cover.max() > .5 else None


def main(sid, fit=True):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    C = dict(DEFAULT, **json.load(open(f"metadata/zoning_config/{sid}.json")))
    out = f"work/zoning/{sid}"; os.makedirs(out, exist_ok=True)
    for f in os.listdir(out): os.remove(f"{out}/{f}")
    page = pymupdf.open(C["file"])[C["page"]]; P = paths(page)
    if C["frame"] is None: C["frame"] = guess_frame(page, P)
    W = page.rect.width
    if C["scale_range"] is None: C["scale_range"] = [.85, 1.32] if W < 800 or W < 1000 else [.325, .352]
    rows, lost = read_plots(C, page, P); zones = read_zones(C, P, rows); trees = hatched_trees(C, P) if C["hatched_trees"] else read_trees(C, P)
    cnt = collections.Counter(n for r in rows for n in r["number"]); have = {int(n) for n in cnt if n.isdigit()}
    rep = dict(sheet=sid, frame=[round(v) for v in C["frame"]], plots=len(rows), number_range=[min(have), max(have)] if have else None,
               missing_numbers=[i for i in range(min(have), max(have) + 1) if i not in have][:80] if have else [], repeated_numbers=[n for n, c in cnt.items() if c > 1][:80],
               plots_with_several_numbers=[r["number"] for r in rows if len(r["number"]) > 1][:20], unnumbered_plots=sum(not r["number"] for r in rows),
               numbers_outside_plots=[[n[0], round(n[1].x), round(n[1].y)] for n in lost][:60],
               plot_area_pt=[round(float(v), 1) for v in np.percentile([r["plot"].area for r in rows], [0, 5, 50, 95, 100])] if rows else None,
               strips_per_plot=dict(collections.Counter(len(r["parts"]) for r in rows)),
               zones={u: sum(z["use"] == u for z in zones) for u in {z["use"] for z in zones}}, trees=len(trees),
               number_sizes=dict(collections.Counter(round(n[2], 1) for n in numbers(page, C["number_regex"]) if box(*C["frame"]).contains(n[1])).most_common(8)))
    col = {"commercial": "b", "public building": "r", "public space": "g"}
    fig, a = plt.subplots(figsize=(24, 24 * (C["frame"][3] - C["frame"][1]) / (C["frame"][2] - C["frame"][0])))
    page.set_rotation(0); w, h = page.rect.width, page.rect.height   # vectors are in unrotated coordinates
    im = page.get_pixmap(matrix=pymupdf.Matrix(2900 / max(w, h), 2900 / max(w, h))); a.imshow(np.frombuffer(im.samples, np.uint8).reshape(im.h, im.w, im.n), extent=(0, w, h, 0))
    for z in zones:
        for g in getattr(z["geom"], "geoms", [z["geom"]]): a.fill(*g.exterior.xy, alpha=.3, color=col.get(z["use"], "m"))
    for r in rows: a.fill(*r["plot"].exterior.xy, facecolor="c", alpha=.35, ec="k", lw=.6)
    for n in lost: a.plot(n[1].x, n[1].y, "mx", ms=9)
    a.set_xlim(C["frame"][0], C["frame"][2]); a.set_ylim(C["frame"][3], C["frame"][1]); a.set_aspect("auto"); plt.tight_layout(); plt.savefig(f"{out}/read.png", dpi=75); plt.close()
    if fit and (rows or zones):
        M = Place(str(C["sector"]).split("+"))
        U = unary_union([r["plot"] for r in rows] if rows else [z["geom"] for z in zones])
        x0, y0, x1, y1 = U.bounds; ctr = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        F = C["fixed"]; cand = [(0, 0, F["scale"], 0, 0)] if F else M.coarse(C, U, ctr)
        if not cand: rep["fit"] = "no placement inside the sector"
        else:
            pick = []
            for c in cand:
                if sum(c[1] == p[1] and np.hypot(c[3] - p[3], c[4] - p[4]) < 25 for p in pick) < 2: pick.append(c)
                if len(pick) == 14: break
            if F:
                th = np.radians(F["angle_deg"]); at = np.array(F["world"]) + M.rot(F["scale"], th) @ (ctr - np.array(F["sheet_point"]))
                X = (np.linalg.inv(M.rot(F["scale"], th)) @ (M.pts - at).T).T + ctr; near = [U.contains(Point(q)) for q in X if x0 < q[0] < x1 and y0 < q[1] < y1]
                best = [dict(score=None, turn=F.get("turn"), scale=F["scale"], rot=float(th), t=[float(v) for v in at], streets=len(near), inside=round(100 * float(np.mean(near)), 1), method=F["method"])]
            else: best = M.fine(C, U, ctr, pick)
            for b in best[:4]:
                A = M.rot(b["scale"], b["rot"]); f = lambda xy: (A @ (np.asarray(xy, float)[:, :2] - ctr).T).T + b["t"]
                Z = unary_union([Polygon(f(r["build"].exterior.coords)).buffer(.05) for r in rows]) if rows else None
                b["buildings_cover_pct"] = round(100 * Z.intersection(M.built).area / Z.area) if Z else None
                b["overlap_outside_sector_pct"] = round(100 * (1 - Z.intersection(M.sec.buffer(10)).area / Z.area), 1) if Z else None
            b = best[0]; A = M.rot(b["scale"], b["rot"]); f = lambda xy: (A @ (np.asarray(xy, float)[:, :2] - ctr).T).T + b["t"]

            def move(g):
                if g.geom_type != "Polygon": return unary_union([move(x) for x in g.geoms])
                return Polygon(f(g.exterior.coords), [f(r.coords) for r in g.interiors]).buffer(0)
            G = [dict(sheet=sid, plot_no="+".join(r["number"]) or None, postal_no=r["postal"], use=C["plot_use"], area_m2=round(move(r["plot"]).area, 1), building_zone_m2=round(move(r["build"]).area, 1) if r["build"].area < .97 * r["plot"].area else None,
                      building_today_pct_of_zone=round(100 * move(r["build"]).intersection(M.built).area / move(r["build"]).area) if r["build"].area < .97 * r["plot"].area else None, number_repeated=any(cnt[n] > 1 for n in r["number"]), geometry=move(r["plot"])) for r in rows]
            sv = lambda L, n: gpd.GeoDataFrame(L, crs=32643).to_crs(4326).to_file(f"{out}/{n}.geojson", driver="GeoJSON", COORDINATE_PRECISION=7) if L else None
            sv(G, "plots"); sv([dict(sheet=sid, use=z["use"], name=z.get("name"), geometry=move(z["geom"])) for z in zones], "zones"); sv([dict(sheet=sid, geometry=move(t)) for t in trees], "trees")
            blocks = unary_union([g["geometry"].buffer(.6) for g in G]) if G else None
            off = [v for v in (sideways(x, M.built) for x in getattr(blocks, "geoms", [blocks])) if v is not None] if G else []
            rep.update(fit=b, runners_up=best[1:4], margin=round(b["score"] - best[1]["score"], 3) if len(best) > 1 else None,
                       plots_touching_a_building_pct=round(100 * float(np.mean([g["geometry"].intersects(M.built) for g in G]))) if G else None,
                       median_plot_m2=round(float(np.median([g["area_m2"] for g in G])), 1) if G else None,
                       row_offset_median_m=round(float(np.median(off)), 1) if off else None, row_offset_90th_m=round(float(np.percentile(off, 90)), 1) if off else None)
            fig, a = plt.subplots(figsize=(16, 16)); gpd.GeoSeries(M.foot).plot(ax=a, color="#ddc9a0"); M.streets.plot(ax=a, color="grey", lw=.8)
            gpd.GeoSeries([M.sec]).boundary.plot(ax=a, color="k", lw=1.5, ls="--")
            for z in zones:
                m = move(z["geom"])
                for g in getattr(m, "geoms", [m]): a.fill(*g.exterior.xy, alpha=.3, color=col.get(z["use"], "m"))
            for g in G: a.plot(*g["geometry"].exterior.xy, "r", lw=.6)
            q = M.sec.bounds; a.set_xlim(q[0] - 40, q[2] + 40); a.set_ylim(q[1] - 40, q[3] + 40); a.axis("off"); a.set_title(f"{sid} score {b['score']} cover {b['buildings_cover_pct']}%"); plt.tight_layout(); plt.savefig(f"{out}/placed.png", dpi=85); plt.close()
    json.dump(rep, open(f"{out}/report.json", "w"), indent=1, default=str)
    return rep


if __name__ == "__main__":
    r = main(sys.argv[1], "--no-fit" not in sys.argv)
    print(json.dumps(r, indent=None, default=str))
