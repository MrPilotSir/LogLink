# Legs JSON

When a schedule isn't a CSV the script already understands (a PDF, a
screenshot, pasted text), Claude reads it and writes this JSON, then runs the
script on it with `--input legs.json`.

```json
{
  "input_times": "zulu",
  "legs": [
    {"date": "2026-11-13", "kind": "deadhead", "flight": "UA1234", "from": "DTW", "to": "ANC",
     "dep_time": "2026-11-13 18:05", "arr_time": "2026-11-14 00:10"},
    {"date": "2026-11-14", "kind": "flight", "flight": "K4 123", "from": "ANC", "to": "ICN",
     "dep_time": "2026-11-14 09:30", "arr_time": "2026-11-14 18:45", "block": "9:15",
     "aircraft_type": "744",
     "crew": {"captain": "Pat Morgan", "first_officer": "Robin Chen", "relief": "Drew Patel; Kai Nguyen"}},
    {"date": "2026-11-16", "kind": "r2", "from": "ICN", "to": "ICN",
     "dep_time": "2026-11-16 05:00", "arr_time": "2026-11-16 10:00"}
  ]
}
```

- `input_times`: `"zulu"` or `"local"`. Overrides the settings for this file.
- `dep_time` / `arr_time`: full `YYYY-MM-DD HH:MM` whenever the document lets you work out the dates. Then no date guessing is needed.
- `kind`: `flight`, `deadhead`, or any name under `[flight_types]` in the settings (`reserve`, `standby`, `sim`, `training`, or an airline preset's own, like `r2`). Non-flying kinds (reserve, standby, Kalitta's R2) are left out, because LogLink doesn't fill duty times.
- `crew` roles match the `[crew]` tables in the settings: `captain`, `first_officer`, `relief`, `flight_attendant`. Several people in one role: separate with `;`.
- Optional: `flown` (`Y` when `dep_time` and `arr_time` are times already flown; they go in Actual Out and In only), `block`, `aircraft_type`, `tail`, `remarks`, `pairing`, plus any column name used by a `[[custom]]` entry.
- Leave out anything the document doesn't show. Never invent a time or a name.
