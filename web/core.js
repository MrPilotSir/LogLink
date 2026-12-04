/* LogLink web: turns airline schedule CSVs into logten:// links.
 * Runs entirely in the browser. No network calls.
 * Same rules as shared/scripts/build_links.py. Each airline page picks a preset.
 */
(function (root) {
  "use strict";

  var DEFAULT_TYPES = "CRJ=CRJ2\nCR5=CRJ7\nCR7=CRJ7\nCR9=CRJ9\nCR2=CRJ2\nE75=E75L\nE7W=E75L";
  var BASE = {
    employeeId: "",
    myName: "",
    nameStyle: "name",          // name | name_id | id | none
    includeFAs: true,
    includeDeadheads: false,    // deadhead legs as Positioning entries (off unless turned on)
    scheduledBlock: true,       // block -> LogTen Scheduled Total Time
    flightPrefix: "OO",         // SkyWest's airline code; "" for numbers only
    creditField: "",            // "" or flight_customTimeN
    pairingField: "",           // "" or flight_customNoteN
    aircraftTypes: DEFAULT_TYPES,
    timeMode: "local",          // local | zulu | auto
    extraAirports: "",          // lines like "XYZ = KXYZ America/Chicago"
    batchSize: 15
  };
  function extend(a, b) { var o = {}; Object.keys(a).forEach(function (k) { o[k] = a[k]; }); Object.keys(b).forEach(function (k) { o[k] = b[k]; }); return o; }
  var PRESETS = {
    skywest: extend(BASE, { flightPrefix: "OO", timeMode: "local", aircraftTypes: DEFAULT_TYPES }),
    generic: extend(BASE, { flightPrefix: "", timeMode: "auto", aircraftTypes: "" })
  };
  var DEFAULTS = PRESETS.skywest;

  var COLUMNS = {
    flight: ["flight", "flt", "flight number", "flight no", "flt #", "flight #"],
    date: ["date", "flight date", "dep date"],
    aircraft: ["a/c type", "aircraft type", "ac type", "equipment", "equip", "type"],
    tail: ["tail", "tail number", "registration", "reg", "ship", "aircraft"],
    from: ["origin", "from", "dep station", "departure station", "orig", "dep"],
    to: ["dest", "to", "arr station", "arrival station", "destination", "arr"],
    depart: ["depart", "dep time", "departure time", "std", "sched out", "out", "std (z)", "std utc", "depart (z)", "out (z)"],
    arrive: ["arrive", "arr time", "arrival time", "sta", "sched in", "in", "sta (z)", "sta utc", "arrive (z)", "in (z)"],
    block: ["block", "block time", "sched block"],
    credit: ["credit", "credit time", "pay"],
    captain: ["captain", "ca", "cpt"],
    fo: ["first officer", "fo"],
    fa: ["flight attendant", "flight attendants", "fa"],
    deadhead: ["deadhead", "dh", "dhd", "positioning"],
    flown: ["flown", "actual times"],
    pairing: ["pairing", "trip", "trip id", "pairing id"]
  };

  var ID_RE = /\b\d{4,8}\b/g;

  // ------------------------------------------------------------ CSV
  function sniffDelimiter(text) {
    var first = String(text || "").split(/\r?\n/)[0] || "";
    var best = ",", most = -1;
    [",", ";", "\t"].forEach(function (d) { var n = first.split(d).length; if (n > most) { most = n; best = d; } });
    return best;
  }
  function parseCSV(text) {
    text = String(text || "").replace(/^﻿/, "");
    var delim = sniffDelimiter(text);
    var rows = [], row = [], field = "", inQ = false;
    for (var i = 0; i < text.length; i++) {
      var c = text[i];
      if (inQ) {
        if (c === '"') {
          if (text[i + 1] === '"') { field += '"'; i++; } else { inQ = false; }
        } else { field += c; }
      } else if (c === '"') { inQ = true; }
      else if (c === delim) { row.push(field); field = ""; }
      else if (c === "\n" || c === "\r") {
        if (c === "\r" && text[i + 1] === "\n") i++;
        row.push(field); field = "";
        if (row.some(function (f) { return f.trim() !== ""; })) rows.push(row);
        row = [];
      } else { field += c; }
    }
    row.push(field);
    if (row.some(function (f) { return f.trim() !== ""; })) rows.push(row);
    return rows;
  }

  function mapColumns(header) {
    var norm = header.map(function (h) { return h.trim().toLowerCase(); });
    var map = {};
    Object.keys(COLUMNS).forEach(function (key) {
      for (var j = 0; j < COLUMNS[key].length; j++) {
        var idx = norm.indexOf(COLUMNS[key][j]);
        if (idx >= 0) { map[key] = idx; return; }
      }
    });
    return map;
  }

  // ------------------------------------------------------------ parsing helpers
  function parseDate(text) {
    var t = String(text || "").trim(), m;
    if ((m = t.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/))) return [+m[3], +m[1], +m[2]];
    if ((m = t.match(/^(\d{1,2})\/(\d{1,2})\/(\d{2})$/))) return [2000 + +m[3], +m[1], +m[2]];
    if ((m = t.match(/^(\d{4})-(\d{2})-(\d{2})$/))) return [+m[1], +m[2], +m[3]];
    if ((m = t.toUpperCase().match(/^(\d{1,2})[ -]?(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[ -]?(\d{2}|\d{4})$/)))
      return [m[3].length === 2 ? 2000 + +m[3] : +m[3], "JANFEBMARAPRMAYJUNJULAUGSEPOCTNOVDEC".indexOf(m[2]) / 3 + 1, +m[1]];
    return null;
  }
  function parseClock(text) {
    var t = String(text || "").trim().replace(/\s*[zl]$/i, ""), m;
    if ((m = t.match(/^(\d{1,2}):(\d{2})$/))) return [+m[1], +m[2]];
    if ((m = t.match(/^(\d{1,2})(\d{2})$/))) return [+m[1], +m[2]];
    return null;
  }
  function parseDuration(text) {
    var t = String(text || "").trim(), m;
    if (!t) return null;
    if ((m = t.match(/^(\d+):(\d{2})$/))) return +m[1] * 60 + +m[2];
    if (/^\d*\.\d+$/.test(t)) return Math.round(parseFloat(t) * 60);
    if (/^\d{3,4}$/.test(t)) return +t.slice(0, -2) * 60 + +t.slice(-2);
    return null;
  }
  function hmm(mins) {
    var sign = mins < 0 ? "-" : "";
    mins = Math.abs(Math.round(mins));
    return sign + Math.floor(mins / 60) + ":" + ("0" + (mins % 60)).slice(-2);
  }
  function pad(n) { return ("0" + n).slice(-2); }
  // "Naive" wall-clock times are kept as minutes since 1970 as if they were UTC.
  function naive(y, mo, d, h, mi) { return Date.UTC(y, mo - 1, d, h || 0, mi || 0) / 60000; }
  function fmtDate(n) { var d = new Date(n * 60000); return d.getUTCFullYear() + "-" + pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate()); }
  function fmtDateTime(n) { var d = new Date(n * 60000); return fmtDate(n) + " " + pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes()); }
  function fmtShort(n) { var d = new Date(n * 60000); return pad(d.getUTCMonth() + 1) + "/" + pad(d.getUTCDate()) + " " + pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes()); }

  // ------------------------------------------------------------ time zones
  var dtfCache = {};
  function offsetMinutes(utcMin, tz) {
    // How far the zone's wall clock is ahead of UTC at this moment.
    var f = dtfCache[tz] || (dtfCache[tz] = new Intl.DateTimeFormat("en-US", {
      timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit"
    }));
    var p = {};
    f.formatToParts(new Date(utcMin * 60000)).forEach(function (x) { p[x.type] = x.value; });
    var wall = naive(+p.year, +p.month, +p.day, +p.hour % 24, +p.minute);
    return wall - utcMin;
  }
  function wallToUtc(wallMin, tz) {
    var guess = wallMin - offsetMinutes(wallMin, tz);
    return wallMin - offsetMinutes(guess, tz);
  }

  // ------------------------------------------------------------ airports
  var airportIndex = null;
  function airports() {
    if (airportIndex) return airportIndex;
    airportIndex = {};
    var src = root.LOGTEN_AIRPORTS;
    if (!src) return airportIndex;
    src.rows.split(";").forEach(function (r) {
      var p = r.split(" ");
      var rec = { icao: p[1], tz: src.tz[+p[2]] };
      airportIndex[p[0]] = rec;
      if (!airportIndex[p[1]]) airportIndex[p[1]] = rec;
    });
    return airportIndex;
  }
  var extraIndex = {}, extraErrors = [];
  function validZone(tz) {
    try { new Intl.DateTimeFormat("en-US", { timeZone: tz }); return true; } catch (e) { return false; }
  }
  // Lines like "XYZ = KXYZ America/Chicago" (or "XYZ America/Chicago").
  function setExtraAirports(text) {
    extraIndex = {}; extraErrors = [];
    String(text || "").split(/\n/).forEach(function (line) {
      var t = line.replace(/#.*/, "").replace(/=/g, " ").trim();
      if (!t) return;
      var p = t.split(/\s+/), code = p[0].toUpperCase(), tz = p[p.length - 1];
      var icao = p.length >= 3 ? p[1].toUpperCase() : code;
      if (p.length < 2 || !validZone(tz)) { extraErrors.push(line.trim()); return; }
      var rec = { icao: icao, tz: tz };
      extraIndex[code] = rec; if (!extraIndex[icao]) extraIndex[icao] = rec;
    });
  }
  function airport(code) {
    code = String(code || "").trim().toUpperCase();
    return extraIndex[code] || airports()[code] || null;
  }

  // Auto mode: times are Zulu when the column says so (Z, UTC, Zulu) or every time ends in Z.
  function detectZulu(rows, col) {
    var h = rows[0];
    var hd = (String(h[col.depart] || "") + " " + String(h[col.arrive] || "")).toLowerCase();
    if (/\b(z|utc|zulu|gmt)\b|\(z\)/.test(hd)) return true;
    if (/\b(local|lcl|lt)\b/.test(hd)) return false;
    var vals = rows.slice(1).map(function (r) { return String(r[col.depart] || "").trim(); }).filter(Boolean);
    return vals.length > 0 && vals.every(function (v) { return /z$/i.test(v); });
  }
  // A deadhead cell can hold F, a booking code or CREWCXL. Anything but a
  // blank or a plain no counts, and the value itself is never kept.
  // CREWCXL (or CXL) means the deadhead was cancelled and not used: left out.
  function isCancelled(v) { return /^(crew\s*cxl|cxl|cancell?ed)$/i.test(String(v || "").trim()); }
  function isDeadhead(v) {
    var t = String(v || "").trim();
    return t !== "" && !isCancelled(t) && !/^(n|no|o|false|0|-|none)$/i.test(t);
  }

  // ------------------------------------------------------------ crew
  function splitPeople(cell) {
    // A * (first flight) or check mark (checked in) is not part of a name.
    var p = String(cell || "").replace(/[*\u2713\u2714]/g, " ").replace(/\s+/g, " ").trim();
    if (!p) return [];
    var ids = [], m;
    ID_RE.lastIndex = 0;
    while ((m = ID_RE.exec(p))) ids.push(m.index);
    if (ids.length > 1 && ids[0] === 0) {
      var out = [];
      for (var i = 0; i < ids.length; i++) out.push(p.slice(ids[i], ids[i + 1]).trim());
      return out.filter(Boolean);
    }
    return p.split(/[;\/]/).map(function (s) { return s.trim(); }).filter(Boolean);
  }
  function personParts(raw) {
    var id = (raw.match(/\b\d{4,8}\b/) || [""])[0];
    var name = raw.replace(/\b\d{4,8}\b/g, "").replace(/\s+/g, " ").trim().replace(/^[ ,-]+|[ ,-]+$/g, "");
    return { id: id, name: name };
  }
  function isMe(raw, s) {
    var p = personParts(raw);
    if (s.employeeId && p.id && p.id === String(s.employeeId).trim()) return true;
    if (s.myName && p.name && p.name.toLowerCase() === String(s.myName).trim().toLowerCase()) return true;
    return false;
  }
  function crewName(raw, style) {
    var p = personParts(raw);
    if (style === "id") return p.id || p.name;
    if (style === "name_id") return p.id && p.name ? p.name + " (" + p.id + ")" : (p.name || p.id);
    return p.name || p.id;
  }

  function typeMap(text) {
    var map = {};
    String(text || "").split(/\n|,/).forEach(function (line) {
      var m = line.split("=");
      if (m.length === 2 && m[0].trim()) map[m[0].trim().toUpperCase()] = m[1].trim();
    });
    return map;
  }

  function pairingFromName(fileName) {
    var m = String(fileName || "").match(/Trip_([A-Za-z0-9]+)_/);
    return m ? m[1] : "";
  }

  // ------------------------------------------------------------ formats
  // Each export format says how to spot itself from the header row. To add
  // one, add an entry with its own columns.
  var FORMATS = [
    {
      id: "schedule-csv",
      name: "schedule CSV",
      detect: function (col) { return ["date", "from", "to", "depart", "arrive"].every(function (k) { return col[k] != null; }); },
      columns: COLUMNS
    }
  ];

  function readFile(file, s, types, warnings, notes, pairingOverride) {
    var rows = parseCSV(file.text);
    var where = file.fileName ? file.fileName + ": " : "";
    var cap = function (t) { return where ? t : t.charAt(0).toUpperCase() + t.slice(1); };
    if (rows.length < 2) { warnings.push(where + "no legs in this file."); return []; }
    var col = mapColumns(rows[0]), format = null;
    for (var f = 0; f < FORMATS.length; f++) if (FORMATS[f].detect(col)) { format = FORMATS[f]; break; }
    if (!format) throw new Error(where + cap("this doesn't look like a schedule CSV (it needs Date, Origin, Dest, Depart and Arrive columns)."));
    var filePairing = (pairingOverride || "").trim() || pairingFromName(file.fileName);
    function get(r, k) { return col[k] == null ? "" : String(r[col[k]] || "").trim(); }

    var zuluIn = s.timeMode === "zulu" || (s.timeMode === "auto" && detectZulu(rows, col));
    if (s.timeMode === "auto") notes.push(where + cap("times read as " + (zuluIn ? "Zulu" : "local") + ". Change Times if that's wrong."));

    // The after-midnight check compares each leg with the one before it in the same file.
    var legs = [], prevArrUtc = null, prevArrWall = null, skippedDh = 0, cancelled = 0;
    rows.slice(1).forEach(function (r) {
      if (isCancelled(get(r, "deadhead"))) { cancelled++; return; }
      var rawFlight = get(r, "flight").replace(/^\*+/, "");
      // Y in Flown: Depart and Arrive were flown, so they go in Actual Out and In only.
      var fv = String(get(r, "flown") || "").trim();
      var flown = fv !== "" && !/^(n|no|o|false|0|-|none)$/i.test(fv);
      var dh = isDeadhead(get(r, "deadhead")) || /^DH\b/i.test(rawFlight);
      var flight = rawFlight.replace(/^DH\s*/i, "");
      // The key uses the number without the prefix, so switching the prefix
      // later updates legs instead of making copies.
      var keyFlight = flight.replace(/ /g, "");
      if (flight && s.flightPrefix && /^\d/.test(flight)) flight = String(s.flightPrefix).trim().toUpperCase() + flight;
      var fromRaw = get(r, "from").toUpperCase(), toRaw = get(r, "to").toUpperCase();
      var label = get(r, "date") + " " + (flight || "leg") + " " + fromRaw + "-" + toRaw;
      var day = parseDate(get(r, "date"));
      var dc = parseClock(get(r, "depart")), ac = parseClock(get(r, "arrive"));
      if (!day || !dc || !ac) { warnings.push(where + label + ": couldn't read the date or times, so it was left out."); return; }
      var apF = airport(fromRaw), apT = airport(toRaw);
      var unknown = [];
      if (!apF) unknown.push(fromRaw);
      if (!apT && toRaw !== fromRaw) unknown.push(toRaw);
      // Zulu times need no time zones. Local times need both airports' zones.
      var utc = zuluIn || !!(apF && apT);
      if (unknown.length) warnings.push(label + ": " + unknown.join(" and ") + (unknown.length > 1 ? " aren't" : " isn't") + " in the airport list, so " + (unknown.length > 1 ? "they go" : "it goes") + " to LogTen as typed" + (utc ? "." : " and LogTen converts the local times (see below)."));
      var toUtcF = function (w) { return zuluIn ? w : (utc ? wallToUtc(w, apF.tz) : null); };
      var toUtcT = function (w) { return zuluIn ? w : (utc ? wallToUtc(w, apT.tz) : null); };

      var dep = naive(day[0], day[1], day[2], dc[0], dc[1]);
      var depUtc = toUtcF(dep);
      for (var n = 0; n < 2; n++) {
        var behind = (prevArrUtc != null && depUtc != null) ? depUtc < prevArrUtc
          : (prevArrWall != null ? dep < prevArrWall : false);
        if (!behind) break;
        dep += 1440;
        depUtc = toUtcF(dep);
        warnings.push(label + ": departs after midnight, so it is dated " + fmtDate(dep) + " (the export says " + get(r, "date") + ").");
      }
      var block = parseDuration(get(r, "block"));
      var depDay = naive.apply(null, fmtDate(dep).split("-").map(Number));
      var opts3 = [0, 1, 2].map(function (k) { return depDay + k * 1440 + ac[0] * 60 + ac[1]; });
      var arr, arrUtc = null;
      if (utc) {
        var best = null, bestScore = Infinity;
        opts3.forEach(function (cand) {
          var mins = toUtcT(cand) - depUtc;
          var score = mins <= 0 ? 1e6 : (block != null ? Math.abs(mins - block) : mins);
          if (score < bestScore) { bestScore = score; best = cand; }
        });
        arr = best; arrUtc = toUtcT(arr);
        if (block != null && Math.abs(arrUtc - depUtc - block) > 5) {
          warnings.push(label + ": the times give " + hmm(arrUtc - depUtc) + " but the export's block is " + hmm(block) + ". Check the times or the airport codes.");
        }
      } else {
        arr = block != null
          ? opts3.slice(0, 2).sort(function (a, b) { return Math.abs(a - dep - block) - Math.abs(b - dep - block); })[0]
          : (opts3[0] >= dep ? opts3[0] : opts3[1]);
      }
      prevArrUtc = arrUtc; prevArrWall = utc ? null : arr;
      if (dh && !s.includeDeadheads) { skippedDh++; return; }

      var from = apF ? apF.icao : fromRaw, to = apT ? apT.icao : toRaw;
      var date = fmtDate(dep);
      var pairing = get(r, "pairing") || filePairing;
      var e = {
        entity_name: "Flight",
        flight_flightDate: date,
        flight_type: dh ? 1 : 0,
        flight_flightNumber: flight || (dh ? "DH" : ""),
        flight_from: from,
        flight_to: to
      };
      var crewShown = [];
      if (!dh) {
        var ac2 = get(r, "aircraft").toUpperCase();
        if (ac2) e.flight_selectedAircraftType = types[ac2] || ac2;
        if (get(r, "tail")) e.flight_selectedAircraftID = get(r, "tail");
        if (s.nameStyle !== "none") {
          var slots = [
            ["captain", ["flight_selectedCrewPIC"]],
            ["fo", ["flight_selectedCrewSIC"]],
            ["fa", ["flight_selectedCrewFlightAttendant", "flight_selectedCrewFlightAttendant2",
                    "flight_selectedCrewFlightAttendant3", "flight_selectedCrewFlightAttendant4"]]
          ];
          slots.forEach(function (slot) {
            if (slot[0] === "fa" && !s.includeFAs) return;
            var people = splitPeople(get(r, slot[0])).filter(function (p) { return !isMe(p, s); });
            people.slice(0, slot[1].length).forEach(function (p, k) {
              var nm = crewName(p, s.nameStyle);
              if (nm) { e[slot[1][k]] = nm; crewShown.push(nm); }
            });
          });
        }
        if (s.scheduledBlock && block != null && !flown) e.flight_scheduledTotalTime = hmm(block);
        if (s.creditField) {
          var cr = parseDuration(get(r, "credit"));
          if (cr != null) e[s.creditField] = hmm(cr);
        }
      }
      if (s.pairingField && pairing) e[s.pairingField] = pairing;
      e.flight_key = date + "_" + (keyFlight || (dh ? "DH" : "FLT")) + "_" + from + "-" + to;
      legs.push({ e: e, dep: dep, arr: arr, depUtc: depUtc, arrUtc: arrUtc, utc: utc, crew: crewShown, pairing: pairing, deadhead: dh, flown: flown });
    });
    if (cancelled) warnings.push(where + cancelled + (cancelled === 1 ? " cancelled deadhead was" : " cancelled deadheads were") + " left out. If you rode a different flight instead, add it in LogTen by hand.");
    if (skippedDh) warnings.push(where + skippedDh + (skippedDh === 1 ? " deadhead leg was" : " deadhead legs were") + " left out. Tick Include deadheads to add them as Positioning entries.");
    return legs;
  }

  function makeLink(entities, zulu) {
    var pkg = {
      metadata: {
        application: "LogLink", version: "1.0",
        dateFormat: "yyyy-MM-dd", dateAndTimeFormat: "yyyy-MM-dd HH:mm",
        timesAreZulu: !!zulu, serviceID: "io.github.mrpilotsir.loglink"
      },
      entities: entities
    };
    var enc = encodeURIComponent(JSON.stringify(pkg)).replace(/[!'()*]/g, function (c) {
      return "%" + c.charCodeAt(0).toString(16).toUpperCase();
    });
    return "logten://v2/addEntities?package=" + enc;
  }

  // ------------------------------------------------------------ build
  // input: CSV text, or a list of { text, fileName } for several files at once.
  // opts.preset: "skywest" (default) or "generic".
  function build(input, settings, opts) {
    opts = opts || {};
    var preset = PRESETS[opts.preset] || PRESETS.skywest;
    var s = {};
    Object.keys(preset).forEach(function (k) { s[k] = settings && settings[k] != null && settings[k] !== undefined ? settings[k] : preset[k]; });
    setExtraAirports(s.extraAirports);
    var files = typeof input === "string" ? [{ text: input, fileName: opts.fileName || "" }] : input;
    var warnings = [], notes = [], types = typeMap(s.aircraftTypes), legs = [];
    extraErrors.forEach(function (l) { warnings.push("Couldn't read this extra airport line: \"" + l + "\". Use the form XYZ = KXYZ America/Chicago."); });
    files.forEach(function (file) {
      // A typed-in pairing number only makes sense for a single trip.
      var got = readFile(file, s, types, warnings, notes, files.length === 1 ? opts.pairing : "");
      got.forEach(function (l) { l.i = legs.length; legs.push(l); });
    });

    // The same leg in two files (a trip downloaded twice, or a trip file plus
    // the monthly file): keep the copy with the most filled in (a trip file
    // adds the pairing number), or the one loaded last.
    if (files.length > 1) {
      var byKey = {}, dupes = 0;
      legs.forEach(function (l) {
        var had = byKey[l.e.flight_key];
        if (had) dupes++;
        if (!had || Object.keys(l.e).length >= Object.keys(had.e).length) byKey[l.e.flight_key] = l;
      });
      if (dupes) {
        legs = legs.filter(function (l) { return byKey[l.e.flight_key] === l; });
        warnings.push(dupes + (dupes === 1 ? " leg was" : " legs were") + " in more than one file; each is included once.");
      }
    }
    if (!legs.length) throw new Error("No legs could be read from that file.");
    var localCount = 0;
    legs.forEach(function (l) {
      if (!l.utc) localCount++;
      var pre = l.flown ? "flight_actual" : "flight_scheduled";
      l.e[pre + "DepartureTime"] = fmtDateTime(l.utc ? l.depUtc : l.dep);
      l.e[pre + "ArrivalTime"] = fmtDateTime(l.utc ? l.arrUtc : l.arr);
      l.outText = fmtShort(l.utc ? l.depUtc : l.dep) + (l.utc ? "Z" : " local");
      l.inText = fmtShort(l.utc ? l.arrUtc : l.arr) + (l.utc ? "Z" : " local");
    });
    if (localCount) warnings.push(localCount + (localCount === 1 ? " leg goes" : " legs go") + " in a separate link with local times. LogTen converts them using its own airport list; if it doesn't know an airport, it uses its default time zone. Check those legs in LogTen, or add the airport under Extra airports and build again.");
    legs.sort(function (a, b) { return (a.utc && b.utc ? a.depUtc - b.depUtc : a.dep - b.dep) || a.i - b.i; });
    var seen = {};
    legs.forEach(function (l) {
      var k = l.e.flight_key, n = 2;
      while (seen[k]) k = l.e.flight_key + "_" + n++;
      seen[k] = 1; l.e.flight_key = k;
    });

    var size = Math.max(1, +s.batchSize || 15), links = [];
    [true, false].forEach(function (zulu) {
      var group = legs.filter(function (l) { return l.utc === zulu; });
      for (var b = 0; b < group.length; b += size) {
        var batch = group.slice(b, b + size);
        links.push({ url: makeLink(batch.map(function (l) { return l.e; }), zulu), legs: batch, zulu: zulu });
      }
    });
    warnings = warnings.filter(function (w, k) { return warnings.indexOf(w) === k; });
    notes = notes.filter(function (w, k) { return notes.indexOf(w) === k; });
    return { links: links, legs: legs, warnings: warnings, notes: notes, zulu: localCount === 0, files: files.length };
  }

  var api = { build: build, makeLink: makeLink, FORMATS: FORMATS, PRESETS: PRESETS, parseCSV: parseCSV, DEFAULTS: DEFAULTS, pairingFromName: pairingFromName, wallToUtc: wallToUtc };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.LogLink = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
