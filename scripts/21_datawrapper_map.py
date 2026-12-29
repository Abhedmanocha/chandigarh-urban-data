"""Files for an interactive sector map in Datawrapper (boundaries, data, pop-up text, still preview).

Run from the repo root. Needs Node (npx) for mapshaper, which writes the TopoJSON.
"""
import subprocess, tempfile, os
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "outputs/datawrapper"
os.makedirs(OUT, exist_ok=True)
s = gpd.read_file("data/derived/sector_scores.geojson")
s = s[s.phase.notna()].copy()            # numbered sectors only
s["name"] = "Sector " + s.sector
median_temp = s.surface_temp_c.median()

def track(r):
    if r.main_road_km < 2:
        return f"{r.main_road_with_track_pct:.0f}% (only {r.main_road_km:.1f} km of main road here)"
    return f"{r.main_road_with_track_pct:.0f}% of {r.main_road_km:.1f} km"

def heat(r):
    d = round(r.surface_temp_c - median_temp, 1)
    return "about typical" if abs(d) < 0.05 else f"{abs(d):.1f}°C {'hotter' if d > 0 else 'cooler'} than the typical sector"

def park(r):
    return f"{r.park_acres:.1f} acres" if r.park_acres >= 0.05 else "none mapped"

def person(r):
    v = r.park_m2_per_person_2001
    return "no figure (few or no residents counted)" if v != v else f"{v:.1f} sq m"

d = s[["sector", "name"]].copy()
d["track_pct"] = s.main_road_with_track_pct.round().astype(int)
d["track_text"] = s.apply(track, axis=1)
d["tree_text"] = s.tree_cover_pct.map("{:.0f}% of land".format)
d["park_text"] = s.apply(park, axis=1)
d["park_person_text"] = s.apply(person, axis=1)
d["heat_text"] = s.apply(heat, axis=1)
d = d.iloc[d.sector.str.extract(r"(\d+)")[0].astype(int).argsort(kind="stable")]
d.to_csv(f"{OUT}/sector_data.csv", index=False)

with tempfile.TemporaryDirectory() as t:
    s[["sector", "name", "geometry"]].to_file(f"{t}/sectors.geojson", driver="GeoJSON")
    subprocess.run(["npx", "-y", "mapshaper", f"{t}/sectors.geojson", "-clean", "-simplify", "interval=3",
                    "keep-shapes", "-o", f"{OUT}/chandigarh_sectors.topojson", "format=topojson", "quantization=100000"], check=True)

g = gpd.read_file(f"{OUT}/chandigarh_sectors.topojson").set_crs(4326, allow_override=True).merge(d, on="sector").to_crs(32643)
cols = ["#cde2fb", "#86b6ef", "#3987e5", "#184f95"]
labels = ["Under 25%", "25 to 50%", "50 to 75%", "75% or more"]
g["bin"] = [min(int(v // 25), 3) for v in g.track_pct]
fig, ax = plt.subplots(figsize=(8, 8), dpi=150)
g.plot(ax=ax, color=[cols[b] for b in g.bin], edgecolor="white", linewidth=1.2)
for _, r in g.iterrows():
    p = r.geometry.representative_point()
    ax.text(p.x, p.y, r.sector, ha="center", va="center", fontsize=6.5, color="white" if r.bin >= 2 else "#222")
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in cols], labels=labels, loc="lower right",
          frameon=False, title="Main road with a cycle track", alignment="left")
ax.set_axis_off()
fig.savefig(f"{OUT}/preview.png", bbox_inches="tight", facecolor="white")
