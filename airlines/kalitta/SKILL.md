---
name: loglink-kalitta
description: Turn a Kalitta Air CrewAccess Trip Information PDF into logten:// links that load the legs, deadheads and reserve days into LogTen Pilot Logbook. Use when a Kalitta pilot shares a trip PDF for LogTen.
---

# LogLink for Kalitta Air

Builds `logten://v2/addEntities` links from a CrewAccess "Trip Information"
PDF. The pilot pastes a link into Safari (iPhone or iPad) or a browser on a
Mac, and LogTen asks them to allow the import. Nothing is imported until they
do.

Needs code execution (claude.ai: Settings > Capabilities > Code execution and file creation).

Read `reference/workflow.md` before your first run. It covers settings,
first-time setup, saving answers, building and handing over links. Other files:

- `config.toml` (shared defaults) and `airline.toml` (the Kalitta preset: Zulu times, R2 as Non Flying, equipment codes).
- `scripts/build_links.py`: builds the links. Always use it; never hand-encode a link.
- `reference/legs-json.md`: the JSON you write from the PDF.
- `reference/logten-fields.md`, `reference/airports.csv`.
- `examples/sample-legs.json`: a made-up trip in that JSON.

## Reading the trip PDF

All times in the PDF are UTC. Write one legs JSON entry per row you log, with
full `YYYY-MM-DD HH:MM` times and `"input_times": "zulu"`.

- **Dates:** the date on a duty's "Duty end" row is the UTC date of that duty's start. Walk the duty in order (duty start, each leg's Start then End, duty end); any time earlier than the one before it is on the next UTC day. The weekday on a flight row is the UTC weekday of that departure and confirms it.
- **Check your reading:** End minus Start should equal Block on every scheduled leg. If one doesn't, stop and show the pilot how you read that duty.
- **Kalitta legs:** flight number `K4 <number>` (for example `K4 123`), kind `flight`. Use the PDF's equipment code as `aircraft_type` if it shows one; `airline.toml` maps it to an ICAO type.
- **Deadheads:** rows shown as `DH 590` are Kalitta deadheads (`K4 590`); `DH UA6018` is another airline's flight (`UA6018`). A DH number with no carrier code is Kalitta, even with a letter suffix. Kind `deadhead`. Block shows `-`; leave it out.
- **R2 reserve rows:** kind `r2`, `from` and `to` the station, `dep_time` and `arr_time` the reserve window. Logged as Non Flying with on and off duty times.
- **Skip:** 1 in 7 rows (`PL-1IN7` or `1IN7`), LNGT ground transport rows, and the Cnx column. They aren't LogTen entries.
- **Crew:** the "Crew on trip" table lists everyone on the rotation, not who flew each leg, so don't put it in crew fields. Leave crew empty unless the pilot tells you who flew which leg.
- **Flown legs:** once a leg is flown the PDF may show actual block out and in. Only use them if the pilot's settings say `time_fields = "actual"` or `"both"`; otherwise log scheduled times.
- **Updated PDFs:** the company changes trips often. Sending the new PDF again updates legs whose date, flight and route are unchanged. A rerouted leg gets a new key, so tell the pilot which old legs to delete in LogTen if they were already imported.

Good first-setup questions for Kalitta pilots: what their LogTen calls the
747 (for example `B744` or `B-747-4`), whether R2 days go in as Non Flying or
Airport Reserve, and whether they log deadheads.

Then follow `reference/workflow.md`.
