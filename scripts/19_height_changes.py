"""What the 2026 height and floor space changes would mean next to what stands today.

Writes building_heights_by_sector.csv (satellite estimates for 2023), growth_scenario_2026.csv and outputs/height_changes.png.
The scenario is arithmetic on published figures, not a forecast.
"""
import geopandas as gpd, matplotlib, numpy as np, pandas as pd, rasterio
from rasterio.features import rasterize
matplotlib.use("Agg"); import matplotlib.pyplot as plt
S = gpd.read_file("data/derived/sector_scores.geojson").to_crs(32643)
with rasterio.open("data/raw/satellite/buildings_2023.tif") as d: P, H = d.read(); T = d.transform
z = rasterize([(g, i + 1) for i, g in enumerate(S.geometry)], P.shape, transform=T); built = P > .5
def row(name, phase, m): h = H[m & built]; return dict(area=name, phase=phase, median_height_m=round(float(np.median(h)), 1), height_90_pct_are_below_m=round(float(np.percentile(h, 90)), 1), height_99_pct_are_below_m=round(float(np.percentile(h, 99)), 1), built_land_over_15m_pct=round(100 * float((h > 15).mean()), 1))
R = [row("Phase " + p, p, np.isin(z, [i + 1 for i in S.index[S.phase == p]])) for p in ("I", "II", "III")] + [row("Sector " + r.sector if r.sector[0].isdigit() else r.sector, r.phase, z == i + 1) for i, r in S.iterrows()]
B = pd.DataFrame(R); B.to_csv("data/derived/building_heights_by_sector.csv", index=False); print(B.head(3).to_string())

PEOPLE, GENERATED, CAPACITY, DENSITY = 1_300_000, 232, 253.5, 250   # city population as reported Sep 2026; sewage MLD in the UT's tribunal filing; people per acre planned at Maloya
per = GENERATED * 1e6 / PEOPLE; spare = CAPACITY - GENERATED
def sc(name, acres, note): n = acres * DENSITY; return dict(case=name, acres=acres, people_at_250_per_acre=n, extra_sewage_mld=round(n * per / 1e6, 1), share_of_spare_treatment_pct=round(100 * n * per / 1e6 / spare), note=note)
G = pd.DataFrame([sc("Maloya Pocket 7", 178, "Density is the tentative one reported for this site"), sc("Vacant Phase III and periphery land, and Housing Board land", 146 + 215, "Maloya's density assumed; some of this may overlap with Maloya"), sc("All of it", 178 + 146 + 215, "Upper end, if none of it overlaps and all of it is built")])
G.to_csv("data/derived/growth_scenario_2026.csv", index=False); print(G.to_string()); print("litres of sewage per person", round(per), "spare MLD", spare)

INK, SOFT = "#16191b", "#565c60"; plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 13, "text.color": INK})
f = plt.figure(figsize=(15, 6)); f.text(.03, .93, "The proposed height limit is more than double most of Phase III today", fontsize=23, weight="bold", va="center")
f.text(.03, .857, "Approved by the city in September 2026, but not in force until the Home Ministry notifies it", fontsize=14, color=SOFT, va="center")
f.text(.03, .035, "Heights are satellite estimates for 2023. Sewage is a what-if at 250 people per acre and today's sewage per person, not a forecast. Sources: Google Open Buildings; The Tribune; Financial World; UT tribunal filing.", fontsize=10.5, color=SOFT, va="center")
def bars(a, n, v, t, c, title):
    y = range(len(v))[::-1]; a.barh(list(y), v, height=.6, color=c); a.set_yticks(list(y), n); a.set_xticks([]); a.tick_params(length=0); a.set_xlim(0, max(v) * 1.2); a.axvline(0, color="#a3a9ac", lw=1); a.set_title(title, loc="left", fontsize=14, weight="bold", pad=10)
    for s in a.spines.values(): s.set_visible(False)
    for i, x, s in zip(y, v, t): a.text(x + max(v) * .015, i, s, va="center")
h = B.height_90_pct_are_below_m[:3].tolist() + [30]
bars(f.add_axes([.12, .12, .32, .57]), ["Phase I today", "Phase II today", "Phase III today", "Proposed, vacant\nhousing land"], h, [f"{x:.0f} m" for x in h], ["#7b8488"] * 3 + ["#e0561a"], "Height that 90% of built land stays below")
v = [spare] + G.extra_sewage_mld.tolist()
bars(f.add_axes([.68, .12, .29, .57]), ["Spare treatment\ncapacity, 2025", "Maloya, 178 acres", "Phase III, periphery and\nHousing Board, 361 acres", "All of it"], v, [f"{x:.0f}" for x in v], ["#7b8488"] + ["#257de0"] * 3, "Sewage, million litres a day")
f.savefig("outputs/height_changes.png", dpi=110)
