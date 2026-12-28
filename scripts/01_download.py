"""Download every raw source once, and record URL, date, size and SHA-256.

Existing files are never overwritten: data/raw is immutable.
Failures are kept in the manifest so gaps stay visible.
"""
import csv, datetime, hashlib, html, re, sys, time
from pathlib import Path
import requests
import truststore

truststore.inject_into_ssl()  # chandigarh.gov.in needs the system certificate store

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
S = requests.Session()
S.headers["User-Agent"] = "open-data-research/1.0"  # Overpass rejects browser-like agents
GEO = "https://raw.githubusercontent.com/yashveeeeeeer/india-geodata/HEAD/data/urban/municipal-boundaries/chandigarh/"
# Overpass times out on one large query, so ask for a 3 x 3 grid covering the UT.
LAT = [30.65, 30.70, 30.75, 30.81]
LON = [76.67, 76.74, 76.80, 76.87]
TILES = [f"{LAT[i]},{LON[j]},{LAT[i+1]},{LON[j+1]}" for i in range(3) for j in range(3)]
OSM = {
    "highways": 'way["highway"](B);',
    "landuse": '(way["landuse"](B);relation["landuse"](B);way["leisure"~"park|garden|nature_reserve|golf_course"](B);relation["leisure"~"park|garden|nature_reserve|golf_course"](B););',
}
rows = []


def record(path, title, url, group, status):
    ok = path.exists()
    rows.append(dict(
        group=group, title=title, file=str(path.relative_to(ROOT)), url=url, status=status,
        bytes=path.stat().st_size if ok else "",
        sha256=hashlib.sha256(path.read_bytes()).hexdigest() if ok else "",
        retrieved=datetime.date.fromtimestamp(path.stat().st_mtime).isoformat() if ok else ""))


def fetch(url, path, title, group, magic=None, data=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    status = "ok"
    if not path.exists():
        for attempt in range(4):
            try:
                r = S.post(url, data=data, timeout=240) if data else S.get(url, timeout=120)
                if r.ok and (magic is None or r.content.lstrip()[:len(magic)] == magic):
                    path.write_bytes(r.content)
                    status = "ok"
                    break
                status = f"failed: HTTP {r.status_code}, {r.headers.get('content-type')}"
                if r.ok or r.status_code == 404:
                    break
            except requests.RequestException as e:
                status = f"failed: {type(e).__name__}"
            time.sleep(8 * (attempt + 1))
        time.sleep(0.5)
    record(path, title, url, group, status)
    print(status, path.name, flush=True)


for f in ["Chandigarh_Boundary.geojson", "Chandigarh_Sectors.geojson", "Chandigarh_Wards.geojson", "Readme.md"]:
    fetch(GEO + f, RAW / "boundaries" / f, f, "boundaries")
for name, q in OSM.items():
    for k, tile in enumerate(TILES):
        query = f"[out:json][timeout:100];{q.replace('(B)', '(' + tile + ')')}out body geom;"
        fetch("https://overpass-api.de/api/interpreter", RAW / f"osm/{name}-{k}.json", f"OSM {name} tile {tile}",
              "osm", magic=b"{", data={"data": query})
NUIS = "https://github.com/yashveeeeeeer/india-geodata/releases/download/infra/urban-roads/Bhuvan_NUIS_Urban_Roads.parquet"
nuis = RAW / "bhuvan-nuis/roads.parquet"
if not nuis.exists():  # read only the Chandigarh rows out of the 66 MB national file
    import duckdb
    nuis.parent.mkdir(exist_ok=True)
    db = duckdb.connect()
    db.execute("install httpfs; load httpfs; install spatial; load spatial")
    db.execute(f"""copy (select * exclude(bbox) from '{NUIS}' where bbox.xmin<{LON[-1]} and bbox.xmax>{LON[0]}
                   and bbox.ymin<{LAT[-1]} and bbox.ymax>{LAT[0]}) to '{nuis}' (format parquet)""")
record(nuis, "Bhuvan NUIS roads, Chandigarh extract", NUIS, "bhuvan-nuis", "ok")
MS = "https://usaminedroads.z19.web.core.windows.net/drops/2025.04.28/Southern_Asia.zip"
ms = RAW / "microsoft-roads/roads.geojsonl"
if not ms.exists():  # 1.5 GB download; only Chandigarh's lines are kept
    import subprocess, tempfile
    ms.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["curl", "-fL", "--retry", "5", MS, "-o", f"{tmp}/r.zip"], check=True)
        near = re.compile(rb"\[76\.(6[7-9]|7|8[0-7])\d*,30\.(6[5-9]|7|80)")
        unzip = subprocess.Popen(["unzip", "-p", f"{tmp}/r.zip"], stdout=subprocess.PIPE)
        with open(ms, "wb") as f:
            f.writelines(l.split(b"\t", 1)[1] for l in unzip.stdout if l.startswith(b"IND") and near.search(l))
record(ms, "Microsoft Road Detections (April 2025), Chandigarh extract", MS, "microsoft-roads", "ok")
page = RAW / "web/zoning-plans.html"
fetch("https://chandigarh.gov.in/zoning-plans", page, "Zoning plans index", "web")
seen = set()
for url, label in re.findall(r'<a[^>]*href="([^"]*files/documents/[^"]*\.pdf)"[^>]*>(.*?)</a>', page.read_text(errors="ignore"), re.S | re.I):
    if url not in seen:
        seen.add(url)
        title = re.sub(r"\s+", " ", re.sub("<.*?>", " ", html.unescape(label))).strip()
        fetch(url, RAW / "zoning" / url.rsplit("/", 1)[1], title, "zoning", b"%PDF")
# The live site no longer serves these chapters, so use pinned Internet Archive captures.
for c in csv.DictReader(open(ROOT / "metadata/cmp2031_captures.csv")):
    f = c["url"].rsplit("/", 1)[1]
    if f == "annexures.pdf" and "--large" not in sys.argv and not (RAW / "master-plan-2031" / f).exists():
        record(RAW / "master-plan-2031" / f, "CMP-2031: annexures (final edition)",
               f"https://web.archive.org/web/{c['capture']}id_/{c['url']}", "master-plan-2031", "not downloaded: 128 MB, run with --large")
        continue
    fetch(f"https://web.archive.org/web/{c['capture']}id_/{c['url']}", RAW / "master-plan-2031" / f,
          f"CMP-2031: {f[:-4]}", "master-plan-2031", b"%PDF")

fetch("https://web.archive.org/web/20130905132149id_/http://chandigarh.gov.in/cmp2031/annexures.pdf",
      RAW / "master-plan-2031/annexures-draft-2013.pdf", "CMP-2031 annexures, September 2013 draft", "master-plan-2031", b"%PDF")

(ROOT / "metadata").mkdir(exist_ok=True)
with open(ROOT / "metadata/manifest.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
print("failed:", [r["title"] for r in rows if r["status"] != "ok"])
