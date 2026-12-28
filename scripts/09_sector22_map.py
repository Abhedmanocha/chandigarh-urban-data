"""Map of the Sector 22 plots, use zones and trees over today's streets and buildings."""
import duckdb, geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
D = "data/derived/sector22_"
P, Z, T = (gpd.read_file(D + n + ".geojson").to_crs(32643) for n in ("plots", "use_zones", "protected_trees"))
S = gpd.read_file("data/derived/sectors.geojson").to_crs(32643); S = S[S.sector == "22"]
R = gpd.read_file("data/derived/roads_osm.geojson").to_crs(32643)
R = R[R.highway.isin(["secondary", "primary", "tertiary", "residential", "service", "unclassified"]) & R.intersects(S.geometry.iloc[0].buffer(60))]
b = duckdb.connect().execute("select wkb from 'data/raw/overture/buildings_sector22.parquet'").df()
B = gpd.GeoSeries.from_wkb([bytes(x) for x in b.wkb], crs=4326).to_crs(32643); B = B[B.intersects(S.geometry.iloc[0].buffer(40))]
C = {"commercial": "#7a9cc6", "public building": "#d98c7a", "public space": "#a9cf9b", "residential plot": "#f2d58a"}
fig, a = plt.subplots(figsize=(14, 13.4), facecolor="white")
R.plot(ax=a, color="#c4c4c4", lw=.9, zorder=1)
for u, d in Z.groupby("use"): d.plot(ax=a, color=C[u], zorder=2)
P.plot(ax=a, color=C["residential plot"], edgecolor="#6b5a2b", lw=.35, zorder=3)
B.plot(ax=a, color="black", alpha=.16, zorder=4)
T.plot(ax=a, facecolor="none", edgecolor="#2f7d32", lw=.8, zorder=5)
for s, d in P.groupby("sheet"):
    c = d.union_all().centroid
    a.annotate(s, (c.x, c.y), ha="center", va="center", fontsize=15, weight="bold", zorder=6, bbox=dict(fc="white", ec="none", alpha=.8, pad=3))
x0, y0, x1, y1 = S.total_bounds; a.set_xlim(x0 - 40, x1 + 40); a.set_ylim(y0 - 40, y1 + 40); a.axis("off")
a.plot([x0, x0 + 200], [y0, y0], "k", lw=2); a.text(x0 + 100, y0 + 10, "200 m", ha="center")
a.legend(handles=[Patch(fc=v, label=k.capitalize()) for k, v in C.items()] + [Patch(fc="none", ec="#2f7d32", label="Protected trees, 1953"),
         Patch(fc="black", alpha=.16, label="Buildings today"), Patch(fc="#c4c4c4", label="Streets today")], loc="upper left", frameon=False, fontsize=11)
a.set_title("Sector 22 as zoned in February 1953, over today's streets and buildings", fontsize=16, loc="left")
fig.text(.02, .012, "Zoning sheets 22-A to 22-D, Department of Urban Planning. Streets © OpenStreetMap contributors. Buildings: Overture Maps. Blank areas are not zoned on these sheets.", fontsize=9, color="#555")
plt.tight_layout(rect=(0, .02, 1, 1)); plt.savefig("outputs/sector22_zoning.png", dpi=110)
