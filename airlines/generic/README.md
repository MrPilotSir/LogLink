# LogLink for any airline

[Download loglink-generic.zip](../../dist/loglink-generic.zip) and
install it as the [main README](../../README.md#install) shows.

Use this one if your airline isn't in the [list](../../README.md#pick-your-airline).

## What it reads

Best: a **CSV** with one row per leg. Column names don't have to match
anything; the skill recognizes common ones (Date, Flight, From, To, Dep, Arr,
Block, Tail, Captain, FO and so on) and asks about the rest.

It can also read a **PDF, screenshot or pasted text** of your schedule. Claude
shows you how it read the first day before building the rest, so check it.

## First run

Besides the usual setup questions, Claude works out:

- which column holds what, if it isn't obvious,
- whether the times are local or Zulu,
- whether a column marks deadheads, and whether the date is the departure date or the duty day.

It saves all of that with your settings, so the next export goes straight
through.

## Example

[`examples/`](examples) has a made-up CSV with Zulu times and a deadhead
column, a sample settings file and the [output](examples/sample-output.md) it
produces.

If the generic skill works well for your airline, consider
opening an issue (see the [main page](../../README.md#pick-your-airline)) with a made-up sample so it can get its own skill.
