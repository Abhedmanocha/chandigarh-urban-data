"""Turn the official Existing Land Use Plan (a colour image) into GIS polygons.

1. Rough fit from sector centres read off the map.
2. Refine it by sliding surveyed V2/V3 road centrelines onto the map's white roads.
3. Label each pixel by legend colour, fill text and thin lines from their surroundings.
4. Warp to UTM 43N on a 4 m grid, polygonise and clip to the Union Territory.
"""
import json
from pathlib import Path
import cv2, geopandas as gpd, numpy as np, pandas as pd, pymupdf, rasterio.features
from rasterio.transform import from_origin
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.optimize import minimize
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/derived"
UTM, CELL = 32643, 4
doc = pymupdf.open(ROOT / "data/raw/master-plan-2031/existing-landuse.pdf")
im = cv2.imdecode(np.frombuffer(doc.extract_image(doc[0].get_images()[0][0])["image"], np.uint8), 1)[:, :, ::-1].copy()
H, W = im.shape[:2]
k = W / 1900  # control points below were read from a 1900 px wide rendering
im[:, int(1537 * k):] = 255  # legend panel

sec = gpd.read_file(ROOT / "data/raw/boundaries/Chandigarh_Sectors.geojson").to_crs(UTM).set_index("Sector_nam")
ut = gpd.read_file(ROOT / "data/raw/boundaries/Chandigarh_Boundary.geojson").to_crs(UTM).geometry.union_all()
ROWS = {338: {2: 530, 4: 690, 5: 769}, 420: {11: 530, 9: 691, 8: 772, 7: 850},
        550: {15: 518, 16: 594, 17: 686, 18: 767, 19: 848, 27: 925, 28: 1003},
        680: {24: 517, 22: 680, 21: 765, 20: 845, 30: 922, 29: 1002},
        810: {38: 436, 37: 515, 36: 594, 35: 675, 34: 760, 33: 841, 32: 921, 31: 1000},
        935: {40: 435, 41: 512, 43: 675, 44: 760, 45: 838, 46: 920, 47: 1000}}
px = np.array([(x, y) for y, d in ROWS.items() for x in d.values()]) * k
geo = np.array([sec.geometry[str(n)].centroid.coords[0] for d in ROWS.values() for n in d])

white = (im.min(2) > 235).astype(np.uint8)
disc = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
wide = cv2.morphologyEx(white, cv2.MORPH_OPEN, disc(9))
blank = cv2.dilate(cv2.morphologyEx(white, cv2.MORPH_OPEN, disc(61)), disc(9))
road = wide & (1 - blank)

r = gpd.read_file(OUT / "roads_osm.geojson").to_crs(UTM)
r = r[r.v_class.isin(["V2", "V3"]) & r.within(sec.buffer(80).union_all())]
pts = np.array([g.interpolate(t).coords[0] for g in r.geometry for t in np.arange(5, g.length, 15)])
o = pts.mean(0)


def terms(p, deg):
    x, y = ((p - o) / 5000).T
    return np.c_[tuple([np.ones_like(x), x, y] + ([x * x, x * y, y * y] if deg > 1 else []))]


B = np.linalg.lstsq(terms(geo, 1), px, rcond=None)[0]
for deg, sigma in [(1, 25), (1, 12), (1, 6), (2, 8), (2, 4)]:
    f = cv2.GaussianBlur(road.astype(np.float32), (0, 0), sigma)
    T = terms(pts, deg)
    B = np.vstack([B, np.zeros((T.shape[1] - len(B), 2))])
    loss = lambda v: -map_coordinates(f, (T @ (B + v.reshape(B.shape) * 20)).T[::-1], order=1).mean()
    B = B + minimize(loss, np.zeros(B.size), method="Powell", options=dict(maxiter=60, xtol=1e-3, ftol=1e-5)).x.reshape(B.shape) * 20
q = (terms(pts, 2) @ B).astype(int)
off = cv2.distanceTransform(1 - road, cv2.DIST_L2, 5)[q[:, 1], q[:, 0]] * 2.04
fit = {"offset_median_m": round(float(np.median(off)), 1), "offset_p90_m": round(float(np.percentile(off, 90)), 1)}

CLASS = {1: "residential", 2: "commercial", 3: "commercial wholesale", 4: "industrial and IT park", 5: "public and semi-public",
         6: "organised open space", 7: "forest", 8: "agriculture", 9: "water", 10: "transport node", 11: "road"}
REF = [(1, 254, 236, 108), (2, 0, 128, 255), (3, 0, 55, 220), (4, 223, 126, 255), (5, 181, 32, 12), (6, 37, 150, 0),
       (6, 55, 221, 1), (7, 71, 114, 58), (8, 161, 208, 18), (9, 62, 206, 255), (9, 0, 191, 254)]
lab, best = np.zeros((H, W), np.uint8), np.full((H, W), 45.0, np.float32)
for c, *rgb in REF:
    d = np.linalg.norm(im.astype(np.float32) - np.array(rgb, np.float32), axis=2)
    m = d < best
    lab[m], best[m] = c, d[m]
a = im.astype(int)
grey = ((a.max(2) - a.min(2) < 14) & (a.min(2) > 95) & (a.max(2) < 232)).astype(np.uint8)
grey = cv2.morphologyEx(cv2.morphologyEx(grey, cv2.MORPH_CLOSE, disc(5)), cv2.MORPH_OPEN, disc(75))
lab[grey == 1] = 10
lab[(road == 1) & (lab == 0)] = 11
dist, idx = distance_transform_edt((lab == 0) & (blank == 0), return_indices=True)
lab = np.where((lab == 0) & (blank == 0) & (dist < 14), lab[idx[0], idx[1]], lab)

x0, y0, x1, y1 = ut.bounds
xs, ys = np.arange(x0 + CELL / 2, x1, CELL), np.arange(y1 - CELL / 2, y0, -CELL)
gx, gy = np.meshgrid(xs, ys)
p = terms(np.c_[gx.ravel(), gy.ravel()], 2) @ B
grid = cv2.remap(lab, p[:, 0].reshape(gx.shape).astype(np.float32), p[:, 1].reshape(gx.shape).astype(np.float32), cv2.INTER_NEAREST)
grid = cv2.medianBlur(grid, 3)
grid = rasterio.features.sieve(grid, 30)  # drop specks under 480 m2
tr = from_origin(x0, y1, CELL, CELL)
g = gpd.GeoDataFrame([{"land_use": CLASS[int(v)], "geometry": shape(s)} for s, v in
                      rasterio.features.shapes(grid, mask=grid > 0, transform=tr) if v], crs=UTM)
g["geometry"] = g.simplify(CELL * 0.9).buffer(0)
g = gpd.clip(g, ut, keep_geom_type=True).explode(ignore_index=True)
g = g[g.area > 200]
g = g[~((g.land_use == "forest") & (g.area < 4000))].copy()  # dark dashes of the railway symbol
g["area_acres"] = (g.area / 4046.8564224).round(2)
fit["share_of_ut_labelled"] = round(float(g.area.sum() / ut.area), 3)

# Second check, on edges far from the fitted roads: does the coloured area match the UT outline?
inside = rasterio.features.geometry_mask([ut], gx.shape, tr, invert=True)
fit["share_of_boundary_strip_labelled"] = round(float((grid[inside & ~rasterio.features.geometry_mask([ut.buffer(-150)], gx.shape, tr, invert=True)] > 0).mean()), 3)
json.dump(fit, open(ROOT / "metadata/landuse_map_fit.json", "w"), indent=1)
g.to_crs(4326).to_file(OUT / "land_use_map_existing.geojson", driver="GeoJSON", COORDINATE_PRECISION=6)
print(fit); print(g.groupby("land_use").area_acres.sum().round(0), len(g))

j = gpd.overlay(g[["land_use", "geometry"]], sec.reset_index()[["Sector_nam", "geometry"]], keep_geom_type=True)
j["acres"] = j.area / 4046.8564224
t = j.pivot_table(index="Sector_nam", columns="land_use", values="acres", aggfunc="sum", fill_value=0).round(1)
t.to_csv(OUT / "land_use_map_by_sector.csv")
