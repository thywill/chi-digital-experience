# CHI '27 Companion: prototype

A mobile-first web prototype for the CHI 2027 Digital Experience Competition, built from the Figma file "CHI Web — v2". It runs on the official programme data.

## Run it

It loads JSON, so open it through a local server, not as a file:

```bash
python3 -m http.server 4827
```

Then open http://localhost:4827 for the front page (`index.html`, the bridge). The companion app is at http://localhost:4827/app.html. On a desktop the app also shows a "Prototype controls" panel. It switches the conference phase (Before / During / After) and the data source (real CHI 2026 or the stress-test sandbox), and it can simulate a live programme update.

## Data

Source: https://chidigitalexperience.org/programme-data/. Raw feeds live in `data/<edition>/latest.json`. The app loads a slim version that this script builds:

```bash
python3 -I tools/build_app_data.py data/chi2026/latest.json data/app/chi2026
python3 -I tools/build_app_data.py data/sandbox/latest.json data/app/sandbox
```

When the CHI 2027 feed goes live in April 2027, download it to `data/chi2027/latest.json` and run the same command with `data/app/chi2027`. Then add it as a source in `app.html`.

What the build step does:
- Splits the data into `programme.json` (~1.3 MB, used for lists) and `abstracts.json` (~3 MB, loaded only when someone opens an item).
- Strips LaTeX that authors pasted into titles and abstracts (`\emph{}`, ``` ``quotes'' ```, `$x^2$`).
- Puts each content type on a side of the bridge by how people take part: Workshops, Panels, Meet-ups, Demos, Mentoring, Global Plaza and Events ("meet and make") go to Community; Papers, Journals, Posters, Keynotes and the rest ("listen and learn") go to Research.
- Turns events (which carry their own times) into schedulable items, and drops the remote "Video Presentations" containers.
- Matches Research items to Community items by TF-IDF over titles and abstracts. The feed's `keywords`/`tags` fields are almost empty (9 of 2,782 items), so they can't be used.

Things the app handles:
- **Times** are shown in the conference's time zone (`conference.timeZoneName`), never the phone's.
- **Paper times** come from the session's time slot. There is no per-paper time in the feed.
- **Repeats:** posters, demos and workshops can appear in several sessions, and every occurrence is listed.
- **Live updates:** see `LIVE_FEED` / `pollFeed()` in `app.html`. The app polls `version.json` at most once a minute and fetches the immutable revision file only when `revision` changes. The feed has no "cancelled" flag, so an item that disappears is treated as removed.

## Licence and privacy

Programme data © ACM CHI, licensed under CC BY-NC-SA 4.0. The credit line is shown in the app footer. The app collects nothing: plans, check-ins and notes stay in the browser's localStorage.
