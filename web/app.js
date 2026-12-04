/* Page wiring for LogLink web. The conversion itself is in core.js.
 * Each airline page sets <body data-preset="skywest"> (or "generic"). */
(function () {
  "use strict";
  var L = window.LogLink;
  var PRESET = document.body.getAttribute("data-preset") || "skywest";
  var DEF = L.PRESETS[PRESET] || L.DEFAULTS;
  var KEY = "loglink-" + PRESET + "-settings-v1";
  var $ = function (id) { return document.getElementById(id); };
  var fields = ["employeeId", "nameStyle", "includeFAs", "includeDeadheads", "scheduledBlock", "flightPrefix", "aircraftTypes", "creditField", "pairingField", "timeMode", "extraAirports"]
    .filter(function (f) { return $(f); });
  function getVal(f) { var e = $(f); return e.type === "checkbox" ? e.checked : e.value; }
  function setVal(f, v) { var e = $(f); if (e.type === "checkbox") e.checked = !!v; else e.value = v; }
  var last = null; // { files: [{ text, fileName }] }

  function fillSelect(id, prefix, label, count) {
    var sel = $(id);
    sel.innerHTML = "";
    sel.appendChild(new Option("Don't import", ""));
    for (var i = 1; i <= count; i++) sel.appendChild(new Option(label + " " + i, prefix + i));
  }
  fillSelect("creditField", "flight_customTime", "Custom Time", 20);
  fillSelect("pairingField", "flight_customNote", "Custom Note", 10);

  function load() {
    var saved = {};
    try { saved = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { saved = {}; }
    fields.forEach(function (f) {
      setVal(f, saved[f] != null ? saved[f] : DEF[f]);
    });
    if (!saved.employeeId) $("settingsBox").open = true;
  }
  function settings() {
    var s = {};
    fields.forEach(function (f) { s[f] = getVal(f); });
    return s;
  }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(settings())); } catch (e) { /* private mode */ }
    if (last) run();
  }
  fields.forEach(function (f) { $(f).addEventListener("change", save); });
  $("pairing").addEventListener("change", function () { if (last) run(); });
  $("resetSettings").addEventListener("click", function () {
    try { localStorage.removeItem(KEY); } catch (e) { /* ignore */ }
    load(); if (last) run();
  });

  $("csv").addEventListener("change", function () {
    var list = Array.prototype.slice.call(this.files || []);
    this.value = "";
    if (!list.length) return;
    Promise.all(list.map(function (file) {
      return new Promise(function (resolve, reject) {
        var reader = new FileReader();
        reader.onload = function () { resolve({ text: String(reader.result), fileName: file.name }); };
        reader.onerror = function () { reject(new Error("Couldn't read " + file.name)); };
        reader.readAsText(file);
      });
    })).then(function (files) {
      // Oldest first by name, so a later download of the same trip wins a tie.
      files.sort(function (a, b) { return a.fileName < b.fileName ? -1 : a.fileName > b.fileName ? 1 : 0; });
      last = { files: files };
      $("fileName").textContent = files.length === 1 ? files[0].fileName : files.length + " files";
      if (files.length === 1) $("pairing").value = L.pairingFromName(files[0].fileName);
      else $("pairing").value = "";
      run();
    }, function (e) { $("result").textContent = e.message; });
  });
  $("usePaste").addEventListener("click", function () {
    last = { files: [{ text: $("paste").value, fileName: "" }] };
    $("fileName").textContent = "pasted text";
    run();
  });

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text != null) e.textContent = text;
    return e;
  }

  function copy(text, button) {
    function done() { button.textContent = "Copied"; setTimeout(function () { button.textContent = "Copy link"; }, 2000); }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else { fallback(); }
    function fallback() {
      var t = el("textarea"); t.value = text; document.body.appendChild(t);
      t.select(); try { document.execCommand("copy"); done(); } catch (e) { button.textContent = "Copy failed"; }
      document.body.removeChild(t);
    }
  }

  function run() {
    var out = $("result");
    out.innerHTML = "";
    var r;
    try {
      r = L.build(last.files, settings(), { pairing: $("pairing").value, preset: PRESET });
    } catch (e) {
      out.appendChild(el("p", { "class": "err" }, e.message));
      return;
    }
    var card = el("div", { "class": "card" });
    card.appendChild(el("h2", {}, r.legs.length + " legs" + (r.files > 1 ? " from " + r.files + " files" : "") + " in " + r.links.length + (r.links.length === 1 ? " link" : " links")));

    var wrap = el("div", { "class": "scroll" });
    var table = el("table");
    var head = el("tr");
    ["Date", "Flight", "Route", "Out", "In", "Crew"].forEach(function (h) { head.appendChild(el("th", {}, h)); });
    table.appendChild(head);
    r.legs.forEach(function (l) {
      var tr = el("tr");
      [l.e.flight_flightDate, l.e.flight_flightNumber, l.e.flight_from + "-" + l.e.flight_to + (l.deadhead ? " (DH)" : ""), l.outText, l.inText, l.crew.join(", ")]
        .forEach(function (v) { tr.appendChild(el("td", {}, v)); });
      table.appendChild(tr);
    });
    wrap.appendChild(table);
    card.appendChild(wrap);

    if (r.notes && r.notes.length) r.notes.forEach(function (n) { card.appendChild(el("p", { "class": "hint" }, n)); });
    if (r.warnings.length) {
      card.appendChild(el("h2", {}, "Check these"));
      var ul = el("ul");
      r.warnings.forEach(function (w) { ul.appendChild(el("li", { "class": "warn" }, w)); });
      card.appendChild(ul);
    }

    r.links.forEach(function (link, i) {
      var box = el("div", { "class": "card" });
      box.appendChild(el("strong", {}, "Link " + (i + 1) + " of " + r.links.length + ": " + link.legs.length + (link.legs.length === 1 ? " leg" : " legs") + (link.zulu ? "" : ", local times")));
      box.appendChild(el("br"));
      var open = el("a", { "class": "btn", href: link.url }, "Open in LogTen");
      box.appendChild(open);
      var b = el("button", { type: "button", "class": "secondary" }, "Copy link");
      b.addEventListener("click", function () { copy(link.url, b); });
      box.appendChild(b);
      box.appendChild(el("p", { "class": "hint" }, "Opens LogTen on this device, which asks you to allow the import. On a computer without LogTen, copy the link and paste it into Safari on your iPhone or iPad."));
      card.appendChild(box);
    });
    card.appendChild(el("p", { "class": "hint" }, "Sending the same trip again updates those legs instead of adding copies. Scheduled times only; you add actual times in LogTen."));
    out.appendChild(card);
  }

  load();

  if ("serviceWorker" in navigator && location.protocol === "https:") {
    navigator.serviceWorker.register("../sw.js", { scope: "../" }).catch(function () { /* offline use is optional */ });
  }
})();
