# LogLink

*Mr Pilot Sir's LogLink: your airline schedule into LogTen in a couple of taps.*

Send your airline schedule to Claude and get back a link that loads the
flights into **LogTen Pilot Logbook**. Copy the link, paste it into Safari,
tap allow, done. Route, times, aircraft, tail, crew in the right seats, and
your own custom fields like credit time or trip number.

<!-- PHOTO: docs/images/hero.png
     Suggested: side by side, the schedule file in Claude on the left and the
     imported trip in LogTen on the right. -->

## Pick your airline

Each airline gets its own skill, because every airline's export looks
different. Download the zip for yours.

| Airline | Schedule it reads | Skill |
|---|---|---|
| SkyWest | Trip and monthly CSV exports (HH:MM or decimal), or a schedule screenshot | [README](airlines/skywest/README.md) · [download zip](dist/loglink-skywest.zip) · [no-AI web page](#dont-want-to-use-ai-use-the-web-page) |
| Kalitta Air | CrewAccess Trip Information PDF | [README](airlines/kalitta/README.md) · [download zip](dist/loglink-kalitta.zip) |
| Any other airline | Any CSV with one row per leg | [README](airlines/generic/README.md) · [download zip](dist/loglink-generic.zip) · [no-AI web page](#dont-want-to-use-ai-use-the-web-page) |

**Don't see yours?** Try the generic skill first. It asks which columns hold
what and remembers your answers. If you'd like a skill for your airline,
[open an issue](../../issues) and attach a sample export **with made-up
names, employee numbers and flights**.

## Don't want to use AI? Use the web page

You can skip Claude entirely. The [`web/`](web) folder is a small web page
that does the same conversion inside your browser. Each airline has its own
page, so you can bookmark yours or add it to your Home Screen:

| Page | Address |
|---|---|
| Pick an airline | https://mrpilotsir.github.io/LogLink/web/ |
| SkyWest | https://mrpilotsir.github.io/LogLink/web/skywest/ |
| Any other airline (CSV) | https://mrpilotsir.github.io/LogLink/web/generic/ |

<!-- These addresses work once GitHub Pages is switched on (see For developers). -->

The web page reads CSV exports only, not screenshots; for a screenshot, use
the Claude skill. A CSV with a `Flown` column (`Y` on legs already flown)
puts those legs' times in Actual Out and In; every other leg gets scheduled
times.

1. Open your airline's page in Safari on your iPhone or iPad.
2. Tap **Share**, then **Add to Home Screen**. It now opens like an app and
   works with no signal.
3. Open **Your settings** once: your employee number (so you're left out of
   the crew list), how flight numbers look (OO1234 or 1234 on the SkyWest
   page), what your LogTen calls each aircraft, and whether to add flight
   attendants. They're saved on your phone, separately for each airline page.
4. Tap **Choose CSV files** and pick one trip, a handful of trips, or the
   monthly schedule. A leg that's in more than one file is only added once.
5. Tap **Open in LogTen** and allow the import.

**It's private by design.** There is no server: the page is plain HTML and
JavaScript, and the browser is told to block it from sending anything
anywhere. Try it: load the page, turn on airplane mode, then pick your CSV.
It still works.

### Local or Zulu times

- **SkyWest:** the exports show each airport's local time, so the SkyWest
  page always reads them as local.
- **Any other airline:** the page looks for a Z or "UTC" in the file and
  picks Zulu or local for you. If it guesses wrong, change **Times in the
  file are** to Local or Zulu.

Local times are turned into Zulu on your phone, using a built-in list of
about 8,000 airports, before anything goes to LogTen. That also lets the
page check each leg against the export's block time. If an airport isn't in
the list, the page tells you and puts those legs in a separate link marked
"local times". LogTen then converts them itself, using its own airport list
and, if it doesn't know the airport either, your default time zone in
LogTen. Check those legs after importing, or add the airport once under
**Extra airports** (for example `XYZ = KXYZ America/Chicago`) and build
again.

<!-- PHOTO: docs/images/web-page.png (the page with a loaded month)
     PHOTO: docs/images/web-add-to-home-screen.png -->

## What you need

- **LogTen Pilot Logbook** on iPhone, iPad or Mac.
- **Claude** (claude.ai, the Claude app, or Claude Code) with code execution
  turned on: Settings > Capabilities > **Code execution and file creation**.

## Install

1. Download your airline's zip from the table above. Don't unzip it.
2. In Claude, open **Customize > Skills**.
3. Click **+**, then **Create skill > Upload a skill**, and pick the zip.
4. Make sure the skill is switched on.

<!-- PHOTO: docs/images/claude-upload-skill.png
     Suggested: Customize > Skills with the upload option showing. -->

**Claude Code:** unzip it into `~/.claude/skills/` so you have
`~/.claude/skills/loglink-skywest/SKILL.md` (or your airline's name).

## Use it

1. Start a chat and attach your schedule file. Saying "make LogTen links" helps,
   but the file alone is usually enough.
2. The first time, Claude asks a few setup questions (next section).
3. Claude shows a table of the legs it found, then one or more links, each in
   its own box. Check the table.
4. Tap the copy button on a link, paste it into **Safari's address bar** (or a
   browser on your Mac) and go.
5. LogTen opens and asks to import. Allow it.

<!-- PHOTO: docs/images/claude-links.png  (the summary table and a link box)
     PHOTO: docs/images/safari-paste.png  (link pasted in Safari)
     PHOTO: docs/images/logten-import-prompt.png  (LogTen asking to allow) -->

Long trips may come as two or three links. Paste each one.

**Sending the same trip again is safe.** Every leg gets a fixed key made from
its date, flight number and route, so a resent or changed trip updates those
legs instead of making copies. If a leg was rerouted, it gets a new key, so
delete the old one in LogTen yourself. Flights you've locked in LogTen are
never changed.

**Times you fly are yours to enter.** The skill fills scheduled Out and In,
and puts the schedule's block time in LogTen's Scheduled Total Time. You add
actual Out, Off, On and In in LogTen as usual, and Total Time comes from
those. (You can change this in the settings.)

**Several files at once.** Attach a few trips, or a monthly schedule plus
trips. A leg that's in more than one file is only added once.

## Your data and privacy

Handing your schedule to an AI can feel odd, so here is exactly what happens.

- **You can read everything Claude is told.** A skill is just a folder of
  plain text files. `SKILL.md` and `reference/workflow.md` are the
  instructions Claude follows, written in plain English. `scripts/build_links.py`
  is the code that builds the links. Open them in any text editor, or browse
  them right here on GitHub, before you install anything.
- **The script never goes online.** It uses only Python's built-in modules and
  a bundled airport list. It reads your file, builds the link and stops.
- **Your schedule goes to Claude like any file you attach to a chat.** It's
  covered by your own Claude account and its privacy settings (including
  whether your chats may be used to improve Claude), and you can delete the
  chat afterwards. The skill doesn't send it to the author of this repo or
  anywhere else.
- **The link stays on your device.** Claude builds it in the chat. When you
  paste it into Safari, it opens LogTen on that same device and goes nowhere
  else.
- **Your settings stay in your account.** Setup answers are saved in your own
  Claude memory, or in a `my-settings.toml` file that you keep.
- **You choose what goes into LogTen.** Crew names and employee numbers aren't
  needed for the flight itself. If you'd rather not include them, delete those
  columns before you share the file, or tell Claude to leave crew out.

### Rather keep it all on your computer?

SkyWest pilots can use the [web page](#dont-want-to-use-ai-use-the-web-page) on
their phone. For any airline, the same script runs on a Mac or PC without
Claude. You need Python 3.11 or
later; on Windows also run `pip install tzdata` once. Download the zip, unzip
it, open a terminal in the folder and run:

```bash
python3 scripts/build_links.py --config config.toml --settings airline.toml --input ~/Downloads/Trip_A1234_20260310_HHMM.csv --out links.md
```

Open `links.md`, copy a link and paste it into Safari. Your own settings go in
a `my-settings.toml` file next to `config.toml` (add
`--settings my-settings.toml`); `examples/sample-my-settings.toml` shows the
format. Nothing leaves your computer this way.

## First-time setup, and how the skill remembers

On the first run Claude asks a short list, each with its best guess, so you
can usually answer "all good":

1. You're in the crew list. Leave yourself out of the crew fields?
2. Are the times local or Zulu?
3. Flight numbers as `1234`, or with the airline's code, like `OO1234`?
4. What your LogTen calls each aircraft type (for example `CRJ9` or `CRJ-900`).
5. Add flight attendants as well as the Captain and First Officer? Names
   only, or name plus employee number?
6. Any custom fields you fill (optional, see below), for example the **trip
   / pairing number** or **Credit** time.

Deadheads are left out unless you ask for them (they go in as Positioning
entries). Duty times (on and off duty) aren't filled at all, so reserve and
standby days are left out too.

Claude saves your answers so you're never asked again. Where depends on how
you use Claude:

| You use | Where your settings go |
|---|---|
| claude.ai or the Claude app, memory on | A memory called **LogLink settings**. Nothing else to do. |
| claude.ai or the app, memory off | Claude hands you a small file, `my-settings.toml`. Either attach it each time, or add it to the skill folder, zip the folder again and re-upload it under Customize > Skills. |
| Claude Code | Claude writes `my-settings.toml` straight into the skill folder. |

To change something later, just say it: "my credit field is Custom Time 3
now". Claude updates the saved settings and confirms.

## Custom fields: find their names and numbers

LogTen lets you rename spare fields, like **Custom Time 1** renamed
**Credit**, or **Custom Note 1** renamed **Trip**. In the link they still go
by their number, so the skill needs to know which number you renamed.

### On a Mac

1. Open **LogTen > Settings**.
2. Pick the tab the field lives on: **Time**, **Duty**, **People**,
   **Landings**, **Operations** or **Notes**.
3. Open the **Custom** sub-tab (on Notes it's **Custom Notes**).
4. The list shows each slot in order, Custom 1, Custom 2 and so on, with the
   name you gave it. Click a slot to rename it, and tick its box to show it
   on your flights.

<!-- PHOTO: docs/images/mac-settings-custom-time.png
     Suggested: LogTen > Settings > Time > Custom, with Custom Time 1
     renamed "Credit". -->

### On iPhone or iPad

Open a flight, tap the **...** (Action) button, then **Configure fields** to
show, hide or reorder fields.

<!-- TODO: add the iPhone steps for renaming a custom field.
     PHOTO: docs/images/ios-configure-fields.png -->

### Not sure which number it is? Use the field finder

Ask Claude for a **field finder link**. It makes one test entry, dated today
with route TEST-TEST, that writes each slot's own number into it: a note field
shows `customNote4`, a time field shows `0:07` for Custom Time 7, a crew field
shows `Crew Custom 2`. Open it in LogTen, look at your renamed fields, tell
Claude what they show, then delete the test entry.

<!-- PHOTO: docs/images/field-finder.png (the test entry in LogTen) -->

### Common setups

| You want | LogTen field | Tell Claude |
|---|---|---|
| Credit time from the schedule | Custom Time 1, renamed "Credit" | "Put the Credit column in Custom Time 1" |
| Trip or pairing number | Custom Note 1, renamed "Trip" | "Put the pairing number in Custom Note 1" |
| A third pilot or check airman | a Custom crew slot | "Put the relief pilot in Crew Custom 1" |

## Where crew go

| Schedule role | LogTen field |
|---|---|
| Captain | PIC |
| First Officer | SIC |
| Relief pilots | Relief, Relief 2, 3, 4 |
| Flight attendants (optional) | Flight Attendant, 2, 3, 4 |

You can move any role to another slot, for example Captain into a custom
crew field if you log yourself as PIC. LogTen matches crew by name; if the
same person shows up twice in your People list, merge them in LogTen.

## Troubleshooting

- **Nothing happens when I paste the link.** Paste it in Safari's address bar,
  not the search box of another app, and make sure the whole link copied
  (use the copy button on the box).
- **A flight landed on the wrong day.** Some airlines date a leg that leaves
  after midnight with the day before. The skill moves it to the real date and
  lists it under "Check these". If it guessed wrong, tell Claude.
- **"Unknown airport" in Check these.** Tell Claude the right ICAO code once;
  it saves it with your settings. On the web page, add it under **Extra
  airports**.
- **Duplicates.** Usually from importing the same trip another way too (for
  example LogTen's own CSV import). Delete the extras; the skill's links won't
  make new ones.
- **Times off by hours.** The times are being read as local when they're Zulu,
  or the other way round. Tell Claude which they are.

## For developers

```
web/               The no-AI web pages, plain HTML and JavaScript
  index.html               Pick-your-airline page
  skywest/, generic/       One page per airline (each has its own settings)
  core.js                  The conversion, same rules as build_links.py
  app.js                   Page wiring; reads the airline from <body data-preset>
  airports.js              Made by build.py from shared/reference/airports.csv
shared/            Used by every airline skill
  scripts/build_links.py   Builds the links (Python 3, no extra packages)
  config.toml              Every setting, with comments
  reference/               Setup workflow, field cheat sheet, airport list
airlines/<name>/   One folder per airline
  SKILL.md                 What Claude reads: how this airline's schedule looks
  airline.toml             The airline's preset settings
  examples/                Made-up sample files and their output
  README.md                The page linked from the table above
build.py           Zips each airline skill into dist/ and writes web/airports.js
dist/              The zips people download
```

After changing anything, run `python3 build.py` and commit the new zips.

To put the web page online for free with GitHub Pages: on GitHub open the
repo's **Settings > Pages**, set **Source** to "Deploy from a branch", pick
`main` and `/ (root)`, and save. The page is then at
`https://mrpilotsir.github.io/LogLink/web/`. It needs https for the offline
part, which GitHub Pages gives you.

`web/core.js` and `build_links.py` should give the same entries for the same
file and settings. If you change a rule in one, change it in the other.

To add an airline: copy `airlines/generic` to `airlines/<name>`, change the
`name:` in `SKILL.md` to `loglink-<name>`, describe the export in
`SKILL.md`, put its column names and aircraft codes in `airline.toml`, add a
made-up example, run `python3 build.py`, and add a row to the table at the
top. Test it with:

```bash
cd dist/build/loglink-<name>
python3 scripts/build_links.py --config config.toml --settings airline.toml --input examples/<file>
```

Please keep real names, employee numbers and schedules out of the repo.

## Future ideas

- A Kalitta web page that reads the trip PDF.
- More airline pages, each with its own preset in `web/core.js`.
- A share sheet Shortcut that sends an export straight to the web page.
- More airlines. Send a made-up sample in an issue.
- Duty times (report and release). LogLink doesn't fill them today. If you'd
  like them, say so under [Report a problem](#report-a-problem).

## Report a problem

Something didn't import right, or your airline's file won't load? There are
two ways to tell me.

**1. The feedback form (easiest, no account needed).**
[Send feedback](FEEDBACK_FORM_URL). It asks:

- which airline,
- what went wrong, in a sentence or two,
- optionally, your CSV file. **Remove names and employee numbers first**
  (or swap them for made-up ones).

<!-- FEEDBACK_FORM_URL: replace with the Google Form or Formspree address. -->

**2. A GitHub issue (if you have a free GitHub account).**

1. Go to the [Issues tab](../../issues) at the top of this page.
2. Tap **New issue**.
3. Give it a short title, like "SkyWest monthly file shows wrong dates".
4. In the box below, say which airline, which page or skill you used, and
   what happened versus what you expected. A screenshot helps.
5. If you attach a file, **remove names, employee numbers and anything
   private first**. Issues are public.
6. Tap **Submit new issue**. You'll get an email when someone replies.

## Credits

- Link format and field names: Coradine's
  [LogTen Pro API](https://github.com/Coradine/LogTenProAPI) (CC BY 4.0).
- Airport codes and time zones: [mwgg/Airports](https://github.com/mwgg/Airports) (MIT).
- See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Not made by or affiliated with Coradine, Anthropic or any airline. Always
check imported flights against your own records.

## License

Copyright (C) 2026 MrPilotSir

LogLink is free software: you can redistribute it and/or modify it under the
terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version. It comes with no warranty. The full text is in [LICENSE](LICENSE)
(GPL-3.0).

In plain words: use it, share it and change it freely. If you share a changed
version, share its source under the same licence.

The bundled airport data ([mwgg/Airports](https://github.com/mwgg/Airports))
stays under its own MIT licence; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
