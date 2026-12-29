"""Destinations for the walkability map: OSM, Overture places and the CTU bus timetable (unofficial feed).

Skips files already present, and adds manifest rows.
"""
import csv, datetime, hashlib, os
import duckdb, requests

BB = "(30.66,76.69,30.79,76.85)"
REL = "2026-12-16.0"
OSM = "data/raw/osm/walk_destinations.json"
OVT = "data/raw/overture/places_chandigarh.parquet"
SRC = f"s3://overturemaps-us-west-2/release/{REL}/theme=places/type=place/"
q = "".join(f"nwr{k}{BB};" for k in ('["highway"="bus_stop"]', '["public_transport"]', '["amenity"="bus_station"]', '["shop"]',
                                      '["amenity"~"pharmacy|clinic|hospital|doctors|marketplace|school|kindergarten"]', '["healthcare"]',
                                      '["barrier"]', '["entrance"]'))
q += f'node["highway"="crossing"]{BB};way["footway"="crossing"]{BB};'
if not os.path.exists(OSM):
    r = requests.post("https://overpass-api.de/api/interpreter", data={"data": f"[out:json][timeout:170];({q});out tags geom;"},
                      headers={"User-Agent": "open-data-research/1.0"}, timeout=200)
    r.raise_for_status()
    open(OSM, "wb").write(r.content)
if not os.path.exists(OVT):
    d = duckdb.connect()
    d.execute("install httpfs; load httpfs; install spatial; load spatial; set s3_region='us-west-2'")
    d.execute(f"""copy (select id, names.primary as name, basic_category as category, taxonomy."primary" as detail, operating_status, confidence,
        ST_X(geometry) as x, ST_Y(geometry) as y from read_parquet('{SRC}*')
        where bbox.xmin between 76.69 and 76.85 and bbox.ymin between 30.66 and 30.79) to '{OVT}' (format parquet)""")
BUS, URL = "data/raw/gtfs/bus.zip", "https://raw.githubusercontent.com/reclaimchennai/India_GTFS/HEAD/chandigarh/tricity/bus.zip"
if not os.path.exists(BUS):
    os.makedirs("data/raw/gtfs", exist_ok=True)
    r = requests.get(URL, timeout=120)
    r.raise_for_status()
    open(BUS, "wb").write(r.content)
M = "metadata/manifest.csv"
rows = [r for r in csv.reader(open(M, newline="")) if r[2] not in (OSM, OVT, BUS)]
for g, t, p, u in (("osm", "OSM walking destinations", OSM, "https://overpass-api.de/api/interpreter"),
                   ("overture", f"Places, release {REL}", OVT, SRC),
                   ("gtfs", "CTU timetable, unofficial feed by reclaim.city", BUS, URL)):
    b = open(p, "rb").read()
    rows.append([g, t, p, u, "ok", len(b), hashlib.sha256(b).hexdigest(), datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat()])
csv.writer(open(M, "w", newline="")).writerows(rows)
