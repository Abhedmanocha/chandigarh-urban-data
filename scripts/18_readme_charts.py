"""Pictures for the README, drawn from the derived tables so they always match the data."""
import geopandas as gpd, matplotlib, pandas as pd
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
INK, SOFT, LAND, ROAD, BLUE, ORANGE, GREEN, PALE = "#16191b", "#565c60", "#eceeed", "#a3a9ac", "#257de0", "#e0561a", "#006b54", "#8fd0b8"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 13, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK, "figure.facecolor": "white"})
rd = lambda n: gpd.read_file(f"data/derived/{n}.geojson").to_crs(32643); csv = lambda n: pd.read_csv(f"data/derived/{n}.csv")
S, R = rd("sector_scores"), rd("roads_osm"); main = R[R.v_class.isin(["V1", "V2", "V3"])]


def fig(title, sub, note, w=15, h=9.6, **k):
    f = plt.figure(figsize=(w, h)); f.text(.03, 1 - .43 / h, title, fontsize=23, weight="bold", va="center"); f.text(.03, 1 - .86 / h, sub, fontsize=14, color=SOFT, va="center"); f.text(.03, .21 / h, note, fontsize=11, color=SOFT, va="center"); return f


def base(a, col=LAND, names=True, box=None):
    S.plot(ax=a, color=col, edgecolor="white", lw=1); a.axis("off")
    if names:
        for _, r in S[S.sector.str.fullmatch(r"\d+")].iterrows():
            p = r.geometry.representative_point(); a.text(p.x, p.y, r.sector, fontsize=9, ha="center", va="center", color=SOFT, zorder=9, clip_on=True)
    if box is not None: x0, y0, x1, y1 = box; a.set_xlim(x0 - 250, x1 + 250); a.set_ylim(y0 - 250, y1 + 250)


def bars(a, names, vals, text, color, title, top=None):
    y = range(len(vals))[::-1]; a.barh(list(y), vals, height=.62, color=color); a.set_yticks(list(y), names); a.set_xticks([]); a.tick_params(length=0); a.set_xlim(0, (top or max(vals)) * 1.2)
    for s in a.spines.values(): s.set_visible(False)
    a.axvline(0, color=ROAD, lw=1); a.set_title(title, loc="left", fontsize=14, weight="bold", pad=10)
    for i, v, t in zip(y, vals, text): a.text(v + (top or max(vals)) * .015, i, t, va="center", fontsize=13)


def save(f, n): f.savefig(f"outputs/{n}.png", dpi=110); plt.close(f)


grid = S[S.sector.str.fullmatch(r"\d+")].total_bounds
# 1 lost public space
o = rd("open_space_buildings"); t, all_ = o.taken_m2.sum() / 4046.856, o.area_m2.sum() / 4046.856; z = rd("zoning_use_zones")
f = fig("A tenth of the land zoned as public space is now something else", f"{t:.0f} of {all_:.0f} acres fall inside a campus, a place of worship or another building", f"{z.sector.nunique()} sectors with zoning sheets on the map. Change of use, not proof of a breach: old rules allowed some community and school buildings. Sources: Chandigarh Administration, OpenStreetMap, Overture.")
a = f.add_axes([.02, .05, .62, .83]); base(a, box=o.total_bounds + [0, -700, 0, 0]); main.plot(ax=a, color=ROAD, lw=.6); hi = o.taken_pct >= 20
o[~hi].plot(ax=a, color=PALE); o[hi].plot(ax=a, color=GREEN); a.legend(handles=[Patch(color=GREEN, label="20% or more in other use"), Patch(color=PALE, label="Less than 20%")], loc="lower left", frameon=False, fontsize=12)
b = S[S.zoned_open_acres > 5].sort_values("zoned_open_taken_pct", ascending=False).head(10)
bars(f.add_axes([.75, .16, .23, .66]), "Sector " + b.sector, b.zoned_open_taken_pct.tolist(), [f"{v:.0f}%" for v in b.zoned_open_taken_pct], GREEN, "Share in other use"); save(f, "lost_public_space")
# 2 cycle network
c = rd("cycle_infrastructure_osm"); g = rd("cycle_gaps"); g = g[g.gap_type == "break between two tracks"].copy(); import csv as csv_; g["street_view"] = g.gap_id.map({c["check_id"]: c["result"] for c in csv_.DictReader(open("private/street_view_check.csv"))}); no = g[g.street_view == "no path seen"]; may = g[g.street_view.isin(["path on part", "unclear"])]; w = csv("cycle_track_by_road"); w = w[(w.carriageway_km > 6) & (w.road != "(unnamed)")].sort_values("track_pct")
f = fig("Cycle tracks stop and start again", f"{len(no)} breaks, {no.length_m.sum() / 1000:.1f} km in all, show no path in Street View. {len(may)} more are partly paved or unclear", "Tracks as mapped in OpenStreetMap, which misses some, so shares are minimums. Breaks checked by eye at one or two points each. Source: OpenStreetMap contributors.")
a = f.add_axes([.02, .05, .6, .83]); base(a, box=grid); main.plot(ax=a, color=ROAD, lw=.8); c[c.kind == "track"].plot(ax=a, color=BLUE, lw=2); may.plot(ax=a, color="#f3b08f", lw=6); no.plot(ax=a, color=ORANGE, lw=6)
a.legend(handles=[Line2D([], [], color=BLUE, lw=3, label="Cycle track"), Line2D([], [], color=ORANGE, lw=6, label="Break, no path seen"), Line2D([], [], color="#f3b08f", lw=6, label="Break, partly paved or unclear"), Line2D([], [], color=ROAD, lw=2, label="Other main road")], loc="lower left", frameon=False, fontsize=12)
bars(f.add_axes([.76, .12, .22, .7]), w.road, w.track_pct.tolist(), [f"{v:.0f}%" for v in w.track_pct], BLUE, "Length with a mapped track", 100); save(f, "cycle_breaks")
# 3 shade and heat
f = fig("Shade is uneven, and Sector 45 stands out", "13% tree cover and a surface 1.4 °C hotter than the typical sector", "Trees 3 m and taller, images mostly 2009 to 2020. Surface temperature at about 10:55 am on clear April to June days, 2023 to 2026; not air temperature. Sources: Meta and WRI, USGS Landsat.")
for i, (m, n, u, cs) in enumerate([("tree_cover_pct", "Tree cover", "%", ["#e3efe4", "#1c6b35"]), ("surface_temp_c", "Surface temperature", " °C", ["#fdeee2", "#a8320a"])]):
    a = f.add_axes([.01 + .5 * i, .1, .48, .74]); cm = LinearSegmentedColormap.from_list("x", cs); S.plot(ax=a, column=m, cmap=cm, edgecolor="white", lw=1); a.axis("off"); a.set_title(n, loc="left", fontsize=15, weight="bold"); x0, y0, x1, y1 = grid; a.set_xlim(x0 - 250, x1 + 250); a.set_ylim(y0 - 250, y1 + 250)
    lo, hi2 = S[m].min(), S[m].max()
    for _, r in S[S.sector.str.fullmatch(r"\d+")].iterrows(): p = r.geometry.representative_point(); a.text(p.x, p.y, r.sector, fontsize=9, ha="center", va="center", color="white" if (r[m] - lo) / (hi2 - lo) > .55 else INK)
    S[S.sector == "45"].boundary.plot(ax=a, color=INK, lw=2.5)
    q = f.add_axes([.03 + .5 * i, .075, .16, .018]); q.imshow([list(range(100))], cmap=cm, aspect="auto"); q.axis("off"); f.text(.2 + .5 * i, .084, f"{lo:.0f} to {hi2:.0f}{u}", fontsize=12, color=SOFT, va="center")
save(f, "shade_heat")
# mapped track against the street survey
V = csv("cycle_track_survey"); f = fig("The map misses a lot of cycle track, most of all in the newest sectors", "Share of main road length with a track or path beside it, each direction counted separately", "Lines show the likely range. Survey: 283 points on unmapped stretches, seen on Google Street View; an estimate, not a ground check. Map: OpenStreetMap contributors.", h=5.6)
a = f.add_axes([.17, .13, .76, .62]); y = [3.35, 2, 1, 0]; nm = ["Whole city", "Sectors 1 to 30", "Sectors 31 to 47", "Sectors 48 to 63"]
a.barh([v + .19 for v in y], V.mapped_share_pct, height=.32, color=ROAD); a.barh([v - .19 for v in y], V.estimated_share_pct, height=.32, color=BLUE)
a.hlines([v - .19 for v in y], V.estimated_low, V.estimated_high, color=INK, lw=2)
for v, q in zip(y, V.itertuples()): a.text(q.mapped_share_pct + 1, v + .19, f"{q.mapped_share_pct}%", va="center", fontsize=13); a.text(q.estimated_high + 1, v - .19, f"about {q.estimated_share_pct}%", va="center", fontsize=13, weight="bold")
a.set_yticks(y, nm); a.set_xticks([]); a.set_xlim(0, 110); a.tick_params(length=0); a.axvline(0, color=ROAD, lw=1); [s.set_visible(False) for s in a.spines.values()]
f.legend(handles=[Patch(color=ROAD, label="On OpenStreetMap"), Patch(color=BLUE, label="Map plus street survey")], loc="upper right", bbox_to_anchor=(.95, .84), ncol=2, frameon=False, fontsize=12); save(f, "cycle_survey")

# 4 phases
P = csv("phase_comparison"); f = fig("The newest sectors have the fewest tall trees", "Phase I: Sectors 1 to 30. Phase II: 31 to 47. Phase III: 48 to 56, 61 and 63", "Tree images are mostly from 2009 to 2020, so recent planting in newer sectors is missed.", h=4.9)
for i, (m, n, col) in enumerate([("tree_cover_pct", "Tree cover", GREEN), ("park_pct", "Mapped park", PALE)]): bars(f.add_axes([.09 + .48 * i, .13, .36, .53]), "Phase " + P.phase, P[m].tolist(), [f"{v:.0f}%" for v in P[m]], col, n)
save(f, "phases")
# 5 crashes and traffic
T = csv("crash_totals_reported"); full = T[T.period == "full year"]; J = csv("traffic_junction_counts_reported")
f = fig("Road deaths rose again after 2023, and four in ten victims were walking", f"In 2025, 35 of 86 people killed were pedestrians (41%). Another {T.deaths.iloc[-1]} people died from 1 January to 16 August 2026", "Junction counts are from a RITES interim report published in 2022; no survey date given. Sources: Chandigarh Traffic Police, road ministry and RITES figures, as reported by The Tribune.", h=5.9)
bars(f.add_axes([.07, .12, .33, .6]), full.year.astype(str), full.deaths.tolist(), full.deaths.astype(str).tolist(), ORANGE, "Road deaths by year"); bars(f.add_axes([.64, .12, .33, .6]), J.junction, J.peak_hour_vehicles.tolist(), [f"{v:,}" for v in J.peak_hour_vehicles], "#7b8488", "Vehicles in the peak hour"); save(f, "crashes_traffic")
# 6 ten places
p = rd("places_to_fix"); K = {"crash black spot": INK, "cycle track break": ORANGE, "planned open space in other use": GREEN, "little shade or park": "#8a5a00"}
f = fig("Ten places to look at first", "Chosen by a fixed rule, not a blended score", "Rule: two crash black spots with no nearby track, three longest breaks with no path seen, three planned greens with most land in other use, two sectors ranking worst for trees, parks and heat.", h=9.8)
a = f.add_axes([.02, .05, .58, .83]); bx = [min(grid[0], p.total_bounds[0]), grid[1], max(grid[2], p.total_bounds[2]), grid[3]]; base(a, names=False, box=bx); main.plot(ax=a, color=ROAD, lw=.6); y = .85
for _, r in p.iterrows():
    a.plot(r.geometry.x, r.geometry.y, "o", ms=23, color=K[r.kind], mec="white", mew=1.5, zorder=5); a.text(r.geometry.x, r.geometry.y, r.id, color="white", weight="bold", ha="center", va="center_baseline", zorder=6)
for k, d in p.groupby("kind", sort=False):
    f.text(.62, y, k[0].upper() + k[1:], fontsize=14, weight="bold"); f.add_artist(plt.Circle((0, 0), 0)); y -= .038
    for _, r in d.iterrows(): f.text(.62, y, str(r.id), fontsize=13, weight="bold", color=K[k]); f.text(.645, y, r.place, fontsize=13); y -= .036
    y -= .028
save(f, "ten_places")
# 7 zoning
Q = gpd.read_file("data/derived/zoning_plots.geojson").to_crs(32643); C = {"public space": "#7cc09c", "public building": "#e59a86", "commercial": "#5a8fd6", "group housing": "#b99ad6", "reserved": "#c9c4b4", "recreational": "#b7d86a"}
f = fig(f"{len(Q):,} plots read from {z.sheet.nunique()} zoning sheets", f"{z.sector.nunique()} sectors, drawn as zoned on the date of each sheet", "White sectors have no usable sheet. Not a legal survey. Source: zoning sheets, Department of Urban Planning, Chandigarh Administration.", h=11)
a = f.add_axes([.02, .05, .96, .84]); base(a, "#f6f6f4", False, z.total_bounds); S.boundary.plot(ax=a, color="#c4c8ca", lw=.8)
for u, d in z.groupby("use"): d.plot(ax=a, color=C.get(u, "#e59a86"))
Q.plot(ax=a, color="#efd9a0", edgecolor="#8b7a48", lw=.12); a.legend(handles=[Patch(color="#efd9a0", label="House or shop plot")] + [Patch(color=v, label=k.capitalize() + (" and institutions" if k == "public building" else "")) for k, v in C.items()], loc="upper left", frameon=False, fontsize=13); save(f, "zoning")
