# Namma Metro MCP

An MCP server for Bengaluru's Namma Metro: route planning, fares, next trains and
first/last trains. No API key, no network calls at runtime; everything is read
from `namma_metro.json`.

Covers the Purple, Green, Yellow and Pink (Kalena Agrahara to S.G. Palya) lines,
88 stations, feed version 2026-12-05.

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

## Install and run

Needs Python 3.10+.

```bash
pip install -r requirements.txt
python server.py          # stdio
python -m pytest -q       # optional: run the tests (pip install pytest)
```

### Claude Desktop / Cursor

Add to the client's MCP config (use absolute paths):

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

### Claude Code

```bash
claude mcp add namma-metro -- python /absolute/path/to/namma-metro-mcp/server.py
```

### Host it as a link (Vercel)

Gives you a URL anyone can add to Claude or ChatGPT, with nothing to install.

1. Push this repo to GitHub, then on vercel.com: **Add New → Project → Import** it.
   No settings to change; `vercel.json` routes every request to `api/index.py`.
2. Your server is at `https://<project>.vercel.app/mcp` (the bare domain shows an
   info message).
3. Add it:
   - **Claude**: Settings → Connectors → Add custom connector → paste the `/mcp` URL.
   - **ChatGPT**: Settings → Apps & Connectors → enable developer mode → create a
     connector with the `/mcp` URL, authentication "No authentication".

It runs stateless with JSON responses, which suits serverless; there is no auth
because every tool is a read-only lookup. To test the HTTP mode locally:
`uvicorn server:app --port 8000`, then connect a client to `http://localhost:8000/mcp`.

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
