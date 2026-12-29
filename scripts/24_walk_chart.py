"""outputs/walkability.png: walk to the nearest bus stop, and access by pace and phase."""
import geopandas as gpd, matplotlib, pandas as pd
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
INK, SOFT, ROAD, BLUE, GREY = "#16191b", "#565c60", "#a3a9ac", "#257de0", "#7b8488"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 15, "text.color": INK, "ytick.color": INK})
S = gpd.read_file("data/derived/sector_scores.geojson").to_crs(32643); Q = gpd.read_file("data/derived/walk_times_100m.geojson").to_crs(32643)
R = gpd.read_file("data/derived/roads_osm.geojson").to_crs(32643); T = pd.read_csv("data/derived/walkability_by_sector.csv").set_index("area")
RAMP = ["#f6d9c6", "#eb9c70", "#d2541a", "#7a2606"]; LAB = ["5 minutes or less", "6 to 10", "11 to 15", "Over 15"]
f = plt.figure(figsize=(16, 11.4)); a0 = T.loc["All homes"]
f.text(.035, .945, "Parks and schools are close to home. Buses are a longer walk", fontsize=29, weight="bold", va="center")
f.text(.035, .9, "Walks along mapped streets from homes in Chandigarh", fontsize=17, color=SOFT, va="center")
a = f.add_axes((.02, .15, .54, .67)); S.plot(ax=a, color="#eceeed", edgecolor="white", lw=1)
Q.plot(ax=a, color=[RAMP[0 if m <= 5 else 1 if m <= 10 else 2 if m <= 15 else 3] for m in Q.bus_min]); R[R.v_class.isin(["V1", "V2", "V3"])].plot(ax=a, color=ROAD, lw=.6)
b = S[S.phase.notna()].total_bounds; a.set_xlim(b[0] - 200, b[2] + 200); a.set_ylim(b[1] - 200, b[3] + 200); a.axis("off"); f.text(.035, .845, "Minutes on foot to the nearest bus stop", fontsize=18, weight="bold", va="center")
for s in ("48", "49"):
    p = S[S.sector == s].geometry.iloc[0].representative_point(); a.text(p.x, p.y, s, fontsize=17, weight="bold", ha="center", va="center", bbox=dict(fc="white", ec="none", pad=2, alpha=.85))
f.legend(handles=[Patch(color=c, label=l) for c, l in zip(RAMP, LAB)], loc="lower left", bbox_to_anchor=(.027, .075), frameon=False, ncol=4, columnspacing=1.4, handlelength=1.4)
def bars(box, title, names, vals, cols):
    x = f.add_axes(box); y = list(range(len(vals)))[::-1]; x.barh(y, vals, height=.66, color=cols); x.set_yticks(y, names); x.set_xticks([]); x.tick_params(length=0); x.set_xlim(0, 115); x.axvline(0, color=ROAD, lw=1)
    for s in x.spines.values(): s.set_visible(False)
    x.set_title(title, loc="left", fontsize=18, weight="bold", pad=10)
    for i, v in zip(y, vals): x.text(v + 1.5, i, f"{v:.0f}%", va="center", weight="bold")
k = ("park", "school", "bus"); n = ["Park", "School", "Bus stop"]
bars((.66, .665, .32, .16), "Homes within 10 minutes, usual pace", n, [a0[f"{i}_10min_pct"] for i in k], BLUE)
bars((.66, .4, .32, .16), "Homes within 10 minutes, slower pace", n, [a0[f"{i}_10min_slow_pct"] for i in k], BLUE)
bars((.66, .135, .32, .16), "Homes within 10 minutes of a bus stop", ["Sectors 1–30", "Sectors 31–47", "Sectors 48–63"], [T.loc[f"Phase {p}", "bus_10min_pct"] for p in ("I", "II", "III")], [GREY, GREY, BLUE])
f.text(.035, .03, "Usual pace 4.8 km/h, slower pace 3.6 km/h. Parks of 1 acre or more. Not checked on the ground. Sources: OpenStreetMap; Overture; CTU timetables via reclaim.city; Master Plan 2031.", fontsize=12.5, color=SOFT, va="center")
f.savefig("outputs/walkability.png", dpi=100)
