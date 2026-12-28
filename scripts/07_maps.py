"""Overview maps for the README."""
from pathlib import Path
import geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
rd = lambda n: gpd.read_file(ROOT / f"data/derived/{n}.geojson").to_crs(32643)
lu, s, r, c = rd("land_use_map_existing"), rd("sectors"), rd("roads_osm"), rd("cycle_infrastructure_osm")
ut = gpd.read_file(ROOT / "data/raw/boundaries/Chandigarh_Boundary.geojson").to_crs(32643)
LU = {"residential": "#fbe88a", "commercial": "#2f7fe0", "commercial wholesale": "#173fa8", "industrial and IT park": "#c98ae8",
      "public and semi-public": "#b8402a", "organised open space": "#3aa835", "forest": "#47723a", "agriculture": "#b5d35c",
      "water": "#5cc4ea", "transport node": "#9a9a9a", "road": "#ffffff"}


def frame(title, note):
    f, a = plt.subplots(figsize=(10, 10.4)); a.set_axis_off(); a.set_aspect("equal")
    a.set_title(title, loc="left", fontsize=15, weight="bold"); f.text(0.13, 0.085, note, fontsize=8, color="#555")
    return f, a


def label(a):
    for x in s.itertuples():
        if len(x.sector) < 4:
            pt = x.geometry.representative_point()
            a.text(pt.x, pt.y, x.sector, fontsize=6.5, ha="center", va="center", color="#222")


(ROOT / "outputs").mkdir(exist_ok=True)
f, a = frame("Chandigarh: land use as drawn in Master Plan 2031", "Polygons traced from the Department of Urban Planning's Existing Land Use Plan. Boundary: India Geodata (CC BY-SA 2.5 IN).")
lu.plot(ax=a, color=lu.land_use.map(LU)); ut.boundary.plot(ax=a, color="#333", lw=.8); label(a)
a.legend(handles=[Patch(fc=v, ec="#999", lw=.4, label=k) for k, v in LU.items()], loc="lower left", fontsize=7.5, frameon=False)
f.savefig(ROOT / "outputs/land_use.png", dpi=150, bbox_inches="tight"); plt.close(f)

f, a = frame("Chandigarh: main roads and cycle tracks", "Roads and cycle tracks © OpenStreetMap contributors (ODbL). V2 as named in Master Plan 2031; V3 inferred from sector edges.")
ut.plot(ax=a, color="#f6f5f1", ec="#333", lw=.8)
r[r.road_group.isin(["collector", "local"])].plot(ax=a, color="#d5d2c8", lw=.35)
r[(r.road_group == "arterial") & r.v_class.isna()].plot(ax=a, color="#8d8a80", lw=.9)
r[r.v_class == "V3"].plot(ax=a, color="#6b6b6b", lw=1.1); r[r.v_class == "V2"].plot(ax=a, color="#111", lw=2)
c[c.kind == "track"].plot(ax=a, color="#d9480f", lw=1.5); c[c.kind == "lane"].plot(ax=a, color="#1c7ed6", lw=1.5); label(a)
L = lambda col, w, t: Line2D([], [], color=col, lw=w, label=t)
a.legend(handles=[L("#111", 2, "V2 avenue"), L("#6b6b6b", 1.1, "V3 sector road (inferred)"), L("#8d8a80", .9, "other arterial"), L("#d5d2c8", 1, "collector or local street"),
                  L("#d9480f", 1.5, "cycle track"), L("#1c7ed6", 1.5, "painted cycle lane")], loc="lower left", fontsize=8, frameon=False)
f.savefig(ROOT / "outputs/roads_cycle.png", dpi=150, bbox_inches="tight")
