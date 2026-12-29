"""Open satellite layers clipped to Chandigarh. All sources can be read without an account.

tree_height_1m      Meta and WRI canopy height, 1 m (images mostly 2009-2020), CC BY 4.0
buildings_<year>    Google Open Buildings 2.5D Temporal, 2016-2023, presence and height, read at 4 m, CC BY 4.0
ndvi_2026           median greenness, Sentinel-2, October-November 2026, 10 m
surface_temp        median land surface temperature, Landsat 8/9, April-June 2023-2026, about 10:55 IST, 30 m (thermal sensor is 100 m)
"""
import json, os, urllib.request
import numpy as np, rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds
from pystac_client import Client

OUT = "data/raw/satellite"; os.makedirs(OUT, exist_ok=True)
import geopandas as gpd
x0, y0, x1, y1 = gpd.read_file("data/derived/sectors.geojson").to_crs(32643).total_bounds
x0, y0, x1, y1 = [round(v / 100) * 100 for v in (x0 - 300, y0 - 300, x1 + 300, y1 + 300)]
LL = transform_bounds(32643, 4326, x0, y0, x1, y1)
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2", GDAL_HTTP_TIMEOUT="90", GDAL_HTTP_CONNECTTIMEOUT="15", GDAL_HTTP_LOW_SPEED_TIME="20", GDAL_HTTP_LOW_SPEED_LIMIT="2000")


def grab(url, res, band=1, how=Resampling.average, nodata=None):
    W, H = int((x1 - x0) / res), int((y1 - y0) / res)
    with rasterio.open(url) as s, WarpedVRT(s, crs="EPSG:32643", transform=from_origin(x0, y1, res, res), width=W, height=H, resampling=how,
                                           src_nodata=nodata if nodata is not None else s.nodata, nodata=-9999, dtype="float32") as v:
        return v.read(band)


def grab4(url, bands):
    """Open Buildings at 4 m from the file's own reduced copy (a factor of 8), placed on our grid."""
    W, H = int((x1 - x0) / 4), int((y1 - y0) / 4); out = np.full((len(bands), H, W), -9999, "float32")
    with rasterio.open(url) as s:
        l, t = s.transform.c, s.transform.f; a, b, c, d = max(x0, l), max(y0, s.bounds.bottom), min(x1, s.bounds.right), min(y1, t)
        win = rasterio.windows.Window((a - l) * 2, (t - d) * 2, (c - a) * 2, (d - b) * 2); h, w = int((d - b) / 4), int((c - a) / 4)
        r = s.read(list(bands), window=win, out_shape=(len(bands), h, w)); i, j = int((y1 - d) / 4), int((a - x0) / 4); out[:, i:i + h, j:j + w] = np.nan_to_num(r, nan=-9999)
    return out


def save(name, bands, res, dtype="float32", nodata=-9999):
    a = np.stack(bands)
    with rasterio.open(f"{OUT}/{name}.tif", "w", driver="GTiff", crs="EPSG:32643", transform=from_origin(x0, y1, res, res), width=a.shape[2], height=a.shape[1],
                       count=len(a), dtype=dtype, nodata=nodata, compress="deflate", tiled=True) as d: d.write(a.astype(dtype))
    print(name, a.shape, [round(float(np.median(b[b != nodata])), 2) for b in a], flush=True)


have = lambda n: os.path.exists(f"{OUT}/{n}.tif")
if not have("tree_height_1m"):
    m = None
    for k in ("123121103", "123121121"):
        v = grab(f"https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/{k}.tif", 1, how=Resampling.nearest)
        m = v if m is None else np.where(m == -9999, v, m)
    save("tree_height_1m", [np.where(m < 0, 255, np.clip(m, 0, 60))], 1, "uint8", 255)
G = "https://storage.googleapis.com/open-buildings-temporal-data/v1"
for y in range(2016, 2024):
    n = f"buildings_{y}"
    if have(n): continue
    M = json.load(urllib.request.urlopen(f"{G}/manifests/39_EPSG_32643_{y}_06_30.json"))
    pre = M["uriPrefix"].replace("gs://open-buildings-temporal-data/v1", G); acc = {2: None, 3: None}
    for s in M["tilesets"][0]["sources"]:
        t, d = s["affineTransform"], s["dimensions"]; a, b = t["translateX"], t["translateY"]
        if a < x1 and a + d["width"] * .5 > x0 and b > y0 and b - d["height"] * .5 < y1:
            for k, v in zip((2, 3), grab4(pre + s["uris"][0], (2, 3))): acc[k] = v if acc[k] is None else np.where(acc[k] == -9999, v, acc[k])
    save(n, [acc[3], acc[2]], 4)   # band 1 presence, band 2 height
if not have("ndvi_2026"):
    days = {}   # the city lies across two tiles, 43RFP (south) and 43RFQ (north)
    for i in Client.open("https://earth-search.aws.element84.com/v1").search(collections=["sentinel-2-l2a"], bbox=LL, datetime="2026-10-01/2026-11-30", query={"eo:cloud_cover": {"lt": 1}}).items():
        if (i.properties.get("s2:nodata_pixel_percentage") or 0) < 5: days.setdefault(i.id.split("_")[2], {})[i.id.split("_")[1]] = i
    days = {d: v for d, v in days.items() if len(v) == 2}; st = []
    for v in days.values():
        m = None
        for i in v.values():
            r, n = (grab(i.assets[b].href, 10, how=Resampling.bilinear, nodata=0) for b in ("red", "nir"))
            off = 0 if i.properties.get("earthsearch:boa_offset_applied") else 1000
            r, n = r - off, n - off; x = np.where((r > -5000) & (n + r > 0), (n - r) / (n + r), np.nan); m = x if m is None else np.where(np.isnan(m), x, m)
        st.append(m)
    save("ndvi_2026", [np.nan_to_num(np.nanmedian(st, 0), nan=-9999)], 10); print("Sentinel-2 days", sorted(days))
if not have("surface_temp"):
    tok = json.load(urllib.request.urlopen("https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"))["token"]
    st, used = [], []
    for i in Client.open("https://planetarycomputer.microsoft.com/api/stac/v1").search(collections=["landsat-c2-l2"], bbox=LL, datetime="2023-04-01/2026-06-30", query={"eo:cloud_cover": {"lt": 5}, "platform": {"in": ["landsat-8", "landsat-9"]}}).items():
        if i.datetime.month not in (4, 5, 6): continue
        v = grab(i.assets["lwir11"].href + "?" + tok, 30, how=Resampling.bilinear, nodata=0); q = grab(i.assets["qa_pixel"].href + "?" + tok, 30, how=Resampling.nearest)
        clear = (q.astype(np.int64) & 0b11110) == 0
        t = v * .00341802 + 149 - 273.15; st.append(np.where((v > 0) & clear, t, np.nan)); used.append(i.id)
    # each day as difference from that day's city median, then the median over days, plus the overall median
    med = [np.nanmedian(s) for s in st]
    save("surface_temp", [np.nan_to_num(np.nanmedian([s - m for s, m in zip(st, med)], 0) + np.median(med), nan=-9999)], 30); print("Landsat days", len(used), used)
