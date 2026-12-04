# LogLink for Kalitta Air

[Download loglink-kalitta.zip](../../dist/loglink-kalitta.zip) and
install it as the [main README](../../README.md#install) shows.

## What it reads

The **Trip Information** PDF from CrewAccess. Attach it to the chat as is.

## What it does with it

- **Times:** the PDF is in UTC, and so are the links. Claude works out the right UTC date for each leg and checks that End minus Start matches Block.
- **Flights:** logged as `K4 123` style flight numbers. Equipment codes like `744` become `B744`; tell Claude if your LogTen calls it something else, like `B-747-4`.
- **Deadheads:** logged as Positioning entries. `DH 590` is a Kalitta deadhead (`K4 590`); `DH UA6018` keeps the other airline's flight number.
- **R2 reserve days:** logged as Non Flying entries with on and off duty times. You can switch them to Airport Reserve.
- **Skipped:** 1 in 7 days, ground transport rows and the Cnx column.
- **Crew:** the PDF's crew table covers the whole trip, not each leg, so crew fields stay empty unless you tell Claude who flew which leg.
- **Changed trips:** send the new PDF. Legs with the same date, flight and route are updated in place; Claude tells you which old legs to delete if a leg moved.

## Example

[`examples/`](examples) has a made-up trip in the format Claude writes from
the PDF, and the [output](examples/sample-output.md) it produces.
