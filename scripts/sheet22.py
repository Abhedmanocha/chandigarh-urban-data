"""Read plots, use zones and protected trees off the four Sector 22 zoning sheets (page coordinates)."""
import collections
import numpy as np
import pymupdf
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union

RED, BLUE = (1, 0, 0), (0, 0, 1)
# lower edge of the map part of each sheet, and its right edge, in points
MAP = {"a": (41, 61, 686, 354), "b": (47, 25, 704, 438), "c": (50, 25, 702, 448), "d": (42, 53, 677, 356)}
# A buildable part is wider (points) and larger (square points) than any setback strip on the same sheet
PLOT = {"a": (5.5, 70), "b": (4.05, 32), "c": (3.7, 33), "d": (5.35, 60)}
GAP = {"rule": 9, "grid": 9, "dots": 9}  # widest gap between hatch marks, in points
# Sheet A prints its numbers as shapes, so they are typed in from the drawing: block -> plot numbers,
# postal numbers, in reading order (left to right, or top to bottom for the two upright blocks).
A_ROWS = [("h", 188, list(range(1, 43)), list(range(1, 43))),
          ("h", 214, list(range(92, 50, -1)), list(range(1, 43))),
          ("v", 573, list(range(43, 51)), list(range(8, 0, -1))),
          ("v", 191, [96, 95, 94, 93], [None] * 4)]


def close(c, col, tol=.05):
    return c is not None and max(abs(a - b) for a, b in zip(c, col)) <= tol


def paths(page):
    out = []
    for d in page.get_drawings():
        seg = []
        for i in d["items"]:
            if i[0] == "l":
                pts = [i[1], i[2]]
            elif i[0] == "qu":
                q = i[1]
                pts = [q.ul, q.ur, q.lr, q.ll, q.ul]
            else:
                continue
            seg += [((a.x, a.y), (b.x, b.y)) for a, b in zip(pts, pts[1:]) if abs(a - b) > .01]
        r = d["rect"]
        out.append(dict(type=d["type"], color=d.get("color"), width=d.get("width") or 0, seg=seg,
                        size=max(r.width, r.height)))
    return out


def ext(s, e=.3):
    a, b = map(np.array, s)
    u = (b - a) / np.linalg.norm(b - a)
    return LineString([a - u * e, b + u * e])


def numbers(page):
    """Printed whole numbers with their centres; spans that hold several numbers are split by character."""
    out = []
    for b in page.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                run = []
                for c in s["chars"] + [dict(c=" ")]:
                    if c["c"].strip():
                        run.append(c)
                        continue
                    if run and all(x["c"].isdigit() for x in run):
                        xs = [(x["bbox"][0] + x["bbox"][2]) / 2 for x in run]
                        ys = [(x["bbox"][1] + x["bbox"][3]) / 2 for x in run]
                        out.append((int("".join(x["c"] for x in run)), Point(np.mean(xs), np.mean(ys)), s["size"]))
                    run = []
    return out


def plots(q, page, P):
    # red lines are run on by the 5 ft corner radius so that rounded corners close
    line = [ext(s, 1.3 if close(d["color"], RED) else .3) for d in P
            if d["type"] == "s" and (close(d["color"], RED) or close(d["color"], BLUE)) for s in d["seg"]]
    faces = [f for f in polygonize(unary_union(line)) if f.area > 4 and f.within(box(*MAP[q]).buffer(1))]
    faces = [f for f in faces if f.area < 400]
    nums = numbers(page)
    main = []
    for f in faces:
        inside = [n for n in nums if f.contains(n[1]) and (q not in "bc" or n[2] > 2.2)]  # postal numbers are smaller
        w = f.minimum_rotated_rectangle.exterior.coords
        side = sorted(Point(a).distance(Point(b)) for a, b in zip(w, w[1:]))[0]
        main.append(side > PLOT[q][0] and f.area > PLOT[q][1] and (q == "a" or len(inside) > 0))
    zone = [f for f, m in zip(faces, main) if m]
    strips = [f for f, m in zip(faces, main) if not m]
    rows = [dict(sheet=q, build=z, parts=[], postal=None) for z in zone]
    for s in strips:
        best = max(rows, key=lambda r: r["build"].buffer(.25).intersection(s.exterior).length)
        shared = best["build"].buffer(.25).intersection(s.exterior).length
        if shared > .6 * max(np.sqrt(s.area), 4):
            best["parts"].append(s)
    for r in rows:
        r["plot_geom"] = unary_union([r["build"].buffer(.05)] + [s.buffer(.05) for s in r["parts"]]).buffer(-.05)
        r["number"] = sorted({n[0] for n in nums if r["build"].contains(n[1]) and (q not in "bc" or n[2] > 2.2)})
        post = [n[0] for s in r["parts"] for n in nums if s.contains(n[1]) and (q not in "bc" or n[2] < 2.2)]
        r["postal"] = post[0] if len(post) == 1 else None
        # setback strips: depth = area / side shared with the buildable part
        r["depths"] = sorted(s.area / max(r["build"].buffer(.25).intersection(s).area / .25, .1) for s in r["parts"])
    if q == "a":
        for kind, c, no, post in A_ROWS:
            ax = 1 if kind == "h" else 0
            row = sorted((r for r in rows if abs(r["build"].centroid.coords[0][ax] - c) < 8
                          and (kind == "v" or 200 < r["build"].centroid.x < 560)),
                         key=lambda r: r["build"].centroid.coords[0][1 - ax])
            assert len(row) == len(no), (kind, c, len(row), len(no))
            for r, a, b in zip(row, no, post):
                r["number"], r["postal"] = [a], b
    return rows


def zones(q, P, plot_rows, k=6):
    """Use zones from the hatching itself: ruled lines are commercial, a square grid is a public building,
    fine dots are public space. Drawn as a raster (k pixels per point), gaps between hatch lines closed, then
    traced. Edges parallel to the hatching can be short by up to one hatch interval."""
    import cv2
    x0, y0, x1, y1 = MAP[q]
    blank = lambda: np.zeros((int((y1 - y0) * k), int((x1 - x0) * k)), np.uint8)
    px = lambda p: (int(round((p[0] - x0) * k)), int(round((p[1] - y0) * k)))
    hor, ver, dot = blank(), blank(), blank()
    for d in P:
        c = d["color"]
        if c is None or d["type"] != "s": continue
        orange = close(c, (1, .75, .5)) or close(c, (.87, .65, .43))
        for s in d["seg"]:
            dx, dy = abs(s[0][0] - s[1][0]), abs(s[0][1] - s[1][1])
            if orange and dy < .1 * dx and dx > 1.5: cv2.line(hor, px(s[0]), px(s[1]), 1)
            elif orange and dx < .1 * dy and dy > 1.5: cv2.line(ver, px(s[0]), px(s[1]), 1)
            elif d["size"] < .6 and (orange or c[1] > max(c[0], c[2]) + .1): cv2.circle(dot, px(s[0]), 1, 1, -1)
    shut = lambda im, w, h: cv2.morphologyEx(cv2.copyMakeBorder(im, 90, 90, 90, 90, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE,
                                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE if w == h else cv2.MORPH_RECT, (w, h)))[90:-90, 90:-90]
    H, V = shut(hor, 1, int(GAP["rule"] * k)), shut(ver, int(GAP["grid"] * k), 1)
    done = blank()
    for r in plot_rows:
        for g in getattr(r["plot_geom"], "geoms", [r["plot_geom"]]):
            cv2.fillPoly(done, [np.array([px(p) for p in g.exterior.coords])], 1)
    grid = shut(H & V, 9, 9)
    rule = H & ~grid & 1
    space = shut(dot, int(GAP["dots"] * k), int(GAP["dots"] * k)) & ~grid & ~rule & 1
    out = []
    for name, im in (("commercial", rule), ("public building", grid), ("public space", space)):
        im = cv2.morphologyEx(im & ~done & 1, cv2.MORPH_OPEN, np.ones((21, 21) if name == "commercial" else (9, 9), np.uint8))
        cs, hi = cv2.findContours(im, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        for i, c in enumerate(cs):
            if hi[0][i][3] >= 0 or len(c) < 4: continue
            ring = lambda c: [(p[0][0] / k + x0, p[0][1] / k + y0) for p in c]
            holes = [ring(cs[j]) for j in range(len(cs)) if hi[0][j][3] == i and len(cs[j]) >= 4 and cv2.contourArea(cs[j]) > 40 * k * k]
            g = Polygon(ring(c), holes).buffer(0).simplify(.25)
            if g.area > 40: out.append(dict(sheet=q, use=name, geom=g))
    return out


def trees(q, P):
    out = []
    for d in P:
        c = d["color"]
        if c and c[1] >= .7 and c[0] < .45 and c[1] - c[0] > .3 and len(d["seg"]) >= 6 and d["size"] > 3:
            pts = [d["seg"][0][0]] + [s[1] for s in d["seg"]]
            g = Polygon(pts).buffer(0)
            if g.area > 3 and g.within(box(*MAP[q]).buffer(40)): out.append(g)
    return out


def read(q):
    page = pymupdf.open(f"data/raw/zoning/ZPSector22{q}.pdf")[0]
    P = paths(page)
    r = plots(q, page, P)
    return page, P, r, zones(q, P, r), trees(q, P)
