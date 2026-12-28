"""Download every raw source once, and record URL, date, size and SHA-256.

Existing files are never overwritten: data/raw is immutable.
Failures are kept in the manifest so gaps stay visible.
"""
import csv, datetime, hashlib, html, re, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
S = requests.Session()
S.headers["User-Agent"] = "open-data-research/1.0"  # Overpass rejects browser-like agents
WAYBACK = "https://web.archive.org/web/2021id_/http://chandigarh.gov.in/cmp2031/"
CHAPTERS = """annexures chd2031 commercial demography dev-control disaster ecology
existing-landuse front-cover heritage housing index industrial-area land-use manimajra
mp-area open-space physical-infra physical-setting pockets preamble regional rites
social-infra sustain traffic villages""".split()
GEO = "https://raw.githubusercontent.com/yashveeeeeeer/india-geodata/HEAD/data/urban/municipal-boundaries/chandigarh/"
BBOX = "30.64,76.66,30.82,76.88"
OSM = {
    "highways": f'way["highway"]({BBOX});',
    "landuse": f'(way["landuse"]({BBOX});relation["landuse"]({BBOX});way["leisure"~"park|garden|nature_reserve|golf_course"]({BBOX});relation["leisure"~"park|garden|nature_reserve|golf_course"]({BBOX}););',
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
    fetch("https://overpass-api.de/api/interpreter", RAW / f"osm/{name}.json", f"OSM {name}", "osm",
          magic=b"{", data={"data": f"[out:json][timeout:200];{q}out body geom;"})
page = RAW / "web/zoning-plans.html"
fetch("https://chandigarh.gov.in/zoning-plans", page, "Zoning plans index", "web")
seen = set()
for url, label in re.findall(r'<a[^>]*href="([^"]*files/documents/[^"]*\.pdf)"[^>]*>(.*?)</a>', page.read_text(errors="ignore"), re.S | re.I):
    if url not in seen:
        seen.add(url)
        title = re.sub(r"\s+", " ", re.sub("<.*?>", " ", html.unescape(label))).strip()
        fetch(url, RAW / "zoning" / url.rsplit("/", 1)[1], title, "zoning", b"%PDF")
for c in CHAPTERS:
    fetch(WAYBACK + c + ".pdf", RAW / f"master-plan-2031/{c}.pdf", f"CMP-2031: {c}", "master-plan-2031", b"%PDF")

(ROOT / "metadata").mkdir(exist_ok=True)
with open(ROOT / "metadata/manifest.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
print("failed:", [r["title"] for r in rows if r["status"] != "ok"])
