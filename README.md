<p align="center">
  <img src="assets/banner.svg" width="100%" alt="Animated banner: a commuter on a Namma Metro platform asks their phone for a route, the screen shows the Purple Line from Indiranagar to Majestic, and the metro departs">
</p>

# Namma Metro MCP (unofficial)

An MCP server for Bengaluru's Namma Metro: route planning, fares, next trains and
first/last trains. No API key, no network calls at runtime; everything is read
from `namma_metro.json`.

Covers the Purple, Green, Yellow and Pink (Kalena Agrahara to S.G. Palya) lines,
88 stations, feed version 2026-12-05.

## Use it: one link, nothing to install

**`https://nammametromcp.vercel.app/mcp`**

- **Claude** (web, desktop, mobile): Settings → Connectors → Add custom connector → paste the link.
- **ChatGPT**: Settings → Apps & Connectors → Advanced → turn on developer mode → Create → paste the link, authentication "No authentication".
- **Claude Code**: `claude mcp add --transport http namma-metro https://nammametromcp.vercel.app/mcp`

Then just ask: *"How do I get from Indiranagar to Electronic City at 6pm?"*

## Tools

| Tool | What it answers |
|---|---|
| `plan_journey(origin, destination, depart_at?, date?)` | "How do I get from Indiranagar to Electronic City?" Legs, platforms, interchanges, time, next trains, fare |
| `get_fare(origin, destination, at?, date?)` | Token/QR fare and smart card fare (5% off peak, 10% off-peak) |
| `next_trains(station, towards?, at?, date?, limit?)` | Next scheduled departures, optionally only trains reaching a given station |
| `first_and_last_trains(station, date?)` | First and last train per direction for that day's timetable |
| `search_stations(query, limit?)` | Fuzzy station lookup |
| `nearest_stations(latitude, longitude, limit?)` | Closest stations to a point |
| `list_lines()` | Lines with stations in order, plus data version |

Station arguments accept everyday names (`Majestic`, `MG Road`, `KR Puram`,
`Silk Board`), official names, or station codes. Times are IST, 24-hour.

## Run it locally

Needs Python 3.10+.

```bash
pip install -r requirements.txt
python server.py          # stdio
python -m pytest -q       # optional: run the tests (pip install pytest)
```

For Claude Desktop or Cursor, add to the client's MCP config (absolute path):

```json
{
  "mcpServers": {
    "namma-metro": {
      "command": "python",
      "args": ["/absolute/path/to/namma-metro-mcp/server.py"]
    }
  }
}
```

## Host your own copy (Vercel)

Import this repo on vercel.com (**Add New → Project**); no settings to change, as
`vercel.json` routes every request to `api/index.py`. Your server is then at
`https://<project>.vercel.app/mcp`. It runs stateless with JSON responses and no
auth, since every tool is a read-only lookup. To try the HTTP mode locally:
`uvicorn server:app --port 8000`, then connect to `http://localhost:8000/mcp`.

## Updating the data

When BMRCL opens a section or changes timetables or fares:

```bash
python build_data.py      # downloads the latest feed and rewrites namma_metro.json
```

Add everyday names for any new stations to `ALIASES` in `metro.py`.

## Files

- `server.py`: the MCP tools (thin wrappers), plus `app` for HTTP hosting
- `api/index.py`, `vercel.json`: Vercel entry point and routing
- `metro.py`: station lookup, routing, fares, timetable logic (no MCP imports)
- `build_data.py`: GTFS feed to `namma_metro.json`
- `test_metro.py`: tests

## Accuracy

- The timetable is unofficial. BMRCL publishes terminal timings only, so
  intermediate stop times are estimates and can be a couple of minutes off.
  Short-loop trains may differ from what runs on the day.
- Fares are the slabs in force since 9 February 2025 (10 to 90 rupees).
- Journey time counts each interchange as 5 minutes (`TRANSFER_SECONDS` in `metro.py`).
- There is no live running status; BMRCL does not publish a real-time feed.

## Data and licence

Data: [Vonter/bmrcl-gtfs](https://github.com/Vonter/bmrcl-gtfs), licensed ODbL 1.0,
built from OpenStreetMap and timetables published by BMRCL. `namma_metro.json` is
a derived database and stays under ODbL: keep this attribution if you redistribute
it. This project is not affiliated with BMRCL.
