"""Sector 17 (city centre) building blocks from the layout plan of the Jan Marg architectural control, job 501.

There is no zoning plan for Sector 17 on the official page. This layout plan shows the blocks of the city centre and the
commercial office sites along Jan Marg and Himalaya Marg, with the storeys allowed on those sites.
"""
import json, os, subprocess, sys
import geopandas as gpd, numpy as np, pymupdf
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheet22 import close, ext, paths
from zoning_sheet import DEFAULT, Place, sideways

URL = "https://chandigarh.gov.in/files/documents/job-501-1A-6.pdf"
F = "data/raw/architectural-control/job-501-1A-6.pdf"
if not os.path.exists(F):
    os.makedirs(os.path.dirname(F), exist_ok=True)
    subprocess.run(["curl", "-sLf", "-A", "Mozilla/5.0", URL, "-o", F], check=True)
P = paths(pymupdf.open(F)[1])
pick = lambda c: [s for d in P if d["type"] == "s" and close(d["color"], c) for s in d["seg"]]
FRAME = [383, 200, 715, 412]
inside = lambda g: FRAME[0] < g.centroid.x < FRAME[2] and FRAME[1] < g.centroid.y < FRAME[3] and g.area < 3000
blocks = [f for f in polygonize(unary_union([ext(s, .15) for s in pick((0, 0, 0))])) if f.area > 6 and inside(f)]
sites = [f for f in polygonize(unary_union([ext(s, .15) for s in pick((1, .75, 0))])) if f.area > 100 and inside(f)]
hatch = [(LineString(s), np.degrees(np.arctan2(s[1][1] - s[0][1], s[1][0] - s[0][0])) % 180) for s in pick((.5, .44, .25))]
# block numbers along the two marg frontages, by position on the plan (left edge, right edge, number)
TOP = [(430, 472, 17), (478, 522, 18), (524, 554, 19), (568, 607, 20), (607, 645, 21), (645, 676, 22)]
BOT = [(430, 460, 10), (470, 523, 11), (525, 571, 12), (584, 612, 13), (612, 645, 14), (645, 680, 15), (680, 716, 16)]
NAMED = {"Neelam Cinema": (591, 330), "Jagat Cinema": (451, 338), "K.C. Theatre": (420, 276), "Fire station": (665, 243.5), "Bus terminus": (689, 263),
         "Kotwali (police station)": (647, 346.5), "District courts": (675, 348), "Treasury": (670, 366)}
rows = []
for f in blocks:
    c = f.centroid
    a = [h[1] for h in hatch if f.buffer(.2).contains(h[0]) and h[0].length > .8]
    kinds = []
    for x in a:
        if all(min(abs(x - k), 180 - abs(x - k)) > 8 for k in kinds): kinds.append(x)
    name = next((n for n, p in NAMED.items() if f.buffer(.3).contains(Point(p))), None)
    if a:
        row = TOP if c.y < 230 else BOT
        no = next((n for l, r, n in row if l <= c.x <= r), None)
        rows.append(dict(kind="marg frontage block", block_no=no, name="Reserve Bank of India" if no == 11 else None, storeys_allowed=6 if len(kinds) >= 3 else 1, g=f))
    else:
        rows.append(dict(kind="city centre block", block_no=None, name=name, storeys_allowed=None, g=f))
LABEL = {(405, 217): "Reserved for special building", (694, 217): "Reserved", (694, 260): "Bus terminus site", (407, 399): "Block 9, reserved for special building"}
for s in sites:
    n = min(LABEL, key=lambda p: Point(p).distance(s.centroid))
    if Point(n).distance(s.centroid) < 12: rows.append(dict(kind="site", block_no=9 if "Block 9" in LABEL[n] else None, name=LABEL[n], storeys_allowed=None, g=s))
U = unary_union([r["g"] for r in rows if r["kind"] != "site"])
ctr = np.array([(U.bounds[0] + U.bounds[2]) / 2, (U.bounds[1] + U.bounds[3]) / 2])
C = dict(DEFAULT, frame=FRAME, rotation=[2], scale_range=[3.2, 4.0])  # Junction 27 is top right, Junction 26 bottom right
M = Place(["17"])
best = M.fine(C, U, ctr, M.coarse(C, U, ctr)[:8])
b = best[0]; A = M.rot(b["scale"], b["rot"])
move = lambda g: Polygon((A @ (np.array(g.exterior.coords)[:, :2] - ctr).T).T + b["t"]).buffer(0)
for r in rows:
    r["geometry"] = move(r.pop("g")); r["area_m2"] = round(r["geometry"].area); r["sheet"] = "17"
    r["building_today_pct"] = round(100 * r["geometry"].intersection(M.built).area / r["geometry"].area)
G = gpd.GeoDataFrame(rows, crs=32643)[["sheet", "kind", "block_no", "name", "storeys_allowed", "area_m2", "building_today_pct", "geometry"]]
G["block_no"] = G.block_no.astype("Int64"); G["storeys_allowed"] = G.storeys_allowed.astype("Int64")
G.to_crs(4326).to_file("data/derived/sector17_blocks.geojson", driver="GeoJSON", COORDINATE_PRECISION=7)
B = G[G.kind != "site"]; Z = unary_union(B.geometry.tolist())
fit = dict(sheet="17", source=URL, drawing="job 501, layout plan (drawing 6)", m_per_point=b["scale"], scale_printed_ft_per_inch=160, street_points=b["streets"], street_points_inside_blocks_pct=b["inside"], score=b["score"],
           runner_up=best[1]["score"] if len(best) > 1 else None, blocks=len(B), blocks_covered_by_footprints_pct=round(100 * Z.intersection(M.built).area / Z.area))
json.dump(fit, open("metadata/sector17_fit.json", "w"), indent=1)
print(fit); print(G.drop(columns="geometry").to_string())
if "--plot" in sys.argv:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    os.makedirs("work/zoning/17", exist_ok=True); fig, a = plt.subplots(figsize=(16, 16))
    gpd.GeoSeries(M.foot).plot(ax=a, color="#ddc9a0"); M.streets.plot(ax=a, color="grey", lw=.8); G.boundary.plot(ax=a, color="r", lw=1)
    q = M.sec.bounds; a.set_xlim(q[0] - 30, q[2] + 30); a.set_ylim(q[1] - 30, q[3] + 30); a.axis("off"); plt.tight_layout(); plt.savefig("work/zoning/17/placed.png", dpi=85)
