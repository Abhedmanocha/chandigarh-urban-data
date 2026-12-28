"""Land use tables from Master Plan 2031, chapter 13, checked against their own totals."""
from pathlib import Path
import pandas as pd, pymupdf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/derived"
doc = pymupdf.open(ROOT / "data/raw/master-plan-2031/land-use.pdf")

# Existing land use, p. 344. Typed from the page; the assert confirms every row adds up.
USES = ["residential", "commercial", "transport", "industrial_it", "public_semi_public", "recreational", "agriculture",
        "public_utilities", "railway", "defence", "forest", "vacant"]
CITY = {
    "Phase I (Sectors 1-30, Industrial Area I, lake, golf)": (9398.83, [4012.7, 444.49, 747.95, 516.74, 1812.92, 1850.33, 0, 13.7, 0, 0, 0, 0]),
    "Phase II (Sectors 31-47, Industrial Area II)": (5158.76, [3460.26, 433.52, 514.23, 272.08, 372.18, 72.19, 0, 34.3, 0, 0, 0, 0]),
    "Phase III (Sectors 48-56, 61, 63)": (1870.54, [1371.31, 140.51, 161.66, 0, 92.41, 81.28, 0, 23.37, 0, 0, 0, 0]),
    "Periphery": (11741.87, [1827.89, 321.21, 622.26, 537.68, 691.28, 424.67, 0, 230.96, 316.29, 1573.00, 2113.97, 3082.67]),
}
text = doc[20].get_text()
rows = []
for area, (total, vals) in CITY.items():
    assert abs(sum(vals) - total) < 0.05, (area, sum(vals), total)
    assert all(any(f"{v:.{d}f}" in text for d in (1, 2)) for v in vals if v), area  # each figure is on the page
    rows += [dict(area=area, land_use=u, acres=v) for u, v in zip(USES, vals)]
pd.DataFrame(rows).to_csv(OUT / "land_use_existing_official.csv", index=False)

# Table VII: proposed land use in the 17 periphery pockets, p. 343. Column is decided by x position.
words = [w for w in doc[19].get_text("words")]
heads = {}
for key, name in dict(Residential="residential", Commercial="commercial", Traffic="transport", Industrial="industrial_it",
                      Semi="public_semi_public", recreational="recreational", Agriculture="agriculture", Utilities="public_utilities",
                      Forest="forest", Reserved="reserved").items():
    w = next(w for w in words if w[4].strip("/&,") == key)
    heads[name] = (w[0] + w[2]) / 2
lines = {}
for w in words:
    lines.setdefault(round(w[1] / 6), []).append(w)
name_of = {int(x[0]): (x[1], x[2]) for x in [
    (1, "Sarangpur", "Institutional"), (2, "Near Sarangpur village", "Residential"), (3, "Across Sarangpur village", "Reserved"),
    (4, "Near Dhanas village", "Residential"), (5, "Opposite Milkmen Colony, Dhanas", "Institutional"), (6, "West of Sector 38", "Commercial"),
    (7, "Maloya", "Residential"), (8, "Maloya", "Reserved"), (9, "Behind defence area", "Green"), (10, "Merged into pocket 9", ""),
    (11, "Along Chandigarh-Ambala road", "Green / open space"), (12, "Between route 2 and UT boundary", "Green / open space"),
    (13, "Abutting route 2", "Commercial (warehousing)"), (14, "Abutting Chandigarh-Kalka road", "Institutional"),
    (15, "Between IT Park Phase II and route 3", "Industrial (IT)"), (16, "Behind the lake, around Kaimbwala", "Forest"),
    (17, "Behind Rajindra Park, around Khuda Ali Sher", "Green / open space")]}
rows = []
for ws in lines.values():
    ws = sorted(ws)
    nums = [w for w in ws if w[4].replace(".", "").isdigit()]
    if len(nums) >= 3 and nums[0][4] == nums[1][4] and int(float(nums[0][4])) in name_of:
        n = int(nums[0][4]); rec = dict(pocket=n, location=name_of[n][0], proposed_zone=name_of[n][1], area_acres=float(nums[2][4]))
        rec.update({h: 0.0 for h in heads})
        for w in nums[3:]:
            c = (w[0] + w[2]) / 2
            rec[min(heads, key=lambda h: abs(heads[h] - c))] += float(w[4])
        rec["sum_matches_area"] = abs(sum(rec[h] for h in heads) - rec["area_acres"]) < 0.7
        rows.append(rec)
p = pd.DataFrame(rows).sort_values("pocket")
p.to_csv(OUT / "land_use_proposed_pockets.csv", index=False)
print(p.drop(columns=["location"]).to_string()); print(p[["area_acres", *heads]].sum())


# --- Sector land use (tables L-I to L-III) and population (table D-1.3)
# Source: annexures of the September 2013 draft. Phase totals are the same as in the final plan.
import re
ann = pymupdf.open(ROOT / "data/raw/master-plan-2031/annexures-draft-2013.pdf")
COLS = ["residential", "commercial", "transport", "industrial_it", "public_semi_public", "recreational", "public_utilities"]


def words_of(page):
    """Words in reading orientation; several pages are stored sideways."""
    return [(*(pymupdf.Rect(w[:4]) * page.rotation_matrix).normalize(), w[4]) for w in page.get_text("words")]


def page_rows(page):
    """Numeric words grouped into lines; split numbers such as '188 .61' are rejoined."""
    out = {}
    for w in sorted(words_of(page), key=lambda w: (w[1], w[0])):
        key = next((k for k in out if abs(k - w[1]) < 6), w[1])
        out.setdefault(key, []).append(list(w[:5]))
    for y in sorted(out):
        ws, line = [], []
        for w in sorted(out[y], key=lambda w: -len(w[4])):  # some text is stored twice, once in fragments
            if not any(min(w[2], v[2]) - max(w[0], v[0]) > 0.5 * (w[2] - w[0]) for v in line):
                line.append(w)
        for w in sorted(line):
            if ws and re.fullmatch(r"\.\d+", w[4]) and re.fullmatch(r"\d+", ws[-1][4]) and w[0] - ws[-1][2] < 6:
                ws[-1][4] += w[4]; ws[-1][2] = w[2]
            else:
                ws.append(w)
        yield ws


NUMBER = re.compile(r"\d+(\.\d+)?")
rows = []
for phase, pages in {"I": [87, 88, 89], "II": [90, 91], "III": [92]}.items():
    centres = None
    for pg in pages:
        ws = words_of(ann[pg])
        top = min(w[1] for w in ws if w[4].startswith("RESID")) if any(w[4].startswith("RESID") for w in ws) else 0
        head = [w for w in ws if w[1] < top + 40 and re.match(r"RESID|COMMER|TRANSPORT|INDUSTR|SEMI|RECREAT|^PUBLIC$|UTILIT|UTLIT", w[4])]
        find = lambda pat: next(((w[0] + w[2]) / 2 for w in head if re.match(pat, w[4])), None)
        c = [find(p) for p in ("RESID", "COMMER", "TRANSPORT", "INDUSTR", "SEMI", "RECREAT")] + [find("UTILIT|UTLIT|PUBLIC$")]
        if all(c):
            centres = c
        for line in page_rows(ann[pg]):
            label = " ".join(w[4] for w in line if w[2] < centres[0] - 60)
            m = re.match(r"(38 W|26 & 26E|IND\.AREA|Sukhna Lake|Golf|Total|\d{1,2}(?= [A-Za-z]))", label)
            nums = [(w[2], (w[0] + w[2]) / 2, float(w[4])) for w in line if NUMBER.fullmatch(w[4]) and w[0] > centres[0] - 85]
            if not m or not nums:
                continue
            total, vals = nums[0][2], dict.fromkeys(COLS, 0.0)
            for _, x, v in nums[1:]:
                vals[COLS[min(range(7), key=lambda i: abs(centres[i] - x))]] += v
            if m.group(1) == "Golf":  # printed under recreational, offset to the right
                vals["recreational"], vals["public_utilities"] = vals["public_utilities"], 0.0
            if phase == "III":  # the industrial column is empty in this table; narrow headers pull transport into it
                vals["transport"], vals["industrial_it"] = vals["transport"] + vals["industrial_it"], 0.0
            rows.append(dict(sector=m.group(1), phase=phase, total_acres=total, **vals))
t = pd.DataFrame(rows)
t["unexplained_acres"] = (t.total_acres - t[COLS].sum(axis=1)).round(2)
tot = t[t.sector == "Total"].set_index("phase"); body = t[t.sector != "Total"].copy()
print("\nsector rows", len(body)); print(body[body.unexplained_acres.abs() > 0.05].to_string())
print("column differences from the printed totals:"); print((body.groupby("phase")[["total_acres", *COLS]].sum() - tot[["total_acres", *COLS]]).round(2).to_string())
body["sector"] = body.sector.replace({"38 W": "38W", "26 & 26E": "26 and 26E"})
is_ind = body.sector == "IND.AREA"
body.loc[is_ind, "sector"] = "Industrial Area " + body.phase[is_ind]
body["sector"] = body.sector.replace({"Golf": "Golf range and club"})
body.to_csv(OUT / "land_use_by_sector_official.csv", index=False)

pop = []
for pg in (13, 14, 15):
    for line in page_rows(ann[pg]):
        s = " ".join(w[4] for w in line)
        m = re.fullmatch(r"(\d{1,2}|West of 38) ([\d.]+|-) (\d+) ([\d.]+) (\d+|-) ([\d.]+|-)", s)
        if m:
            pop.append(m.groups())
        elif re.fullmatch(r"685\.6 \d+ \d+ \d+ \d+", s):
            pop.append(("26 and 26E", *s.split()))
q = pd.DataFrame(pop, columns=["sector", "area_acres", "population_2001", "density_2001_per_acre", "holding_capacity_2031", "density_2031_per_acre"]).replace("-", None)
q["sector"] = q.sector.replace("West of 38", "38W")
q.to_csv(OUT / "population_by_sector_official.csv", index=False)
print("\npopulation rows", len(q), "2001 total", pd.to_numeric(q.population_2001).sum())
