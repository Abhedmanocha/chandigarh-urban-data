"""Count live CTU buses per stop and hour, for comparing with the timetable.

Usage: python scripts/25_bus_counts.py MINUTES OUTPUT_DIR
Reads the live feed every 30 seconds and keeps only counts. Bus positions and number plates are never written,
because they belong to the operator. Live bus data: CTU, via reclaim.city (https://maps.reclaim.city/tricity/).
"""
import collections, csv, datetime, os, sys, time
import requests
from google.transit import gtfs_realtime_pb2

URL = "https://maps.reclaim.city/tricity/rt/vehicle_positions.pb"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
minutes, out = float(sys.argv[1]), sys.argv[2]
start = datetime.datetime.now(IST); end = time.time() + minutes * 60
at = {}                                             # trip -> (stop number, stop) last seen, in memory only
passes = collections.defaultdict(list)              # (date, hour, stop) -> times a bus moved on
trips = {}                                          # (date, trip) -> [route, first hour, stops passed]
slots = collections.defaultdict(list)               # 10 minute slot -> [(buses live, matched to a trip)]
polls = stale = errors = 0
last = None
while time.time() < end:
    t0 = time.time()
    try:
        m = gtfs_realtime_pb2.FeedMessage()
        r = requests.get(URL, timeout=20, headers={"User-Agent": "open-data-research/1.0"}); r.raise_for_status()
        m.ParseFromString(r.content); polls += 1
        ts = m.header.timestamp
        if ts == last or t0 - ts > 300:
            stale += 1
        else:
            last = ts; now = datetime.datetime.fromtimestamp(ts, IST); day = now.date().isoformat()
            fresh = [e.vehicle for e in m.entity if ts - e.vehicle.timestamp <= 300]
            slots[now.replace(minute=now.minute // 10 * 10, second=0, microsecond=0)].append((len(fresh), sum(bool(v.trip.trip_id) for v in fresh)))
            for v in fresh:
                k = v.trip.trip_id
                if not k: continue
                n, stop = v.current_stop_sequence, v.stop_id
                rec = trips.setdefault((day, k), [v.trip.route_id, now.hour, 0])
                if k in at and n > at[k][0]:
                    passes[day, now.hour, at[k][1]].append(ts); rec[2] += 1
                at[k] = (n, stop)
    except Exception as e:                          # a missed poll is counted, not fatal
        errors += 1; print(type(e).__name__, flush=True)
    time.sleep(max(1, 30 - (time.time() - t0)))

os.makedirs(out, exist_ok=True); tag = start.strftime("%Y-%m-%d_%H%M")
def write(name, head, rows):
    with open(f"{out}/{tag}_{name}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(head); w.writerows(rows)
write("slots", ["slot_ist", "polls", "buses_live_mean", "buses_on_trip_mean"],
      [[s.strftime("%Y-%m-%d %H:%M"), len(v), round(sum(a for a, _ in v) / len(v), 1), round(sum(b for _, b in v) / len(v), 1)] for s, v in sorted(slots.items())])
write("stops", ["date", "hour", "stop_id", "buses_seen", "longest_gap_min"],
      [[*k, len(v), round(max((b - a for a, b in zip(sorted(v), sorted(v)[1:])), default=0) / 60, 1) if len(v) > 1 else ""] for k, v in sorted(passes.items())])
write("trips", ["date", "trip_id", "route_id", "first_seen_hour", "stops_passed"], [[d, k, *v] for (d, k), v in sorted(trips.items())])
write("run", ["started_ist", "minutes", "polls", "unchanged_or_stale", "errors"], [[start.strftime("%Y-%m-%d %H:%M"), minutes, polls, stale, errors]])
print(tag, "polls", polls, "stale", stale, "errors", errors, "trips", len(trips), "stop passes", sum(map(len, passes.values())))
sys.exit(1 if polls == 0 else 0)
