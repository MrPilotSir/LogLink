---
name: loglink-skywest
description: Turn SkyWest trip or monthly schedule CSVs, or a screenshot of the schedule, into logten:// links for LogTen Pilot Logbook. Use when a SkyWest pilot shares a trip, month or schedule screenshot.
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

## A screenshot instead of a CSV

Pilots may send a screenshot of a pairing from SkedPlus+ ("Pairing Details")
instead of the CSV. Tested on six real pairings (19 flight legs): every leg read off the
screenshots matched the CSV export field for field. How the page looks:

- A header line with the pairing number (for example `M1234A`), the pilot's
  employee number and name, base, aircraft and seat (`CA` or `FO`).
- One block per duty day. Its dark bar holds the day and date
  (`Thursday 12-11-2025`) and the report time.
- Leg rows, numbered 1, 2, 3 across the whole pairing, with columns Flight,
  Tail, A/C, Orig, Dest, Dep, Arr, Pax, Block, Credt, Miles, SCF, Dhd, Turn.
- Rows with no tail and a code in Flight such as `SHO`, `RDY`, `REF`, `SBY`,
  `CXL`, `FDP`, `XXRLS`, `ADJ` or `SAP` (usually the same airport both ends) are
  duty, reserve and release entries, not flights. Leave them out. Their Dhd
  column says `N` (or `O`).
- Flight numbers show the airline the flight is sold under (`DL4101`,
  `AA5005`, `UA5970`). For flights the pilot works, drop the letters and keep
  the number (`4101`); the pilot's OO or plain setting is applied later, as
  for the CSV.
- The Dhd column on a flight row: `N` (or `O`) is not a deadhead. `F`, or
  a six-character listing code (what the cell shows once the pilot taps
  the `F`), is a deadhead, with a 0:00 block (its credit still shows).
  Write it as `Y` in the Deadhead column. Never copy the code anywhere: not
  into a LogTen field, the CSV, notes, the confirmation table or your
  reply. It's a booking code.
- `CREWCXL` in Dhd means the deadhead was cancelled and not used. Leave it
  out of the CSV and list it in the confirmation as "cancelled deadhead,
  not logged". If the pilot rode a different flight instead (a later
  flight home that night, say), that flight isn't in SkedPlus+, so tell
  them to add it in LogTen by hand, or add it to the CSV if they give you
  the flight, times and route. A deadhead on another airline has no tail; one on a SkyWest
  aircraft shows the tail, aircraft and pax like any flight, so go by the
  Dhd value, not by a missing tail. Keep its flight number as shown, with the
  airline code (`UA3474`, `DL3650`), since that's the flight the pilot rode.
  The crew table lists each flight's working crew, never the deadheading
  pilot: a SkyWest-operated deadhead shows the crew who flew it, and a
  deadhead on Delta mainline or another carrier has no crew row at all.
  Neither is an error. Never put a deadhead's crew row into the legs.
- The CSV export leaves deadheads out, so a screenshot can have legs the
  CSV doesn't.
- A day's legs can run past midnight. A leg that leaves after midnight still
  sits under the day bar it started in (as in the CSV); keep that date and
  the script moves it.
- Colors follow the page's key: plain is scheduled, blue is estimated, bold
  is actual (flown, see step 2), pink is overridden. Pink credit is still credit (not used
  unless the pilot asked for it).
- Crew is in a separate "Crewmembers for Each Flight" table. Its rows carry
  the leg numbers from above (non-flight rows are skipped, so the numbers
  jump). Flight attendant cells hold up to three people on lines starting
  `FA:`, `FF:` and `FT:`. A green check (checked in) or `*` (first flight)
  in front of a name is not part of the name. The screenshot can list a
  third flight attendant the CSV leaves out.

Steps:

1. Read every flight leg, in the order shown, into the CSV columns: Flight,
   Date (the day bar's date, as MM/DD/YYYY), A/C Type, Tail, Origin, Dest,
   Depart, Arrive, Block, Credit, Captain, First Officer, Flight Attendant
   (people one after the other, `employee-number First Last`), Deadhead,
   Flown.
   Times are local, as in the CSV. Leave a cell blank when it isn't on the
   screen; never guess a tail, a time or a name. Keep the rows in the
   screenshot's order, because the after-midnight check compares each leg
   with the one before it.
   For a deadhead, put `Y` in Deadhead and leave Block, tail, aircraft and
   crew blank. Deadheads are left out unless the pilot has turned them on
   (`[import] include_deadheads = true`); don't ask, just say how many were
   left out and that they can turn them on.
2. Bold Dep and Arr times have been flown; plain times haven't yet. A
   screenshot taken mid-trip can have both.
   - Bold legs: put `Y` in a `Flown` column. They go in as Actual Out and
     In only, with no scheduled times. Don't ask.
   - Plain (not yet flown) legs: ask once, "Do you want to include these
     times as scheduled out and in?" On yes, keep them with `Flown` blank
     and they go in as scheduled times. On no, leave those legs out; the
     pilot can send a new screenshot once they've flown them.
   A blank Tail is normal before a flight is assigned an aircraft; leave it
   empty and don't flag it. Some layouts have no Dhd column; then no leg is
   a deadhead.
3. Show the pilot what you read as a short table (date, flight, route, out,
   in, block) and ask them to check it before you build anything. Digits like
   1 and 7 or 3 and 8 are easy to misread, and a wrong time lands in their
   logbook.
4. Once they confirm, write those rows to a CSV with the header above, named
   `Trip_<pairing>_<date>_HHMM.csv` so the pairing number is picked up, and
   run `scripts/build_links.py` on it as usual. Never hand-encode a link.
5. Mention once that the CSV export is the most reliable when they can get
   it.

Then follow `reference/workflow.md`.
