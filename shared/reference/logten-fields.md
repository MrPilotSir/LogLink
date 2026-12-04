# LogTen field cheat sheet

From the LogTen Pro API by Coradine Aviation Systems
(https://github.com/Coradine/LogTenProAPI, version 2.0.2, licensed CC BY 4.0).
Only the fields this skill uses or that pilots commonly ask about are listed;
the full table is in that repository's README.

## Link format

```
logten://v2/addEntities?package=<URL-encoded JSON>
```

The JSON has `metadata` (application and version required; serviceID,
dateFormat, dateAndTimeFormat, timesAreZulu, shouldApplyAutoFillTimes,
addCrewUsingID optional) and `entities` (a list). Every entity needs
`"entity_name": "Flight"`. LogTen asks the user to confirm every import.

`flight_key` identifies a flight. Sending the same key again updates that
flight; a new key creates a new one. Flights marked locked in LogTen are never
changed.

Times: `timesAreZulu: true` (default) means date-time strings are UTC. With
`false`, LogTen uses the departure or arrival airport's time zone.

## Entry types (`flight_type`)

| Value | Type |
|---|---|
| 0 | Flight |
| 1 | Positioning (deadhead) |
| 2 | Non Flying |
| 3 | Simulator |
| 4 | Airport Reserve |
| 5 | Airport Standby |
| 6 | Home Reserve |
| 7 | Home Standby |

## Flight fields this skill fills

| Key | What |
|---|---|
| `flight_flightDate` | Date |
| `flight_flightNumber` | Flight number |
| `flight_from`, `flight_to` | Airports (ICAO by default) |
| `flight_scheduledDepartureTime`, `flight_scheduledArrivalTime` | Scheduled Out and In |
| `flight_actualDepartureTime`, `flight_actualArrivalTime` | Actual Out and In (only if you turn it on) |
| `flight_onDutyTime`, `flight_offDutyTime` | On and off duty (reserve, standby, non flying) |
| `flight_selectedAircraftType` | Type (ICAO type code preferred, created if new) |
| `flight_selectedAircraftID` | Tail number (created if new) |
| `flight_remarks` | Remarks |
| `flight_scheduledTotalTime` | Scheduled Total Time, from the export's block (`scheduled_block`) |
| `flight_totalTime` | Total time (only if you turn on `fill_total_time_from_block`) |
| `flight_key` | The skill's id for the leg |

## Crew slots

| Key | LogTen label |
|---|---|
| `flight_selectedCrewPIC` | PIC/P1 Crew |
| `flight_selectedCrewSIC` | SIC/P2 Crew |
| `flight_selectedCrewRelief` to `flight_selectedCrewRelief4` | Relief crew 1 to 4 |
| `flight_selectedCrewFlightEngineer` | Flight Engineer |
| `flight_selectedCrewPurser` | Purser |
| `flight_selectedCrewFlightAttendant` to `flight_selectedCrewFlightAttendant4` | Flight Attendants 1 to 4 |
| `flight_selectedCrewCommander` | Commander |
| `flight_selectedCrewInstructor`, `flight_selectedCrewStudent`, `flight_selectedCrewObserver`, `flight_selectedCrewObserver2` | Instructor, Student, Observers |
| `flight_selectedCrewCustom1` to `flight_selectedCrewCustom10` | Custom crew fields |

A crew value is the person's name. With `addCrewUsingID` the value is stored
as the person's ID instead.

## Custom fields

LogTen lets you rename these. The internal key never changes.

| Key | Kind | How many |
|---|---|---|
| `flight_customNote1` ... | Text | 10 |
| `flight_customTime1` ... | Time (send "H:MM") | 20 |
| `flight_customOp1` ... | Whole number | 20 |
| `flight_customTakeoff1` ... | Whole number | 10 |
| `flight_customLanding1` ... | Whole number | 10 |
| `flight_customCapacity1` ... | Yes or no (Duty checkboxes) | 20 |
| `flight_selectedCrewCustom1` ... | Person | 10 |
