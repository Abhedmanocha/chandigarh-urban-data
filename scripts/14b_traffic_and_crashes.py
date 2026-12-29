"""Published traffic counts, road capacity ratios and yearly crash totals, typed from the reports named in each row.

These are figures other people measured or compiled. Nothing here is counted or estimated by this project.
"""
import geopandas as gpd, pandas as pd
from shapely.geometry import Point
U = 32643
r = gpd.read_file("data/derived/roads_osm.geojson").to_crs(U)


def crossing(a, b):
    """Middle of the place where two named roads meet."""
    A, B = (r[r.name == n].geometry.union_all().buffer(35) for n in (a, b))
    return A.intersection(B).envelope.centroid


J = "The Tribune, 17 Jul 2022, quoting the RITES interim report"; UJ = "https://www.tribuneindia.com/news/chandigarh/5-chandigarh-intersections-take-maximum-traffic-load-413144"
hb = gpd.GeoSeries([Point(76.83741, 30.70823)], crs=4326).to_crs(U).iloc[0]
rows = [("Tribune Chowk", "Purv Marg and Dakshin Marg", 12590, crossing("Purv Marg", "Dakshin Marg"), None),
        ("Gurdwara Chowk", "Sukhna Path and Dakshin Marg", 12061, crossing("Sukhna Path", "Dakshin Marg"), None),
        ("Transport Chowk", "Purv Marg and Madhya Marg", 11921, crossing("Purv Marg", "Madhya Marg"), None),
        ("Kisan Bhawan Chowk", "Dakshin Marg and Udyog Path, as printed", 10896, None, "The two roads printed in the article do not meet on the map, so it is not placed"),
        ("Housing Board Chowk", "Madhya Marg", 9510, hb, None)]
G = gpd.GeoDataFrame([dict(junction=a, roads=b, peak_hour_vehicles=n, note=t, source=J, url=UJ, geometry=g) for a, b, n, g, t in rows], crs=U).to_crs(4326)
G[G.geometry.notna()].to_file("data/derived/traffic_junction_counts_reported.geojson", COORDINATE_PRECISION=5)
G["longitude"] = [round(g.x, 5) if g else None for g in G.geometry]; G["latitude"] = [round(g.y, 5) if g else None for g in G.geometry]
G.drop(columns="geometry").to_csv("data/derived/traffic_junction_counts_reported.csv", index=False)

M = "Chandigarh Master Plan 2031, traffic chapter, page 11 (RITES 2009 study)"
pd.DataFrame([("Madhya Marg", None, "above 1"), ("Udyog Path", None, "above 1"), ("Vidya Path", .8, ""), ("Jan Marg", .8, ""), ("Sarovar Path", .8, ""), ("Sukhna Path", .8, ""), ("Udyan Path", .7, ""), ("Himalaya Marg", .7, ""), ("Chandi Marg", .6, "")],
             columns=["road", "volume_to_capacity", "as_printed_if_no_number"]).assign(source=M).to_csv("data/derived/road_volume_capacity_2009.csv", index=False)

A = "The Tribune, 30 Aug 2026 (Chandigarh Traffic Police data)"; UA = "https://www.tribuneindia.com/news/chandigarh/460-dead-39-lakh-challans-issued-on-ut-roads-in-over-5-yrs/"
P = "6 Jan 2025"; Q = "MoRTH Road Accidents in India 2025, in The Tribune, 13 Dec 2026"
T = pd.DataFrame([(2021, "full year", 208, 94, 96, 172, None, None, ""), (2022, "full year", 237, 79, 83, 203, 23, None, P), (2023, "full year", 182, 64, 67, 171, 28, None, P),
                  (2024, "full year", 169, 72, 75, 133, 27, 7, P + "; early count, made when the year's deaths stood at 81"), (2025, "full year", 191, 83, 86, 157, 35, None, Q), (2026, "1 Jan to 16 Aug", 118, 49, 53, 96, None, None, "")],
                 columns=["year", "period", "crashes", "fatal_crashes", "deaths", "injured", "pedestrian_deaths", "cyclist_deaths", "road_user_source"])
for c in ("pedestrian_deaths", "cyclist_deaths"): T[c] = T[c].astype("Int64")
T.assign(source=A, url=UA, note=["", "", "Injured from The Tribune, 22 Jun 2024", "Crashes and injured from the road ministry report; an early 2025 article gave 78 fatal crashes and 81 deaths", "", "Part year"]).to_csv("data/derived/crash_totals_reported.csv", index=False)
print(G[["junction", "peak_hour_vehicles", "longitude", "latitude"]].to_string()); print(T.to_string())
