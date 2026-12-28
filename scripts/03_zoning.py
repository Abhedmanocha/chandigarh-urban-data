"""One row per official zoning sheet: what it covers, drawing details and the main controls.

Values come from the sheet's own text. A blank means the script did not find the value,
not that no rule exists. Scanned sheets have no text and are flagged for manual reading.
"""
import csv, re
from pathlib import Path
import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
rows = []
D = r"(\d{1,2})[-./](\d{1,2})[-./](\d{2,4})"


def first(p, t, g=1):
    m = re.search(p, t, re.I)
    return m.group(g).strip() if m else None


def iso(t, pat):
    m = re.search(pat + D, t, re.I)
    if not m:
        return None
    d, mo, y = (int(v) for v in m.groups()[-3:])
    y = y if y > 99 else 1900 + y if y >= 47 else 2000 + y
    return f"{y}-{mo:02d}-{d:02d}" if 1 <= mo <= 12 and 1 <= d <= 31 else None


for m in csv.DictReader(open(ROOT / "metadata/manifest.csv")):
    if m["group"] != "zoning" or m["status"] != "ok":
        continue
    page = pymupdf.open(ROOT / m["file"])[0]
    t = " ".join(page.get_text().replace("\u00ad", "-").split())
    title = m["title"]
    sec = re.search(r"sector[- ]*(\d+)\s*[- ]?\s*\(?([A-D]|W|West)?\b", title, re.I)
    whole = bool(re.fullmatch(r"(Sub[- ]?)?Sector\s*\d+\s*-?\s*[A-D]?", title, re.I))
    digital = len(t) > 500
    kind = ("sector" if whole else "retail outlet" if re.search("retail outlet", title, re.I)
            else "rajiv gandhi technology park" if m["file"].split("/")[-1].startswith("RGCT") else "single site")
    # Areas are given as "1667.90 SQ MTS", "25023.941 (SQ. YARDS)" or both; prefer metres.
    after = re.search(r"AREA OF (?:THE|EACH) (?:SITE|PLOT)S?\s*(?:SHALL BE|IS|=)(.{0,90})", t, re.I)
    area = None
    if after:
        a = after.group(1)
        sqm = first(r"([\d,]*\d(?:\.\d+)?)\s*\(?\s*SQ\.?\s*M", a)
        yd = first(r"([\d,]*\d(?:\.\d+)?)\s*\(?\s*SQ\.?\s*Y", a)
        area = round(float(sqm.replace(",", "")), 2) if sqm else round(float(yd.replace(",", "")) * 0.83612736, 2) if yd else None
    cov = None if whole else first(r"NOT EXCEED[^%]{0,60}?(\d{2}(?:\.\d+)?)\s*(?:%|PERCENT)\s*OF THE (?:TOTAL )?(?:AREA|SITE)", t[t.upper().find("SITE COVERAGE"):])
    # F.A.R. appears as a ratio ("0.25") or a percentage ("120%"). Later notes can revise it, so keep all.
    fars = [] if whole else [float(x) / 100 if pc else float(x) for x, pc in re.findall(
        r"(?:F\.\s?A\.\s?R|F\.\s?S\.\s?I|\bFAR\b|FLOOR AREA RATIO)[.)\s]*(?:\([^)]*\))?\s*(?:SHALL )?(?:NOT EXCEED|BE ALLOWED|SHALL BE|BE)\s*:?\s*(\d+(?:\.\d+)?)\s*(%?)", t, re.I)]
    fars = list(dict.fromkeys(f for f in fars if 0 < f <= 5))
    far = "/".join(f"{f:g}" for f in fars) or None
    # Take only the clause on MAXIMUM building height; sheets also give plinth, wall and basement heights.
    hm = None
    clause = None if whole else re.search(r"MAXIMUM (?:PERMISSIBLE )?HEIGHT OF (?:THE )?BUILDING.{0,220}?SHALL (?:BE|NOT EXCEED)(.{0,60})", t, re.I)
    if clause:
        c = clause.group(1)
        m1 = first(r"(\d{1,2}(?:\.\d+)?)\s*\)?\s*\(?M(?:TRS?|TS|ETERS?|ETRES?)?\b", c)
        f1 = re.search(r"(\d{2,3})\s*[\"']\s*-?\s*(\d{1,2})?", c)
        hm = float(m1) if m1 else round((int(f1.group(1)) + int(f1.group(2) or 0) / 12) * 0.3048, 2) if f1 else None
    storeys = first(r"(?:MORE THAN|NOT EXCEED|EXCEED)\s*(ONE|TWO|THREE|FOUR|FIVE|SIX)\s*STOR", t)
    ft = first(r"HEIGHT OF A RESIDENTIAL BUILDING SHALL NOT EXCEED (\d+) FEET", t)
    slabs = re.findall(r"(\d{2}) PERCENT OF THE AREA IN", t, re.I) if whole else []
    date = iso(t, r"ORIGINAL DR[A-Z]*\.?[^/]{0,60}?DATED?\.?\s*[:-]*\s*")
    if not date:
        found = [iso(x.group(), r"") for x in re.finditer(r"(?<![\d.])" + D, t)]
        found = sorted(f for f in found if f and "1950" < f < "2020")
        date = found[0] if found and whole else iso(t, r"\bDATED?\s*[:.-]*\s*")
        if date and "2006" <= date < "2008":  # the 2006-07 redrawing programme, not the plan's own date
            date = None
    rows.append(dict(
        title=title, kind=kind, sector=sec.group(1) if sec else None,
        sub_sector=(sec.group(2) or "").upper()[:1] or None if sec else None,
        text_layer="digital" if digital else "scan",
        original_date=date,
        drawing_no=first(r"ORIGINAL DR[A-Z]*\.? NO\.?\s*-?\s*(\d+)", t) or first(r"DRG\.?\s*NO\.?\s*[:.\s-]*(\d+)", t),
        job_no=first(r"JOB\.?\s*NO\.?\s*[:.\s-]*(\d+)", t),
        scale_ft_per_inch=first(r"SCALE\s*[:=.\s-]*(\d{2,3})\s*(?:'|FEET|FT)", re.sub(r"(?<=\b[A-Z0-9]) (?=[A-Z0-9]\b)", "", t)),
        site_area_m2=area, ground_coverage_pct=cov, far=far,
        max_height_m=hm, max_height_ft=ft, max_storeys=storeys.lower() if storeys else None,
        coverage_slabs_pct="/".join(dict.fromkeys(slabs)) or None,
        protected_trees="yes" if re.search("PROTECTED TREES", t, re.I) else None,
        basement="mentioned" if re.search("BASEMENT", t, re.I) else None,
        source_url=m["url"]))
df = pd.DataFrame(rows)
df.to_csv(ROOT / "data/derived/zoning_sheets.csv", index=False)
print(len(df), df.kind.value_counts().to_dict(), df.text_layer.value_counts().to_dict())
d = df[df.text_layer == "digital"]
print(d.notna().groupby(d.kind).mean().round(2).T)
print("sectors covered:", df[df.kind == "sector"].sector.nunique())
