#!/usr/bin/env python3
"""
build_links.py: turn an airline schedule export into LogTen import links.

Reads a schedule (CSV, or a normalized JSON list of legs) plus your settings,
and writes one or more logten://v2/addEntities links. Paste a link into a
browser (Safari on iPhone or iPad, or a browser on a Mac with LogTen
installed) and LogTen asks you to confirm the import.

Usage:
    python3 build_links.py --config ../config.toml --input schedule.csv
    python3 build_links.py --config ../config.toml --settings ../airline.toml --settings my-settings.toml --input schedule.csv
    python3 build_links.py --config ../config.toml --input legs.json --out links.md
    python3 build_links.py --config ../config.toml --input schedule.csv --from-date 2026-03-24
    python3 build_links.py --config ../config.toml --input schedule.csv --show-mapping
    python3 build_links.py --config ../config.toml --probe

--settings adds TOML files whose values override config.toml, in order: the
airline preset (airline.toml) first, then your own my-settings.toml (which
Claude can also write out from its memory for each run).

The LogTen URL scheme is documented by Coradine Aviation Systems at
https://github.com/Coradine/LogTenProAPI (CC BY 4.0). Airport codes and time
zones in ../reference/airports.csv come from https://github.com/mwgg/Airports
(MIT License).
"""

import argparse
import csv
import io
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, unquote

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

try:
    import tomllib  # Python 3.11+
except ImportError:  # pragma: no cover
    try:
        import tomli as tomllib  # type: ignore
    except ImportError:
        sys.exit("Needs Python 3.11 or later (or the 'tomli' package) to read config.toml.")

HERE = os.path.dirname(os.path.abspath(__file__))
AIRPORTS_CSV = os.path.join(HERE, "..", "reference", "airports.csv")
LOGTEN_DATE = "%Y-%m-%d"
LOGTEN_DATETIME = "%Y-%m-%d %H:%M"
COMMON_DATE_FORMATS = [
    "%m/%d/%Y", "%Y-%m-%d", "%d%b%Y", "%d %b %Y", "%d-%b-%Y", "%m/%d/%y",
    "%d/%m/%Y", "%Y/%m/%d", "%b %d %Y", "%d.%m.%Y",
]
# A deadhead cell can hold F, a booking code or CREWCXL. Anything but a blank
# or a plain no counts as a deadhead, and the value itself is never kept.
FALSE_WORDS = {"", "n", "no", "o", "false", "0", "-", "none"}
# Reserve, standby and other non-flying entries: they would only carry duty
# times, which LogLink doesn't fill, so they are left out.
NON_FLYING_TYPES = (2, 4, 5, 6, 7)
# CREWCXL (or CXL) means the deadhead was cancelled and not used: left out.
CANCELLED_WORDS = {"crewcxl", "crew cxl", "cxl", "cancelled", "canceled"}
TYPE_NAMES = {0: "Flight", 1: "Deadhead", 2: "Non flying", 3: "Sim", 4: "Airport reserve",
              5: "Airport standby", 6: "Home reserve", 7: "Home standby"}


# ----------------------------------------------------------------- helpers

def norm(s):
    return re.sub(r"\s+", " ", str(s or "").strip()).lower()


def deep_merge(base, extra):
    """Values in extra win. Tables merge; lists (like [[custom]]) are replaced."""
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            deep_merge(base[k], v)
        else:
            base[k] = v
    return base


def find_column(headers, aliases):
    """Return the real header that matches one of the aliases (case-insensitive)."""
    lookup = {norm(h): h for h in headers}
    for alias in aliases or []:
        if norm(alias) in lookup:
            return lookup[norm(alias)]
    return None


def parse_date(text, preferred):
    text = str(text or "").strip()
    if not text:
        return None
    for fmt in ([preferred] if preferred else []) + COMMON_DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Could not read the date '{text}'. Set import.input_date_format in config.toml.")


def parse_clock(text):
    """'10:37', '1037', '10:37L', '1037Z' -> (hours, minutes) or None."""
    text = str(text or "").strip().upper().rstrip("LZ").strip()
    m = re.fullmatch(r"(\d{1,2}):?(\d{2})", text)
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if h == 24 and mi == 0:
        h = 0
    if h > 23 or mi > 59:
        return None
    return h, mi


def parse_full_datetime(text):
    text = str(text or "").strip().rstrip("Zz")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S",
                "%m/%d/%Y %H:%M", "%m/%d/%Y %H%M", "%d%b%Y %H%M"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def parse_duration_minutes(text):
    """Block or credit time -> minutes. A colon means hours:minutes ('2:35'),
    a decimal point means decimal hours ('2.58'), 3 or 4 digits mean hhmm."""
    text = str(text or "").strip()
    if not text:
        return None
    m = re.fullmatch(r"(\d+):(\d{2})", text)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    if re.fullmatch(r"\d*\.\d+", text):
        return round(float(text) * 60)
    if re.fullmatch(r"\d{3,4}", text):
        return int(text[:-2]) * 60 + int(text[-2:])
    return None


def hhmm(minutes):
    sign = "-" if minutes < 0 else ""
    minutes = abs(int(round(minutes)))
    return f"{sign}{minutes // 60}:{minutes % 60:02d}"


def at(day, clock):
    return datetime(day.year, day.month, day.day, clock[0], clock[1])


# ----------------------------------------------------------------- airports

class Airports:
    """IATA/ICAO codes and IANA time zones from reference/airports.csv."""

    def __init__(self, path):
        self.by_code = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    rec = (row["icao"], row["tz"])
                    self.by_code.setdefault(row["icao"], rec)
                    if row["iata"]:
                        self.by_code.setdefault(row["iata"], rec)

    def icao(self, code):
        rec = self.by_code.get(code)
        return rec[0] if rec else None

    def tz(self, code):
        rec = self.by_code.get(code)
        if not rec or ZoneInfo is None:
            return None
        try:
            return ZoneInfo(rec[1])
        except Exception:
            return None


# ----------------------------------------------------------------- crew

def clean_crew_name(raw, style, id_regex):
    """'104331 Pat Jones' -> 'Pat Jones', 'Pat Jones (104331)' or '104331'."""
    raw = re.sub(r"\s+", " ", (raw or "").strip())
    if not raw:
        return ""
    found = re.search(id_regex, raw) if id_regex else None
    emp_id = found.group(0) if found else ""
    name = re.sub(id_regex, "", raw).strip(" -,") if id_regex else raw
    name = re.sub(r"\s+", " ", name).strip()
    if style == "id":
        return emp_id or name
    if style == "name_id":
        return f"{name} ({emp_id})" if emp_id and name else (name or emp_id)
    return name or emp_id


def split_names(cell, separators, id_regex):
    """Split a cell that may hold several people. Splits on the separators, and
    also before each employee number, so '111 Ann Cole 222 Bo Diaz' -> 2 people.
    A '*' (first flight) or check mark (checked in) in front of a name is
    dropped: SkedPlus+ shows them, but they aren't part of the name."""
    parts = [re.sub(r"[*\u2713\u2714]", " ", cell or "")]
    for sep in separators or []:
        parts = [p for chunk in parts for p in chunk.split(sep)]
    out = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        ids = list(re.finditer(id_regex, p)) if id_regex else []
        if len(ids) > 1 and ids[0].start() == 0:
            cuts = [m.start() for m in ids] + [len(p)]
            out += [p[a:b].strip() for a, b in zip(cuts, cuts[1:]) if p[a:b].strip()]
        else:
            out.append(p)
    return out


def is_me(name_raw, me):
    if not name_raw:
        return False
    my_name = norm(me.get("name", ""))
    my_id = str(me.get("employee_id") or "").strip()
    text = norm(name_raw)
    return bool((my_id and re.search(rf"\b{re.escape(my_id)}\b", text)) or (my_name and my_name in text))


# ------------------------------------------------------------- read input

def load_rows(path, delimiter=None):
    """Returns (rows, kind, input_times_override)."""
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            return data["legs"], "json", data.get("input_times")
        return data, "json", None
    with open(path, encoding="utf-8-sig", newline="") as fh:
        text = fh.read()
    if not delimiter:
        try:
            delimiter = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|").delimiter
        except csv.Error:
            delimiter = ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    rows = [{(k or "").strip(): (v or "").strip() for k, v in row.items() if k is not None} for row in reader]
    rows = [r for r in rows if any(r.values())]
    return rows, "csv", None


def rows_to_legs(rows, cfg):
    """Map CSV rows to normalized legs using [columns], [crew] and [[custom]]."""
    if not rows:
        return [], {"columns": {}, "crew": {}, "custom": {}}
    headers = list(rows[0].keys())
    found = {field: find_column(headers, aliases) for field, aliases in cfg.get("columns", {}).items()}
    crew_found = {role: find_column(headers, rc["columns"])
                  for role, rc in cfg.get("crew", {}).items() if isinstance(rc, dict) and "columns" in rc}
    custom_found = {item["column"]: find_column(headers, [item["column"]])
                    for item in cfg.get("custom", []) if item.get("column")}
    legs = []
    for row in rows:
        def get(field):
            return row.get(found.get(field) or "", "")
        legs.append({
            "date": get("date"), "flight": get("flight"), "from": get("from"), "to": get("to"),
            "dep_time": get("dep_time"), "arr_time": get("arr_time"),
            "actual_out": get("actual_out"), "actual_in": get("actual_in"),
            "block": get("block"), "aircraft_type": get("aircraft_type"), "tail": get("tail"),
            "deadhead": get("deadhead"), "flown": get("flown"), "kind": get("kind"), "remarks": get("remarks"),
            "pairing": get("pairing"), "credit": get("credit"),
            "crew": {role: row.get(col, "") for role, col in crew_found.items() if col},
            "extra": {name: row.get(col, "") for name, col in custom_found.items() if col},
        })
    return legs, {"columns": found, "crew": crew_found, "custom": custom_found}


# ---------------------------------------------------------- times

class Clock:
    """Works out real departure and arrival moments for each leg, in order."""

    def __init__(self, cfg, airports, warnings):
        imp = cfg.get("import", {})
        self.local = imp.get("input_times", "local").lower() == "local"
        self.date_fmt = imp.get("input_date_format", "")
        self.check_block = imp.get("check_block", True)
        self.airports = airports
        self.warnings = warnings
        self.prev_arr = None  # previous leg's arrival (aware when the zone is known)

    def zone(self, code):
        if not self.local:
            return timezone.utc
        return self.airports.tz(code)

    def resolve(self, leg, frm, to, label):
        day = None
        dep_full = parse_full_datetime(leg.get("dep_time"))
        if dep_full:
            dep = dep_full
        else:
            day = parse_date(leg.get("date"), self.date_fmt)
            clock = parse_clock(leg.get("dep_time"))
            dep = at(day, clock) if (day and clock) else None
        if dep is None:
            if day is None:
                raise ValueError(f"{label}: no date or departure time.")
            return {"day": day, "dep": None, "arr": None, "dep_aw": None, "arr_aw": None, "block": None}

        zf, zt = self.zone(frm), self.zone(to)
        dep_aw = dep.replace(tzinfo=zf) if zf else None

        # Many schedules date every leg with the duty day's start date, so a leg
        # that departs after midnight still carries the day before's date. A leg
        # can't leave before the previous one arrived, so roll it forward a day.
        if not dep_full and self.prev_arr is not None:
            for _ in range(2):
                if self.prev_arr.tzinfo is not None:
                    behind = dep_aw is not None and dep_aw < self.prev_arr
                else:
                    behind = dep < self.prev_arr
                if not behind:
                    break
                dep += timedelta(days=1)
                dep_aw = dep.replace(tzinfo=zf) if zf else None
                self.warnings.append(f"{label}: departs after midnight, so it is dated "
                                     f"{dep.strftime(LOGTEN_DATE)} (the export says {leg.get('date')}).")

        block = parse_duration_minutes(leg.get("block"))
        arr = arr_aw = None
        arr_full = parse_full_datetime(leg.get("arr_time"))
        if arr_full:
            arr = arr_full
            arr_aw = arr.replace(tzinfo=zt) if zt else None
        else:
            clock = parse_clock(leg.get("arr_time"))
            if clock:
                options = [at(dep.date(), clock) + timedelta(days=n) for n in (0, 1, 2)]
                if dep_aw and zt:
                    def score(cand):
                        mins = (cand.replace(tzinfo=zt) - dep_aw).total_seconds() / 60
                        if mins <= 0:
                            return 10 ** 6
                        return abs(mins - block) if block is not None else mins
                    arr = min(options, key=score)
                    arr_aw = arr.replace(tzinfo=zt)
                elif block is not None:
                    # No time zones: pick the date whose implied zone shift is smallest.
                    arr = min(options[:2], key=lambda c: abs((c - dep).total_seconds() / 60 - block))
                elif options[0] >= dep or (dep - options[0]) <= timedelta(hours=6):
                    arr = options[0]
                else:
                    arr = options[1]

        if self.check_block and block is not None and dep_aw and arr_aw:
            mins = (arr_aw - dep_aw).total_seconds() / 60
            if abs(mins - block) > 5:
                self.warnings.append(f"{label}: the times give {hhmm(mins)} but the export's block is "
                                     f"{hhmm(block)}. Check the times or the airport codes.")
        if arr is not None:
            self.prev_arr = arr_aw if arr_aw else (arr if dep_aw is None else None)
        return {"day": dep.date(), "dep": dep, "arr": arr, "dep_aw": dep_aw, "arr_aw": arr_aw, "block": block}

    def actual(self, value, base_day, code, after=None):
        full = parse_full_datetime(value)
        z = self.zone(code)
        if full:
            return full, (full.replace(tzinfo=z) if z else None)
        clock = parse_clock(value)
        if not clock:
            return None, None
        t = at(base_day, clock)
        if after is not None and t < after:
            t += timedelta(days=1)
        return t, (t.replace(tzinfo=z) if z else None)


# ---------------------------------------------------------- build entities

def build_entity(leg, cfg, airports, clock, warnings):
    imp = cfg.get("import", {})
    time_fields = imp.get("time_fields", "scheduled").lower()

    flight_no = str(leg.get("flight", "") or "").strip()
    for ch in imp.get("strip_from_flight_number", ""):
        flight_no = flight_no.replace(ch, "")
    flight_no = flight_no.strip()
    # The key uses the number without the prefix, so switching the prefix on
    # or off later updates legs instead of making copies.
    key_flight = flight_no
    # Only plain numbers get the prefix; a number that already has an airline
    # code (a deadhead on UA3474) keeps it.
    if flight_no[:1].isdigit() and imp.get("flight_number_prefix"):
        flight_no = f"{imp['flight_number_prefix']}{flight_no}"

    ap_cfg = cfg.get("airports", {})
    overrides = ap_cfg.get("map", {})
    want_icao = ap_cfg.get("code_style", "icao").lower() == "icao"

    def code(raw):
        raw = str(raw or "").strip().upper()
        if raw in overrides:
            return overrides[raw], raw
        if want_icao and len(raw) == 3:
            icao = airports.icao(raw)
            if icao:
                return icao, raw
            warnings.append(f"Airport {raw}: no ICAO code found, sent as {raw}. Add it under [airports.map].")
        return raw, raw

    frm, frm_src = code(leg.get("from"))
    to, to_src = code(leg.get("to"))
    label = f"{leg.get('date', '')} {flight_no or leg.get('kind', '')} {frm_src}-{to_src}".strip()

    t = clock.resolve(leg, frm_src, to_src, label)
    day = t["day"]

    # --- kind of entry
    kind = norm(leg.get("kind", ""))
    dh_raw = norm(leg.get("deadhead", ""))
    types = cfg.get("flight_types", {})
    if kind in types:
        flight_type = int(types[kind])
    elif dh_raw not in FALSE_WORDS | CANCELLED_WORDS or kind in ("deadhead", "dh", "positioning"):
        flight_type, kind = int(types.get("deadhead", 1)), "deadhead"
    else:
        flight_type, kind = int(types.get("flight", 0)), kind or "flight"

    e = {"entity_name": "Flight", "flight_flightDate": day.strftime(LOGTEN_DATE), "flight_type": flight_type}
    if flight_no:
        e["flight_flightNumber"] = flight_no
    if frm:
        e["flight_from"] = frm
    if to:
        e["flight_to"] = to

    times = {}  # LogTen field -> (naive in input zone, aware); formatted later
    # Duty times are never filled (most pilots don't track them in LogTen);
    # non-flying rows are left out in main() for that reason.
    # A row marked flown (bold times on a SkedPlus+ screenshot) has real times
    # in Depart and Arrive: they go in Actual Out and In only.
    flown = norm(leg.get("flown", "")) not in FALSE_WORDS
    if flight_type not in NON_FLYING_TYPES and flown:
        times["flight_actualDepartureTime"] = (t["dep"], t["dep_aw"])
        times["flight_actualArrivalTime"] = (t["arr"], t["arr_aw"])
    elif flight_type not in NON_FLYING_TYPES:
        if time_fields in ("scheduled", "both"):
            times["flight_scheduledDepartureTime"] = (t["dep"], t["dep_aw"])
            times["flight_scheduledArrivalTime"] = (t["arr"], t["arr_aw"])
        if time_fields in ("actual", "both"):
            out = clock.actual(leg.get("actual_out"), day, frm_src)
            inn = clock.actual(leg.get("actual_in"), day, to_src, after=out[0])
            if time_fields == "actual":
                out = out if out[0] else (t["dep"], t["dep_aw"])
                inn = inn if inn[0] else (t["arr"], t["arr_aw"])
            times["flight_actualDepartureTime"] = out
            times["flight_actualArrivalTime"] = inn
        if t.get("block") is not None and kind == "flight":
            if imp.get("scheduled_block", True):
                e["flight_scheduledTotalTime"] = hhmm(t["block"])
            if imp.get("fill_total_time_from_block"):
                e["flight_totalTime"] = hhmm(t["block"])
    times = {k: v for k, v in times.items() if v and v[0] is not None}

    # --- aircraft
    ac_type = str(leg.get("aircraft_type", "") or "").strip()
    ac_type = cfg.get("aircraft_types", {}).get(ac_type, ac_type)
    on_board = kind == "flight" or imp.get("tail_on_deadheads")
    if ac_type and on_board:
        e["flight_selectedAircraftType"] = ac_type
    tail = str(leg.get("tail", "") or "").strip()
    if tail and on_board:
        e["flight_selectedAircraftID"] = tail

    # --- crew
    crew_cfg = cfg.get("crew", {})
    style = crew_cfg.get("name_style", "name")
    id_regex = crew_cfg.get("id_pattern", r"\b\d{4,8}\b")
    seps = crew_cfg.get("split_on", [";", "|", "/"])
    me = cfg.get("me", {})
    if kind == "flight" or crew_cfg.get("crew_on_deadheads", False):
        for role, rc in crew_cfg.items():
            if not isinstance(rc, dict) or rc.get("include", True) is False:
                continue
            raw = (leg.get("crew") or {}).get(role, "")
            if not raw:
                continue
            fields = rc.get("logten_fields") or ([rc["logten_field"]] if rc.get("logten_field") else [])
            slot = 0
            for name_raw in split_names(raw, seps, id_regex):
                if is_me(name_raw, me) and not me.get("include_self", False):
                    continue
                if slot >= len(fields):
                    warnings.append(f"{label}: more {role.replace('_', ' ')} names than LogTen slots; extra left out.")
                    break
                cleaned = clean_crew_name(name_raw, style, id_regex)
                if cleaned:
                    e[fields[slot]] = cleaned
                    slot += 1

    # --- custom fields and remarks
    for item in cfg.get("custom", []):
        field = item.get("logten_field")
        if not field:
            continue
        value = item.get("value")
        if isinstance(value, str) and "{" in value:
            fill = {k: (v if isinstance(v, str) else "") for k, v in leg.items()}
            fill.update(flight=flight_no, **{"from": frm, "to": to})
            try:
                value = value.format(**fill).strip()
            except (KeyError, IndexError):
                warnings.append(f"Custom field {field}: '{value}' names a field this file does not have.")
                value = None
        if value is None and item.get("column"):
            value = (leg.get("extra") or {}).get(item["column"], "") or leg.get(item["column"], "")
        if str(item.get("as", "")).lower() == "time" and value not in (None, ""):
            mins = parse_duration_minutes(value)
            value = hhmm(mins) if mins is not None else None
        if value not in (None, ""):
            e[field] = value
    remarks = str(leg.get("remarks") or "")
    if imp.get("remarks_template"):
        fill = {k: (v if isinstance(v, str) else "") for k, v in leg.items()}
        fill.update(remarks=remarks, flight=flight_no, **{"from": frm, "to": to})
        try:
            remarks = imp["remarks_template"].format(**fill).strip()
        except (KeyError, IndexError):
            warnings.append("remarks_template names a field this file does not have; remarks left as is.")
    if remarks:
        e["flight_remarks"] = remarks

    # --- key: the same leg always gets the same key, so a re-import updates it
    key_tpl = imp.get("key_template", "{prefix}{date}_{flight}_{from}-{to}")
    e["flight_key"] = key_tpl.format(
        prefix=imp.get("key_prefix", ""), date=day.strftime(LOGTEN_DATE),
        flight=(key_flight or kind.upper()).replace(" ", ""), kind=kind, **{"from": frm, "to": to},
    )
    return e, times, (t["dep_aw"] or t["dep"] or datetime.combine(day, datetime.min.time()))


def metadata(cfg, zulu):
    app = cfg.get("app", {})
    imp = cfg.get("import", {})
    md = {
        "application": app.get("application", "LogLink"),
        "version": str(app.get("version", "1.0")),
        "dateFormat": "yyyy-MM-dd",
        "dateAndTimeFormat": "yyyy-MM-dd HH:mm",
        "timesAreZulu": bool(zulu),
    }
    if app.get("service_id"):
        md["serviceID"] = app["service_id"]
    if imp.get("apply_autofill"):
        md["shouldApplyAutoFillTimes"] = True
    if cfg.get("crew", {}).get("name_style") == "id":
        md["addCrewUsingID"] = True
    return md


def make_link(entities, md):
    package = json.dumps({"metadata": md, "entities": entities}, separators=(",", ":"), ensure_ascii=False)
    link = "logten://v2/addEntities?package=" + quote(package, safe="")
    # Round trip check: the link must decode back to the same JSON.
    assert json.loads(unquote(link.split("package=", 1)[1])) == json.loads(package)
    return link


def print_probe(cfg):
    """One throwaway entry that labels every custom slot with its own number."""
    e = {
        "entity_name": "Flight", "flight_key": "loglink-field-finder", "flight_type": 2,
        "flight_flightDate": datetime.now().strftime(LOGTEN_DATE), "flight_from": "TEST", "flight_to": "TEST",
        "flight_remarks": "Field finder test entry from the LogLink skill. Delete it when you are done.",
    }
    for n in range(1, 11):
        e[f"flight_customNote{n}"] = f"customNote{n}"
        e[f"flight_selectedCrewCustom{n}"] = f"Crew Custom {n}"
        e[f"flight_customTakeoff{n}"] = n
        e[f"flight_customLanding{n}"] = n
    for n in range(1, 21):
        e[f"flight_customTime{n}"] = f"0:{n:02d}"
        e[f"flight_customOp{n}"] = n
    print("# Field finder link", "",
          "Import this one test entry, open it in LogTen, and read your renamed fields:",
          "- a note field showing customNote4 is flight_customNote4",
          "- a time field showing 0:07 is flight_customTime7",
          "- a crew field showing Crew Custom 2 is flight_selectedCrewCustom2",
          "- an operations, takeoff or landing field showing 5 is number 5 of its kind",
          "Then delete the test entry (it is dated today, route TEST-TEST).", "",
          "```", make_link([e], metadata(cfg, True)), "```", sep="\n")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Build LogTen import links from a schedule export.")
    ap.add_argument("--config", required=True, help="config.toml from the skill folder")
    ap.add_argument("--settings", action="append", default=[],
                    help="TOML file whose values override config.toml. Repeat it: airline.toml, then my-settings.toml")
    ap.add_argument("--input", action="append", default=[],
                    help="CSV export or legs JSON. Repeat it to load several trips at once; "
                         "a leg found in more than one file is kept once")
    ap.add_argument("--out", help="Also write the result to this Markdown file")
    ap.add_argument("--from-date", help="Only legs on or after this date (YYYY-MM-DD)")
    ap.add_argument("--to-date", help="Only legs on or before this date (YYYY-MM-DD)")
    ap.add_argument("--delimiter", help="CSV delimiter, if auto-detect gets it wrong")
    ap.add_argument("--show-mapping", action="store_true", help="Show which CSV columns were matched, then stop")
    ap.add_argument("--probe", action="store_true",
                    help="Build one test entry that writes each custom field's number into it")
    args = ap.parse_args()

    with open(args.config, "rb") as fh:
        cfg = tomllib.load(fh)
    for extra in args.settings:
        with open(extra, "rb") as fh:
            deep_merge(cfg, tomllib.load(fh))
    if args.probe:
        print_probe(cfg)
        return
    if not args.input:
        ap.error("--input is required (unless you use --probe)")

    warnings = []
    airports = Airports(AIRPORTS_CSV)
    built = []
    skipped_dh = 0
    cancelled = 0
    skipped_nf = 0
    base_times = cfg.get("import", {}).get("input_times", "local")
    for file_no, path in enumerate(args.input):
        rows, kind, times_override = load_rows(path, args.delimiter)
        cfg.setdefault("import", {})["input_times"] = times_override or base_times
        if kind == "csv":
            legs, mapping = rows_to_legs(rows, cfg)
            missing = [f for f in ("date", "from", "to", "dep_time") if not mapping["columns"].get(f)]
            if args.show_mapping or missing:
                if len(args.input) > 1:
                    print(f"{os.path.basename(path)}:")
                print("Columns in file:", ", ".join(rows[0].keys()) if rows else "(none)")
                for f, col in mapping["columns"].items():
                    print(f"  {f:<16} <- {col or '(not found)'}")
                for r, col in mapping["crew"].items():
                    print(f"  crew {r:<11} <- {col or '(not found)'}")
                for name, col in mapping["custom"].items():
                    print(f"  custom {name:<9} <- {col or '(not found)'}")
                if missing:
                    sys.exit(f"\nCould not find columns for: {', '.join(missing)}. "
                             "Add the header names to [columns] in config.toml.")
                continue
        else:
            legs = rows

        # Pairing id from the file name, when the export has no column for it.
        pattern = cfg.get("import", {}).get("pairing_from_filename", "")
        if pattern:
            m = re.search(pattern, os.path.basename(path))
            if m:
                for leg in legs:
                    leg["pairing"] = leg.get("pairing") or m.group(1)

        # Each file gets its own clock: the after-midnight check compares a leg
        # with the one before it in the same file.
        clock = Clock(cfg, airports, warnings)
        dh_type = int(cfg.get("flight_types", {}).get("deadhead", 1))
        keep_dh = cfg.get("import", {}).get("include_deadheads", False)
        for leg in legs:
            if norm(leg.get("deadhead", "")) in CANCELLED_WORDS:
                cancelled += 1
                continue
            e, times, sort_key = build_entity(leg, cfg, airports, clock, warnings)
            if not keep_dh and e.get("flight_type") == dh_type:
                skipped_dh += 1
                continue
            if e.get("flight_type") in NON_FLYING_TYPES:
                skipped_nf += 1
                continue
            built.append((e, times, sort_key, file_no))
    cfg["import"]["input_times"] = base_times
    if args.show_mapping:
        return
    if cancelled:
        warnings.append(f"{cancelled} cancelled deadhead{'s' if cancelled != 1 else ''} left out. "
                        "If you rode a different flight instead, add it in LogTen by hand.")
    if skipped_dh:
        warnings.append(f"{skipped_dh} deadhead leg{'s' if skipped_dh != 1 else ''} left out. "
                        "Set [import] include_deadheads = true to log them as Positioning entries.")
    if skipped_nf:
        warnings.append(f"{skipped_nf} reserve or non-flying entr{'ies' if skipped_nf != 1 else 'y'} "
                        "left out (LogLink doesn't fill duty times).")

    # The same leg in two files (a trip downloaded twice, or a trip file plus a
    # monthly file): keep the copy with the most filled in, or the later file.
    if len(args.input) > 1:
        best, dupes = {}, 0
        for item in built:
            k = item[0]["flight_key"]
            had = best.get(k)
            if had is not None and had[3] != item[3]:
                dupes += 1
                if len(item[0]) >= len(had[0]):
                    best[k] = item
            elif had is None:
                best[k] = item
        if dupes:
            built = [it for it in built if best.get(it[0]["flight_key"]) is it
                     or best.get(it[0]["flight_key"])[3] == it[3]]
            warnings.append(f"{dupes} leg(s) were in more than one file; each is included once.")
    built = [it[:3] for it in built]

    lo = datetime.strptime(args.from_date, "%Y-%m-%d").date() if args.from_date else None
    hi = datetime.strptime(args.to_date, "%Y-%m-%d").date() if args.to_date else None
    keep = []
    for e, times, sort_key in built:
        d = datetime.strptime(e["flight_flightDate"], LOGTEN_DATE).date()
        if (lo and d < lo) or (hi and d > hi):
            continue
        keep.append((e, times, sort_key))

    # Send Zulu when every time could be converted (needs each airport's zone);
    # otherwise send local times and let LogTen convert with its own airport data.
    imp = cfg.get("import", {})
    local_in = imp.get("input_times", "local").lower() == "local"
    all_aware = all(aw is not None for _, times, _ in keep for _, aw in times.values())
    zulu = (not local_in) or (imp.get("convert_to_zulu", True) and all_aware)
    if local_in and not zulu and keep and imp.get("convert_to_zulu", True):
        warnings.append("Some airports have no time zone here, so times are sent as local and LogTen converts them.")
    for e, times, _ in keep:
        for field, (naive, aware) in times.items():
            value = aware.astimezone(timezone.utc) if (zulu and local_in) else naive
            e[field] = value.strftime(LOGTEN_DATETIME)

    def order(item):
        k = item[2]
        return k.astimezone(timezone.utc).replace(tzinfo=None) if k.tzinfo else k
    keep.sort(key=order)
    entities = [e for e, _, _ in keep]

    seen = {}
    for e in entities:
        k = e["flight_key"]
        if k in seen:
            seen[k] += 1
            e["flight_key"] = f"{k}_{seen[k]}"
            warnings.append(f"Two legs share the key {k}; the second got _{seen[k]}.")
        else:
            seen[k] = 1

    md = metadata(cfg, zulu)
    size = max(1, int(imp.get("batch_size", 15)))
    batches = [entities[i:i + size] for i in range(0, len(entities), size)]
    zone = "Z" if zulu else "local"

    out = [f"# LogTen links: {len(entities)} entries in {len(batches)} link(s)", ""]
    if not entities:
        out.append("No legs found in that date range.")
    for n, batch in enumerate(batches, 1):
        out += [f"## Link {n} of {len(batches)}", "",
                f"| Date | Type | Flight | Route | Out ({zone}) | In ({zone}) | Crew |",
                "|---|---|---|---|---|---|---|"]
        for e in batch:
            dep = e.get("flight_scheduledDepartureTime") or e.get("flight_actualDepartureTime") or e.get("flight_onDutyTime") or ""
            arr = e.get("flight_scheduledArrivalTime") or e.get("flight_actualArrivalTime") or e.get("flight_offDutyTime") or ""
            crew = ", ".join(v for k, v in e.items() if k.startswith("flight_selectedCrew"))
            out.append(f"| {e['flight_flightDate']} | {TYPE_NAMES.get(e['flight_type'], e['flight_type'])} | "
                       f"{e.get('flight_flightNumber', '')} | {e.get('flight_from', '')}-{e.get('flight_to', '')} | "
                       f"{dep[5:].replace('-', '/')} | {arr[5:].replace('-', '/')} | {crew} |")
        link = make_link(batch, md)
        out += ["", "```", link, "```", f"({len(link):,} characters)", ""]
    if warnings:
        out += ["## Check these", ""] + [f"- {w}" for w in dict.fromkeys(warnings)] + [""]
    text = "\n".join(out)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)


if __name__ == "__main__":
    main()
