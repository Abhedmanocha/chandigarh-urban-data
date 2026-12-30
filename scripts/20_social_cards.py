"""Large-type picture cards (1600 x 900) for sharing, drawn from the derived tables."""
import geopandas as gpd, matplotlib, pandas as pd
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
INK, SOFT, LAND, ROAD, BLUE, ORANGE, GREEN, PALE, GREY = "#16191b", "#565c60", "#eceeed", "#a3a9ac", "#257de0", "#e0561a", "#006b54", "#8fd0b8", "#7b8488"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 19, "text.color": INK, "ytick.color": INK})
rd = lambda n: gpd.read_file(f"data/derived/{n}.geojson").to_crs(32643); csv = lambda n: pd.read_csv(f"data/derived/{n}.csv")
S, R = rd("sector_scores"), rd("roads_osm"); main = R[R.v_class.isin(["V1", "V2", "V3"])]; grid = S[S.sector.str.fullmatch(r"\d+")].total_bounds


def card(title, note):
    f = plt.figure(figsize=(16, 9)); f.text(.035, .925, title, fontsize=34, weight="bold", va="center"); f.text(.035, .04, note, fontsize=16, color=SOFT, va="center"); return f


def city(f, box, at=(.36, .08, .63, .79)):
    a = f.add_axes(at); S.plot(ax=a, color=LAND, edgecolor="white", lw=1); main.plot(ax=a, color=ROAD, lw=.8); a.axis("off"); a.set_xlim(box[0] - 200, box[2] + 200); a.set_ylim(box[1] - 200, box[3] + 200); return a


def side(f, big, text, handles):
    f.text(.035, .76, big, fontsize=80, weight="bold", va="center"); f.text(.035, .655, text, fontsize=24, va="top", linespacing=1.35)
    if handles: f.legend(handles=handles, loc="lower left", bbox_to_anchor=(.025, .09), frameon=False, fontsize=19)


def bars(a, names, vals, text, colors, title=None):
    y = range(len(vals))[::-1]; a.barh(list(y), vals, height=.62, color=colors); a.set_yticks(list(y), names, fontsize=23); a.set_xticks([]); a.tick_params(length=0); a.set_xlim(0, max(vals) * 1.18); a.axvline(0, color=ROAD, lw=1)
    for s in a.spines.values(): s.set_visible(False)
    if title: a.set_title(title, loc="left", fontsize=24, weight="bold", pad=14)
    for i, v, t in zip(y, vals, text): a.text(v + max(vals) * .015, i, t, va="center", fontsize=25, weight="bold")


def save(f, n): f.savefig(f"outputs/social/{n}.png", dpi=100); plt.close(f)


z, q = rd("zoning_use_zones"), rd("zoning_plots"); C = {"public space": "#7cc09c", "public building": "#e59a86", "commercial": "#5a8fd6", "group housing": "#b99ad6", "reserved": "#c9c4b4", "recreational": "#b7d86a"}
f = card("Chandigarh as planned, plot by plot", "Zoning sheets of the Chandigarh Administration, traced and placed on today's map. Not a legal survey."); a = city(f, z.total_bounds)
for u, d in z.groupby("use"): d.plot(ax=a, color=C.get(u, "#e59a86"))
q.plot(ax=a, color="#efd9a0", edgecolor="#8b7a48", lw=.1); side(f, f"{len(q):,}", f"plots from {z.sheet.nunique()} official sheets,\n{z.sector.nunique()} sectors", [Patch(color="#efd9a0", label="House or shop plot"), Patch(color=C["public space"], label="Public space"), Patch(color=C["public building"], label="Public building"), Patch(color=C["commercial"], label="Commercial")]); save(f, "1_zoning")

o = rd("open_space_buildings"); t, n = o.taken_m2.sum() / 4046.856, o.area_m2.sum() / 4046.856; hi = o.taken_pct >= 20
f = card("A tenth of planned public space is in other use", "Change of use, not proof of a breach. Sources: Chandigarh Administration, OpenStreetMap, Overture."); a = city(f, o.total_bounds); o[~hi].plot(ax=a, color=PALE); o[hi].plot(ax=a, color=GREEN)
side(f, f"{t:.0f} acres", f"of {n:.0f} zoned as public space\nare now inside a campus,\nplace of worship or building", [Patch(color=GREEN, label="20% or more in other use"), Patch(color=PALE, label="Less than 20%")]); save(f, "2_public_space")

c = rd("cycle_infrastructure_osm"); g = rd("cycle_gaps"); g = g[g.gap_type == "break between two tracks"]; import csv as csv_; g = g[g.gap_id.map({c["check_id"]: c["result"] for c in csv_.DictReader(open("private/street_view_check.csv"))}) == "no path seen"]
f = card("Cycle tracks stop and start again", "Tracks as mapped in OpenStreetMap; some exist unmapped. Breaks checked in Street View. © OpenStreetMap contributors."); a = city(f, grid); c[c.kind == "track"].plot(ax=a, color=BLUE, lw=2.4); g.plot(ax=a, color=ORANGE, lw=8)
side(f, f"{len(g)} breaks", f"between two tracks,\n{g.length_m.sum() / 1000:.1f} km in all, where\nStreet View shows no path", [Line2D([], [], color=BLUE, lw=4, label="Cycle track"), Line2D([], [], color=ORANGE, lw=9, label="Break"), Line2D([], [], color=ROAD, lw=2, label="Other main road")]); save(f, "3_cycle_breaks")

P = csv("phase_comparison"); names = ["Sectors 1–30", "Sectors 31–47", "Newest (48–63)"]
f = card("The newest sectors have the least tree cover", "Trees 3 m and taller: Meta and WRI, images mostly 2009 to 2020, so recent planting is missed.")
bars(f.add_axes([.2, .14, .74, .64]), names, P.tree_cover_pct.tolist(), [f"{v:.0f}%" for v in P.tree_cover_pct], GREEN, "Land under trees")
save(f, "4_newest_sectors")

T = csv("crash_totals_reported").query("period == 'full year'")
f = card("Four in ten people killed on the roads were walking", "Sources: road ministry and Chandigarh Traffic Police figures, as reported by The Tribune.")
f.text(.035, .72, "35 of 86", fontsize=80, weight="bold", va="center"); f.text(.035, .615, "road deaths in 2025\nwere pedestrians (41%)", fontsize=24, va="top", linespacing=1.35)
bars(f.add_axes([.52, .12, .45, .68]), T.year.astype(str).tolist(), T.deaths.tolist(), T.deaths.astype(str).tolist(), ORANGE, "Road deaths by year"); save(f, "5_road_deaths")

h = csv("building_heights_by_sector").height_90_pct_are_below_m[:3].tolist() + [30]
f = card("Proposed housing could rise to double today’s height", "Heights: Google Open Buildings satellite estimates, 2023. Approved by the city, not in force until the Home Ministry notifies it.")
bars(f.add_axes([.25, .12, .71, .66]), names + ["Proposed limit,\nvacant newer land"], h, [f"{v:.0f} m" for v in h], [GREY] * 3 + [ORANGE], "Height that 90% of built land stays below, against the proposed limit"); save(f, "6_heights")

p = rd("places_to_fix"); K = {"crash black spot": INK, "cycle track break": ORANGE, "planned open space in other use": GREEN, "little shade or park": "#8a5a00"}; b = [grid[0], grid[1], max(grid[2], p.total_bounds[2] + 100), grid[3]]
f = card("Ten places to look at first", "Chosen by a fixed rule. The evidence for each place, and what to check, is in the open data."); a = city(f, b, (.02, .08, .55, .79))
for _, r in p.iterrows(): a.plot(r.geometry.x, r.geometry.y, "o", ms=30, color=K[r.kind], mec="white", mew=2); a.text(r.geometry.x, r.geometry.y, r.id, color="white", fontsize=18, weight="bold", ha="center", va="center_baseline")
y = .83
for k, d in p.groupby("kind", sort=False):
    f.text(.6, y, k[0].upper() + k[1:], fontsize=20, weight="bold", color=K[k]); y -= .05
    for _, r in d.iterrows(): f.text(.6, y, str(r.id), fontsize=19, weight="bold"); f.text(.63, y, r.place.split(", zone")[0].replace(" light point", ""), fontsize=19); y -= .046
    y -= .022
save(f, "7_ten_places")
