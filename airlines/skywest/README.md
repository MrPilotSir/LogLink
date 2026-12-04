# LogLink for SkyWest

[Download loglink-skywest.zip](../../dist/loglink-skywest.zip) and
install it as the [main README](../../README.md#install) shows.

Rather not use AI? The [web page](../../README.md#dont-want-to-use-ai-use-the-web-page)
does the same thing on your phone, offline.

## What it reads

The trip CSV you can export for a pairing, and the monthly schedule CSV.
Both have the same columns:

```
Flight,Date,A/C Type,Tail,Origin,Dest,Depart,Arrive,Block,Credit,Captain,First Officer,Flight Attendant
```

Both versions work, the one with HH:MM block and credit and the one with
decimal hours. The file name doesn't matter, but if it looks like
`Trip_A1234_20260310_HHMM.csv`, the skill picks up the pairing number
(`A1234`) from it. Load several trips, or the month plus trips, in one go;
a leg in more than one file is added once.

<!-- PHOTO: docs/images/skywest-export.png (where to export the trip CSV) -->

**Only have a screenshot?** You can also send Claude a screenshot of a
pairing from SkedPlus+ (the Pairing Details page). Claude reads the flights
off the picture, skips show, ready, reserve and standby rows, picks up the
crew from the crew table, shows you what it read so you can check it, and
then builds the link. Bold (flown) times go in as Actual Out and In. For legs
not flown yet, Claude asks whether to add them with their scheduled times. A screenshot also shows your deadheads, which the CSV
leaves out; say if you want them logged as Positioning entries. A deadhead
marked `CREWCXL` was cancelled, so it's left out. If you rode a different
flight home instead, that flight isn't in SkedPlus+: add it in LogTen by
hand, or give Claude the flight, times and route. The CSV is still the most
reliable, because nothing has to be read off an image, so use it when you
can.

## What it does with it

- **Times:** reads them as airport local time and converts them to Zulu for LogTen.
- **After-midnight legs:** the export dates a leg by its duty day, so a leg leaving at 00:30 still shows the day before. The skill moves it to the real date and tells you.
- **Flight number:** `OO1234` by default, or just `1234` if you prefer. The `*` on star flights is dropped.
- **Block:** goes in LogTen's Scheduled Total Time. Your real Total Time comes from the actual times you enter.
- **Crew:** Captain to PIC, First Officer to SIC. Flight attendants are optional (the export can put two in one cell; the skill splits them). You're left out of the crew list once you tell it your employee number.
- **Aircraft:** CRJ becomes CRJ2, CR5 and CR7 become CRJ7, CR9 becomes CRJ9, E75 becomes E75L. Change any of these to match what your LogTen calls the type (CRJ-200, CRJ5...). When the CRJ450 shows up (maybe as CR4), add it.
- **Trip number:** can go in a custom note, for example Custom Note 1 renamed "Trip". The monthly file has no trip numbers.
- **Credit:** left out; it's pay information, not logbook time. You can still put it in a custom time field if you want it.

The export has no deadheads. If you want one logged, give Claude the flight,
route and times and it adds it.

## Example

[`examples/`](examples) has a made-up trip in both export styles, a made-up
monthly schedule, a sample settings file, and the output for
[the trip](examples/sample-output.md) and for
[the month plus the trip together](examples/sample-output-monthly.md).
