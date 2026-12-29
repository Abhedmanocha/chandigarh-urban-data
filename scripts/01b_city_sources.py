"""City-wide building footprints (Overture) and places, parks and campuses (OpenStreetMap), for scripts 10 to 17.

Skips files already present. Also writes a manifest row for these and for the satellite and zoning files.
"""
import csv, datetime, glob, hashlib, os
import requests
BB = "(30.66,76.69,30.79,76.85)"; REL = "2026-12-16.0"
OVT = f"s3://overturemaps-us-west-2/release/{REL}/theme=buildings/type=building/"
f = "data/raw/overture/buildings_chandigarh.parquet"
if not os.path.exists(f):
    import duckdb
    d = duckdb.connect(); d.execute("install httpfs; load httpfs; install spatial; load spatial; set s3_region='us-west-2'")
    d.execute(f"""copy (select ST_AsWKB(geometry) as wkb, (bbox.xmin + bbox.xmax) / 2 as x, (bbox.ymin + bbox.ymax) / 2 as y from read_parquet('{OVT}*')
                  where bbox.xmin between 76.68 and 76.86 and bbox.ymin between 30.65 and 30.80) to '{f}' (format parquet)""")
Q = {"places": "".join(f"nwr{k}{BB};" for k in ('["amenity"]', '["leisure"]', '["office"]', '["shop"="mall"]', '["building"]["name"]', '["man_made"="water_works"]', '["power"="substation"]', '["tourism"]', '["junction"="roundabout"]')) + f'node["highway"~"traffic_signals|crossing"]{BB};',
     "areas": "".join(f"wr{k}{BB};" for k in ('["amenity"~"school|college|university|place_of_worship|hospital|clinic|community_centre|police|parking|marketplace|kindergarten|library|townhall|fire_station|social_centre"]', '["leisure"~"park|garden|pitch|playground|sports_centre|stadium|golf_course|nature_reserve"]', '["landuse"~"recreation_ground|grass|forest|education|religious"]'))}
for n, q in Q.items():
    p = f"data/raw/osm/{n}.json"
    if not os.path.exists(p):
        r = requests.post("https://overpass-api.de/api/interpreter", data={"data": f"[out:json][timeout:170];({q});out tags {'center' if n == 'places' else 'geom'};"}, headers={"User-Agent": "open-data-research/1.0"}, timeout=200); r.raise_for_status(); open(p, "wb").write(r.content)

G = "https://storage.googleapis.com/open-buildings-temporal-data/v1/"
S = [(f, "overture", f"Building footprints, city, release {REL}", OVT)] + [(f"data/raw/osm/{n}.json", "osm", f"OSM {n}", "https://overpass-api.de/api/interpreter") for n in Q]
S += [("data/raw/satellite/tree_height_1m.tif", "satellite", "Canopy height, 1 m, clipped", "s3://dataforgood-fb-data/forests/v1/alsgedi_global_v6_float/chm/"), ("data/raw/satellite/ndvi_2026.tif", "satellite", "Sentinel-2 median greenness, Oct-Nov 2026", "https://earth-search.aws.element84.com/v1"), ("data/raw/satellite/surface_temp.tif", "satellite", "Landsat 8/9 median surface temperature, Apr-Jun 2023-2026", "https://planetarycomputer.microsoft.com/api/stac/v1")]
S += [(p, "satellite", f"Open Buildings 2.5D Temporal {p[-8:-4]}, clipped, 4 m", G) for p in sorted(glob.glob("data/raw/satellite/buildings_*.tif"))]
M = "metadata/manifest.csv"; rows = list(csv.reader(open(M, newline=""))); new = {s[0] for s in S}; rows = [r for r in rows if r[2] not in new]
for p, g, t, u in S:
    if os.path.exists(p): b = open(p, "rb").read(); rows.append([g, t, p, u, "ok", len(b), hashlib.sha256(b).hexdigest(), datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat()])
csv.writer(open(M, "w", newline="")).writerows(rows)
