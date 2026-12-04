# LogLink workflow (shared by every airline skill)

The airline's SKILL.md says how to read its schedule. This file covers the
rest: settings, first-time setup, building links and handing them over.

## Settings: four layers, later ones win

1. `config.toml`: shared defaults, every option explained in comments.
2. `airline.toml`: this airline's preset.
3. `my-settings.toml`: the pilot's own answers (in this skill folder, or attached to the chat).
4. Settings saved in Claude's memory under "LogLink settings".

Before the first question, look for layers 3 and 4. In claude.ai, search your
memory for "LogLink settings"; if found, write the TOML to a temp
`my-settings.toml` and pass it with `--settings`.

Always run the script like this (skip the files that don't exist):

```bash
python3 scripts/build_links.py --config config.toml --settings airline.toml --settings my-settings.toml --input <file> [--input <another file>]
```

## First-time setup

Run it when there are no personal settings yet (no `[me]`, no custom fields,
nothing in memory). If the pilot says "skip" or "just do it", use the
defaults and say in one line what that means (they may appear in their own
crew list, custom fields stay empty).

Look at the file first so the questions are specific (`--show-mapping` for a
CSV). Ask in ONE message, numbered, each with your best guess so the pilot
can answer "all good" or fix one line. Ask only what applies:

1. **You in the crew list:** "Your export lists you as `<id> <name>` in the `<role>` column. Leave you out of the crew fields (usual), or fill your name in?"
2. **Times:** "Times look like airport local time (the block times only line up that way). Right?"
3. **Flight numbers:** "Log flight 1234 as `1234`, or with your airline's code as `OO1234`?" Use the preset's `flight_number_prefix` as your guess; for generic, ask for the airline's two-letter code if they want one. Sets `[import] flight_number_prefix` (`""` for numbers only).
4. **Aircraft types:** "I'll log `CR9` as `CRJ9`. What does your LogTen call each type?" Show the whole map from `airline.toml` as one list so they can fix any line (for example `CRJ-900`).
5. **Crew:** "Captain and First Officer go in PIC and SIC. Add flight attendants too?" (`[crew.flight_attendant] include = false` to leave them out.) "Names only, or name plus employee number?"
6. **Custom fields** (optional, many pilots skip this): "Do you fill any LogTen custom fields from your schedule? For example the trip or pairing number in a custom note, or credit time in a custom time field. Tell me the field's name in LogTen and its number (Custom Note 1, Custom Time 2...). Not sure of the number? I can make a one-entry field finder link."
7. **Deadheads:** off by default; don't ask. Turn them on only when the pilot asks to log them (`[import] include_deadheads = true`, as Positioning entries).

Block time from the export goes in LogTen's Scheduled Total Time by default
(`scheduled_block`); their real Total Time comes from the actual times they
enter after flying. Mention it in one line; don't ask.

Turn the answers into TOML with the same keys as `config.toml`, writing only
what differs (see `examples/sample-my-settings.toml` if this skill has one).
Field numbers map like this:

| In LogTen | Key |
|---|---|
| Custom Time N | `flight_customTimeN` (add `as = "time"`) |
| Custom Note N | `flight_customNoteN` |
| Custom crew N | `flight_selectedCrewCustomN` |
| Custom Operation N | `flight_customOpN` |
| Custom Takeoff / Landing N | `flight_customTakeoffN` / `flight_customLandingN` |
| Custom Duty checkbox N | `flight_customCapacityN` (true or false) |

A custom field can take a column (`column = "Credit"`), fixed text
(`value = "Line 12"`) or a pattern (`value = "{pairing}"`, `"{flight}"`).

### Field finder

If the pilot doesn't know a field's number, run
`build_links.py --config config.toml --probe` and give them the link. It
makes one test entry dated today, route TEST-TEST, that writes each slot's own
number into it: a note field shows `customNote4`, a time field shows `0:07`
for Custom Time 7, a crew field shows `Crew Custom 2`. They tell you what
their renamed fields show, then delete the test entry.

### Saving the answers (how the skill "updates itself")

Save so the pilot is never asked again, and say in one line where:

- **Claude Code**, or any setup where the skill folder is writable: write `my-settings.toml` in this skill folder.
- **claude.ai with memory on:** save one memory named "LogLink settings" holding the TOML text. Read it back at the start of every run.
- **Otherwise, or as a backup:** hand over `my-settings.toml` as a file: "Put this in the skill folder, zip it again and re-upload it under Customize > Skills, or just attach it next time."

When the pilot changes a setting later ("my credit field is Custom Time 3"),
update the saved settings the same way and confirm the change in one line.

## Building the links

- Several files at once (a few trip CSVs, or a monthly file plus trip files): pass `--input` once per file. A leg found in more than one file is kept once, the copy with the most filled in.
- Only legs not already in LogTen. If part of the trip is logged already, ask from which date and pass `--from-date YYYY-MM-DD`.
- Each leg gets a stable key (date, flight, route), so sending a changed trip again updates those legs instead of duplicating them. The key uses the flight number without `flight_number_prefix`, so turning the prefix on or off later updates legs too. Never change `key_template` or `key_prefix` on your own.
- Fill scheduled times only, unless the settings say `time_fields = "actual"` or `"both"`. Pilots enter actual Out, Off, On and In themselves.
- If the script errors, show the error line and fix the input or the settings. Never write links by hand.

## Handing them over

Show the pilot:

1. The summary table from the output.
2. Each link in its own code block, exactly as printed, so the copy button takes the whole thing.
3. Everything under "Check these", in plain words (a leg that leaves after midnight is dated the next day; a block mismatch means a time or airport code may be off).
4. One line: "Copy the link, paste it into Safari's address bar and go. LogTen asks you to allow the import."

## Privacy

Keep the pilot's schedule, crew names and employee numbers in this
conversation and their own settings. Never put real names or numbers into
examples or anything published.
