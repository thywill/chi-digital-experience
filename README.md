# CHI Kit

Your way into, through and out of CHI 2027. CHI Kit is a mobile-first web app for the CHI 2027 Digital Experience Competition: one chat that answers anything about the conference, from what CHI is and where it happens to who is presenting on a topic, when and in which room, and what you've saved.

It runs entirely in the browser. There is no server, no login and no AI model: questions are understood and answered on the device, from the official programme data. Your plan and your questions never leave your phone.

On a phone, "Add to Home Screen" installs it as an app with the CHI icon (`manifest.webmanifest`). Installed, iPhone keeps its notes and contacts instead of clearing site data after a week without use.

## Run it

It loads JSON, so open it through a local server, not as a file:

```bash
python3 -m http.server 4827
```

Then open http://localhost:4827.

## What it can answer

- **The conference:** what CHI is, where and when, registration, code of conduct, chairs, size of the program.
- **Topics:** "Creativity and AI", "accessibility talks on Tuesday", "AI for older adults", with filters and "show more".
- **Questions by kind:** who is presenting on X, which universities or countries work on X, when and where the X sessions are, how many papers on X.
- **People:** "Who is Pedro Lopes?" opens a profile: affiliation, topics, where to find them day by day, sessions they chair, co-authors.
- **Places and types:** "papers from MIT", "who from Germany works on robots", "workshops", "what's on Wednesday".
- **People to meet:** "Who should I meet if I work on haptics?", "people to meet in accessibility on Tuesday", or just "Meet people", which reads your plan to work out what you care about. Each person comes with why (how much of their work is on the topic, awards, sessions they chair), when and where to catch them, and a tap to add their talks to your plan. Co-authors of exactly the same work are shown once, so one paper can't fill the list.
- **Planning:** "Plan my Tuesday around accessibility and AI" drafts a day (or the week) from the best-matching session in each time slot, with no clashes and around what you've already saved. Save it in one tap.
- **Now and next:** during CHI, "What's on now?" says where you should be, what's next in your plan and how long you have, and what's happening now or starting next, ranked by what your plan is about. Before CHI it counts down and offers a preview of any moment, e.g. "Preview Tuesday at 10:45" (and "Stop previewing").
- **Contact card:** "My contact card" (or the menu) makes a QR code of the details you choose to share. Anyone can scan it with their phone camera, without CHI Kit. The details travel in the link's `#` part, which browsers never send to a server. Opening someone's code lets you add them to "People you met", with a note and the session you were in, or save them to your phone's contacts.
- **Notes:** "Take a note", the Note button on any paper or session, or "Your notes" in the menu. Type, dictate with the keyboard's mic, or add photos. A note started from the menu is filed under the session on now in your plan. "Read text" reads a photo of a poster, slide or badge on the phone, then matches it to the programme: it finds the paper and the people named, and can file the note under that paper. Notes and photos are kept in the browser's IndexedDB.
- **Your CHI recap:** "My CHI recap" (or the menu) sums up your CHI in numbers (sessions, papers, notes, photos, people met, countries) and your top topics, then lists your latest notes, the people to follow up with and the papers to read. "Share or copy my recap" gives a plain-text copy to keep or send.
- **What people are saying (demo):** a feed of posts about CHI 2027 from Bluesky, Mastodon, LinkedIn, X and Reddit, with a filter per platform. For now the posts are clearly labelled examples by made-up people, and tapping one opens the platform's home page. "Post about CHI" opens each platform's own compose page with #CHI2027 ready; people sign in there. A live feed needs each platform's API.
- **Your plan:** "what have I saved", "my plan for Tuesday", "saved workshops". Saving is the bookmark on any item. If something you save overlaps your plan, you're told straight away and can keep one, keep both, or move it to another time it runs. The plan marks clashes, free time and moves to another part of the venue.

## Data

Source: https://chidigitalexperience.org/programme-data/. Raw feeds live in `data/<edition>/latest.json`. Two build steps turn them into what the app loads:

```bash
python3 -I tools/build_app_data.py data/chi2026/latest.json data/app/chi2026
python3 -I tools/build_chat_index.py data/app/chi2026 data/chi2026/latest.json
```

(Same for `data/sandbox/latest.json` → `data/app/sandbox`.)

- `programme.json` (~1.3 MB): items, sessions, rooms, people and institutions. LaTeX that authors pasted into titles is stripped, and times come from each session's time slot, in the conference's time zone.
- `abstracts.json` (~3 MB): loaded when it's first needed.
- `knowledge.json` (~750 KB): which items are really about each of 28 topics (an item counts when the topic is in its title or session name, or comes up at least twice in its abstract), the words people use for each topic, and each person's affiliations and the sessions they chair. The feed has no bios, photos or profile links.

When the CHI 2027 feed goes live in April 2027, download it to `data/chi2027/latest.json` and run both commands with `data/app/chi2027`.

## Licence and privacy

CHI Kit's code is under the MIT License (see `LICENSE`). Two parts keep their own licences: `data/` (CC BY-NC-SA 4.0, below) and `vendor/tesseract/` (Apache License 2.0).

The text reader is [Tesseract.js](https://github.com/naptha/tesseract.js) 7.0.0 with its English data, included under `vendor/tesseract` (Apache License 2.0). It is loaded only when someone taps "Read text", and runs on the phone.

The Pittsburgh photo (`assets/pittsburgh.jpg`, the Roberto Clemente Bridge) is by Richard Freeman, from [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Pittsburgh,PA_(4289091713).jpg), under CC BY 2.0. The credit is shown under the photo.

Programme data © ACM CHI, licensed under CC BY-NC-SA 4.0. The credit line is shown on the start screen and in the menu. The files under `data/` are derived from that data and carry the same licence.

CHI Kit collects nothing. Your notes and their photos stay in the browser's IndexedDB. Your plan, your conversations (the current one and up to eight past ones), your contact card and the people you met are kept in the browser's localStorage, on your device only. "Clear conversation history" in the menu removes them.
