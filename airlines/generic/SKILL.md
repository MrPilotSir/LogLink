---
name: loglink-generic
description: Turn any airline schedule export (CSV, PDF, screenshot or text) into logten:// links that load the flights into LogTen Pilot Logbook. Use when a pilot shares a schedule for LogTen.
---

# LogLink (any airline)

Builds `logten://v2/addEntities` links from a pilot's schedule. The pilot
pastes a link into Safari (iPhone or iPad) or a browser on a Mac, and LogTen
asks them to allow the import. Nothing is imported until they do.

Needs code execution (claude.ai: Settings > Capabilities > Code execution and file creation).

Read `reference/workflow.md` before your first run. It covers settings,
first-time setup, saving answers, building and handing over links. Other files:

- `config.toml`: shared defaults with comments. `airline.toml`: this skill's preset (empty for generic).
- `scripts/build_links.py`: builds the links. Always use it; never hand-encode a link.
- `reference/legs-json.md`: the JSON to write when the schedule isn't a CSV.
- `reference/logten-fields.md`: LogTen's field names, crew slots and entry types.
- `reference/airports.csv`: IATA to ICAO codes and time zones, used by the script.
- `examples/`: a sample CSV with Zulu times and a DH column, and sample settings.

## Reading this airline's schedule

You don't know the format yet, so check it before building anything:

- **CSV:** run `--show-mapping`. If date, from, to or departure time isn't found, ask which column holds it and add that header under `[columns]` in the pilot's settings. Note whether a column marks deadheads, and whether any column holds the trip or pairing number.
- **Times:** decide local or Zulu from the file itself (a `Z` suffix, a "UTC" header, or block times that only line up one way across time zones). If you can't tell, ask.
- **Dates:** check whether the date is the departure date or the duty day. If a leg that leaves after midnight still has the day before's date, that's a duty-day date; the script handles it.
- **PDF, screenshot or text:** write a legs JSON as `reference/legs-json.md` describes. Show the pilot how you read the first day before building links for the whole trip.

Then follow `reference/workflow.md`. Once you've worked out a new airline's
format, save the column names and time setting in the pilot's settings so the
next run needs no questions.
