# LogLink web pages

Pages that turn airline schedule CSVs into LogTen import links, entirely in
the browser: `skywest/` (SkyWest trip and monthly CSVs, local times) and
`generic/` (any CSV, local or Zulu), with `index.html` to pick one. See the
[main README](../README.md#dont-want-to-use-ai-use-the-web-page) for how to use it.

| File | What it is |
|---|---|
| index.html | Pick-your-airline page. |
| skywest/, generic/ | One page and manifest per airline. Each page's Content-Security-Policy blocks all network requests. `<body data-preset>` picks the airline's defaults in core.js. |
| core.js | The conversion. Same rules as `shared/scripts/build_links.py`. |
| app.js | Buttons, settings (saved in the browser) and the results. |
| airports.js | Airport codes and time zones, written by `python3 build.py`. |
| sw.js, */manifest.webmanifest, icon-*.png | Let each page install to the Home Screen and work offline. |

To try it on your computer, run `python3 -m http.server` in the repo folder
and open `http://localhost:8000/web/`. (Offline mode needs https, so it only
switches on once the page is on GitHub Pages.)

To add an airline page: add a preset to `PRESETS` in core.js, copy
`generic/` to a new folder, set `data-preset` and the titles, add the folder's
files to `FILES` in sw.js, and link it from `index.html`.
