---
name: loglink-skywest
description: Turn SkyWest trip or monthly schedule CSVs into logten:// links that load the legs into LogTen Pilot Logbook. Use when a SkyWest pilot shares a trip, pairing or monthly CSV for LogTen.
---

# LogLink for SkyWest

Builds `logten://v2/addEntities` links from SkyWest schedule CSVs: a trip
(pairing) export, the monthly schedule export, or several at once. The pilot
pastes a link into Safari (iPhone or iPad) or a browser on a Mac, and LogTen
asks them to allow the import. Nothing is imported until they do.

Needs code execution (claude.ai: Settings > Capabilities > Code execution and file creation).

Read `reference/workflow.md` before your first run. It covers settings,
first-time setup, saving answers, building and handing over links. Other files:

- `config.toml` (shared defaults) and `airline.toml` (the SkyWest preset, already set up for the CSV below).
- `scripts/build_links.py`: builds the links. Always use it; never hand-encode a link.
- `reference/logten-fields.md`, `reference/airports.csv`, `reference/legs-json.md`.
- `examples/`: a made-up trip as an HH:MM export and a decimal export, a made-up monthly export, a sample `my-settings.toml`, and their output.

## The SkyWest CSV

```
Flight,Date,A/C Type,Tail,Origin,Dest,Depart,Arrive,Block,Credit,Captain,First Officer,Flight Attendant
```

- The trip export and the monthly export (`Schedule_<yyyymm>_HHMM.csv` or `..._Decimal.csv`) have the same columns. Several files can go in one run (`--input` once per file); legs in more than one file are kept once, preferring the trip file's copy (it carries the pairing number).
- Trip file names look like `Trip_<pairing>_<date>_HHMM.csv` or `..._Decimal.csv`, but can differ. The pairing number comes from the file name when it matches; if it doesn't and the pilot wants the trip number in a custom field, ask for it. The monthly file has no pairing number.
- Block and Credit are HH:MM in one export and decimal hours in the other. The script reads both from the values; the file name doesn't matter.
- Dates and times are airport local time. The Date column is the duty day, so a leg that leaves after midnight keeps the day before's date. The script moves it to the right day and lists it under "Check these".
- Crew cells are `employee-number First Last`. The Flight Attendant cell can hold two people one after the other; the script splits them on the employee numbers.
- A `*` in front of a flight number is a star flight, not a deadhead. The CSV has no deadhead legs; if the pilot wants deadheads logged, ask for them (flight, route, times) and add them in a legs JSON.
- Aircraft codes are `CRJ`, `CR5`, `CR7`, `CR9` (and `E75`). `airline.toml` maps them to ICAO types (CRJ to CRJ2, CR5 and CR7 to CRJ7, CR9 to CRJ9, E75 to E75L). Pilots name types differently in LogTen (CRJ2, CRJ-200, CRJ9...), so always confirm the map in setup. The CRJ450 (a converted CRJ200) may show up as `CR4`; if an unmapped code appears, ask what to call it and save it.
- Flight numbers get SkyWest's code `OO` in front by default (`OO1234`). Ask in setup whether they want that or numbers only.
- Credit is SkyWest pay information; it doesn't go into LogTen unless the pilot asks for it in a custom time field.
- Some Flight Attendant cells are blank. Captain goes in PIC and First Officer in SIC; flight attendants are optional (ask).

Good first-setup questions for SkyWest pilots: their employee number (to keep
them out of the crew list), OO1234 or 1234, what their LogTen calls each CRJ,
whether to add flight attendants, and whether they want the pairing number
in a custom note.

Then follow `reference/workflow.md`.
