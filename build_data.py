"""Convert the unofficial BMRCL GTFS feed into the compact JSON the server reads.

Usage:
    python build_data.py                # downloads the latest feed from GitHub
    python build_data.py path/to/bmrcl.zip

Source feed: https://github.com/Vonter/bmrcl-gtfs (ODbL). Re-run this whenever
BMRCL opens a new section or changes the timetable or fares.
"""

from __future__ import annotations

import csv
import io
import json
import statistics
import sys
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

FEED_URL = "https://raw.githubusercontent.com/Vonter/bmrcl-gtfs/main/gtfs/bmrcl.zip"
OUT = Path(__file__).parent / "namma_metro.json"


def secs(t: str) -> int:
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


def load(zf: zipfile.ZipFile, name: str) -> list[dict]:
    with zf.open(name) as f:
        return list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")))


def build(feed: bytes) -> dict:
    zf = zipfile.ZipFile(io.BytesIO(feed))
    stops = load(zf, "stops.txt")
    routes = load(zf, "routes.txt")
    trips = {t["trip_id"]: t for t in load(zf, "trips.txt")}
    feed_info = load(zf, "feed_info.txt")[0]

    # --- stations (location_type 1) and their platforms -------------------
    parent = {s["stop_id"]: s["parent_station"] or s["stop_id"] for s in stops}
    platform_no = {s["stop_id"]: s["platform_code"] for s in stops}
    kannada = {
        r["record_id"]: r["translation"]
        for r in load(zf, "translations.txt")
        if r["table_name"] == "stops" and r["language"] == "kn"
    }
    stations = {
        s["stop_id"]: {
            "name": s["stop_name"],
            "name_kn": kannada.get(s["stop_id"], ""),
            "lat": round(float(s["stop_lat"]), 6),
            "lon": round(float(s["stop_lon"]), 6),
            "lines": [],
        }
        for s in stops
        if s["location_type"] == "1"
    }

    # --- trips -> patterns (same stops + same offsets) + start times -------
    rows_by_trip: dict[str, list[dict]] = defaultdict(list)
    for r in load(zf, "stop_times.txt"):
        rows_by_trip[r["trip_id"]].append(r)

    pattern_index: dict[tuple, int] = {}
    patterns: list[dict] = []
    services: dict[str, list[list[int]]] = defaultdict(list)  # service -> [start, pattern]
    run_times: dict[tuple, list[int]] = defaultdict(list)

    for trip_id, rows in rows_by_trip.items():
        rows.sort(key=lambda r: int(r["stop_sequence"]))
        trip = trips[trip_id]
        t0 = secs(rows[0]["departure_time"])
        seq = tuple(
            (r["stop_id"], secs(r["arrival_time"]) - t0, secs(r["departure_time"]) - t0)
            for r in rows
        )
        key = (trip["route_id"], trip["direction_id"], trip["trip_headsign"], seq)
        if key not in pattern_index:
            pattern_index[key] = len(patterns)
            patterns.append(
                {
                    "line": trip["route_id"],
                    "direction": int(trip["direction_id"]),
                    "headsign": trip["trip_headsign"],
                    "stops": [parent[s] for s, _, _ in seq],
                    "platforms": [platform_no[s] for s, _, _ in seq],
                    "arrive": [a for _, a, _ in seq],
                    "depart": [d for _, _, d in seq],
                }
            )
        services[trip["service_id"]].append([t0, pattern_index[key]])
        for (s1, _, d1), (s2, a2, _) in zip(seq, seq[1:]):
            run_times[(trip["route_id"], parent[s1], parent[s2])].append(a2 - d1)

    for starts in services.values():
        starts.sort()

    # --- lines: station order comes from the longest direction-1 pattern ---
    lines = {}
    for r in routes:
        rid = r["route_id"]
        full = max(
            (p for p in patterns if p["line"] == rid and p["direction"] == 1),
            key=lambda p: len(p["stops"]),
        )
        lines[rid] = {
            "name": f"{r['route_short_name']} Line",
            "color": "#" + r["route_color"],
            "stations": full["stops"],
        }
        for code in full["stops"]:
            stations[code]["lines"].append(rid)

    # --- edges: median run time between adjacent stations, per line --------
    edges = [
        {"line": line, "from": a, "to": b, "seconds": int(statistics.median(v))}
        for (line, a, b), v in sorted(run_times.items())
    ]

    # --- fares: token fare for every station pair --------------------------
    price = {f["fare_id"]: int(float(f["price"])) for f in load(zf, "fare_attributes.txt")}
    codes = sorted(stations)
    idx = {c: i for i, c in enumerate(codes)}
    matrix = [[0] * len(codes) for _ in codes]
    for r in load(zf, "fare_rules.txt"):
        matrix[idx[r["origin_id"]]][idx[r["destination_id"]]] = price[r["fare_id"]]

    # --- calendar: which timetable runs on which day -----------------------
    weekdays = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    by_weekday = {}
    for c in load(zf, "calendar.txt"):
        for i, d in enumerate(weekdays):
            if c[d] == "1":
                by_weekday[str(i)] = c["service_id"]
    exceptions = {
        r["date"]: r["service_id"]
        for r in load(zf, "calendar_dates.txt")
        if r["exception_type"] == "1"
    }
    peak = sorted(
        {
            (secs(t["start_time"]), secs(t["end_time"]))
            for t in load(zf, "timeframes.txt")
            if t["timeframe_group_id"] == "peak" and t["service_id"] == "weekday"
        }
    )

    return {
        "meta": {
            "feed_version": feed_info["feed_version"],
            "valid_from": feed_info["feed_start_date"],
            "valid_to": feed_info["feed_end_date"],
            "source": "https://github.com/Vonter/bmrcl-gtfs",
            "license": "ODbL 1.0 (c) Vonter, OpenStreetMap contributors; timetable and fares from BMRCL",
            "note": "Unofficial. Intermediate stop times are approximations and can be a couple of minutes off.",
        },
        "stations": stations,
        "lines": lines,
        "edges": edges,
        "transfer_stations": sorted(c for c, s in stations.items() if len(s["lines"]) > 1),
        "patterns": patterns,
        "services": services,
        "calendar": {"by_weekday": by_weekday, "exceptions": exceptions},
        "fares": {"codes": codes, "token": matrix, "peak_windows": [list(p) for p in peak]},
    }


def main() -> None:
    if len(sys.argv) > 1:
        feed = Path(sys.argv[1]).read_bytes()
    else:
        print(f"Downloading {FEED_URL}")
        with urllib.request.urlopen(FEED_URL, timeout=60) as r:
            feed = r.read()
    data = build(feed)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"Wrote {OUT.name}: {len(data['stations'])} stations, {len(data['lines'])} lines, "
        f"{sum(len(v) for v in data['services'].values())} trips, feed {data['meta']['feed_version']}"
    )


if __name__ == "__main__":
    main()
