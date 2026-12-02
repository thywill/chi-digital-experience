"""Turn a CHI programme feed (chidigitalexperience.org schema v7) into the slim files the app loads.

Usage: python3 -I tools/build_app_data.py data/chi2026/latest.json data/app/chi2026

Writes:
  programme.json  – everything the lists need (~1 MB), no abstracts
  abstracts.json  – id -> abstract, loaded lazily when someone opens an item
Works unchanged for chi2023–chi2027 and the sandbox feed.
"""
import json, math, re, sys, collections, pathlib

src, out = sys.argv[1], pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
d = json.load(open(src, encoding="utf-8"))

# Which side of the bridge each content type lives on, by how people take part:
# Research is "listen and learn" (papers, journals, posters, keynotes); Community is "meet and make"
# (workshops, panels, meet-ups, demos, mentoring, events), where people gather around a topic.
COMMUNITY_TYPES = {"meet-ups", "interactive demos", "student mentoring program", "global plaza",
                   "global science program", "event", "competitions", "special interest groups",
                   "sigs", "social", "socials", "workshop", "workshops", "panel", "panels"}
EXCLUDE_TYPES = {"break"}

ctypes = {}
for t in d.get("contentTypes", []):
    name = (t.get("displayName") or t.get("name") or "Other").strip()
    key = (t.get("name") or "").strip().lower()
    if key in EXCLUDE_TYPES:
        continue
    ctypes[t["id"]] = {
        "name": t.get("name") or name,
        "color": t.get("color") or "#999999",
        "dur": t.get("duration") or 0,
        "track": "community" if key in COMMUNITY_TYPES else "research",
    }

floor_of = {}
for f in d.get("floors", []):
    for rid in f.get("roomIds") or []:
        floor_of[rid] = re.sub(r"^\d+\.\s*", "", f.get("name") or "")
rooms = {r["id"]: [r.get("name") or "Room TBC", floor_of.get(r["id"], ""), r.get("capacity")]
         for r in d.get("rooms", [])}
slots = {t["id"]: [t["startDate"], t["endDate"]] for t in d.get("timeSlots", [])}

people = {p["id"]: " ".join(x for x in [p.get("firstName"), p.get("middleInitial"), p.get("lastName")] if x).strip()
          for p in d["people"]}

# Institutions are de-duplicated into a lookup table to keep the file small.
insts, inst_idx = [], {}
def inst_id(a):
    aff = (a.get("affiliations") or [{}])[0]
    key = (aff.get("institution") or "", aff.get("country") or "")
    if not key[0]:
        return -1
    if key not in inst_idx:
        inst_idx[key] = len(insts); insts.append(list(key))
    return inst_idx[key]

sessions = {}
for s in d["sessions"]:
    t = ctypes.get(s.get("typeId"))
    sl = slots.get(s.get("timeSlotId"))
    sessions[s["id"]] = {
        "name": s["name"], "type": s.get("typeId"), "room": s.get("roomId"),
        "start": sl[0] if sl else None, "end": sl[1] if sl else None,
        "items": s.get("contentIds") or [], "desc": (s.get("description") or "")[:240],
        "chairs": [people.get(i, "") for i in s.get("chairIds") or [] if people.get(i)],
    }

def clean(s):
    """Authors paste LaTeX into the submission system; ~300 titles/abstracts carry it."""
    if not s:
        return s
    s = re.sub(r"\\(?:del|footnote)\{[^{}]*\}", "", s)                      # deleted text, footnotes
    for _ in range(3):                                                      # unwrap \cmd{x} → x (nested)
        s = re.sub(r"\\[a-zA-Z]+\*?\{([^{}]*)\}", r"\1", s)
    s = s.replace("\\$", "\x00")                                            # escaped dollars are real money
    s = re.sub(r"\$\^\{?([^${}]*)\}?\$", r"\1", s)                           # $^{2}$ → 2
    # inline maths only when it looks like TeX, so "$3 … $5" prices survive
    s = re.sub(r"\$([^$]{1,40})\$", lambda m: re.sub(r"[\\{}^_]", "", m.group(1)) if re.search(r"[\\^_{}]", m.group(1)) else m.group(0), s)
    s = s.replace("\x00", "$")
    s = re.sub(r"\\(?:begin|end)\{[^}]*\}", "", s)
    s = re.sub(r"\\([%&#_])", r"\1", s)
    s = re.sub(r"\\[a-zA-Z]+\b\s?", "", s)                                  # leftover macros like \sysName
    s = s.replace("``", "“").replace("''", "”").replace("~", " ")
    return re.sub(r"[ \t]{2,}", " ", s).strip()

items, abstracts, texts = [], {}, {}
used_people = set()
for c in d["contents"]:
    t = ctypes.get(c.get("typeId"))
    if not t or c.get("isBreak"):
        continue
    sids = [sid for sid in c.get("sessionIds") or [] if sid in sessions]
    authors = []
    for a in c.get("authors") or []:
        pid = a.get("personId")
        if pid in people:
            authors.append([pid, inst_id(a)]); used_people.add(pid)
    addons = c.get("addons") or {}
    doi = (addons.get("doi") or {}).get("url")
    video = next((v.get("url") for v in addons.values() if isinstance(v, dict) and v.get("type") == "video"), None)
    items.append({
        "id": c["id"], "type": c["typeId"], "title": clean(c["title"]), "s": sids,
        "a": authors, "award": c.get("award"), "doi": doi, "video": video,
    })
    if c.get("abstract"):
        abstracts[c["id"]] = clean(c["abstract"])
    texts[c["id"]] = (c["title"] + " " + (c.get("abstract") or ""))

# Events carry their own times. Remote "video presentation" containers are not real gatherings.
for e in d.get("events", []):
    if re.match(r"video presentations", e["name"], re.I):
        continue
    sid = -e["id"]
    sessions[sid] = {"name": e["name"], "type": e.get("typeId"), "room": e.get("roomId"),
                     "start": e.get("startDate"), "end": e.get("endDate"), "items": [sid],
                     "desc": (e.get("description") or "")[:240], "chairs": []}
    ev_type = e.get("typeId") if e.get("typeId") in ctypes else next(
        (k for k, v in ctypes.items() if v["name"].lower() == "event"), None)
    if ev_type is None:
        ev_type = -1; ctypes[-1] = {"name": "Event", "color": "#999999", "dur": 0, "track": "community"}
    ctypes[ev_type]["track"] = "community"
    items.append({"id": sid, "type": ev_type, "title": e["name"], "s": [sid], "a": [],
                  "award": None, "doi": None, "video": None,
                  "invite": bool(re.search(r"invitation only", e["name"], re.I))})
    if e.get("description"):
        abstracts[sid] = e["description"]
    texts[sid] = e["name"] + " " + (e.get("description") or "")

# ---- Related items across the bridge (keywords are empty in the feed, so use title+abstract TF-IDF) ----
STOP = set("""a an the and or of to in for on with by from as at is are be this that these those we our
their its it into using use used via how what when which who why can may also between within through
study studies paper research design designs designing based towards toward approach approaches new
participants findings results present explore explores exploring understanding understand work
people user users human hci interaction interactive system systems technology technologies chi""".split())
def toks(s):
    return [w for w in re.findall(r"[a-z][a-z\-]{2,}", s.lower()) if w not in STOP]
df = collections.Counter()
tf = {}
for iid, txt in texts.items():
    c = collections.Counter(toks(txt)); tf[iid] = c; df.update(c.keys())
N = len(texts)
vec = {}
for iid, c in tf.items():
    v = {w: (1 + math.log(n)) * math.log(N / df[w]) for w, n in c.items() if df[w] > 1}
    norm = math.sqrt(sum(x * x for x in v.values())) or 1
    vec[iid] = {w: x / norm for w, x in v.items()}
track_of = {it["id"]: ctypes[it["type"]]["track"] for it in items}
research = [i for i in vec if track_of.get(i) == "research"]
community = [i for i in vec if track_of.get(i) == "community"]
# inverted index on the community side keeps this fast
inv = collections.defaultdict(list)
for i in community:
    for w, x in vec[i].items(): inv[w].append((i, x))
rel = collections.defaultdict(list)
for r in research:
    score = collections.Counter()
    for w, x in vec[r].items():
        for i, y in inv.get(w, ()): score[i] += x * y
    for i, sc in score.most_common(2):
        if sc >= 0.12:
            rel[r].append([i, round(sc, 3)]); rel[i].append([r, round(sc, 3)])
for it in items:
    r = sorted(rel.get(it["id"], []), key=lambda x: -x[1])[:3]
    if r: it["rel"] = [x[0] for x in r]

conf = d["conference"]
programme = {
    "source": src.split("/data/")[-1] if "/data/" in src else src,
    "licence": f"Programme data © ACM {conf.get('name', 'CHI')}, licensed under CC BY-NC-SA 4.0.",
    "conf": {"name": conf.get("name"), "start": conf["startDate"], "end": conf["endDate"],
             "tz": conf.get("timeZoneName") or "UTC", "location": conf.get("location"), "year": conf.get("year")},
    "types": ctypes, "rooms": rooms, "sessions": sessions, "items": items,
    "people": {pid: people[pid] for pid in used_people}, "insts": insts,
}
(out / "programme.json").write_text(json.dumps(programme, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
(out / "abstracts.json").write_text(json.dumps(abstracts, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"{conf.get('name')}: {len(items)} items, {len(sessions)} sessions, {len(programme['people'])} people, "
      f"{sum(1 for i in items if i.get('rel'))} with related, "
      f"programme {(out/'programme.json').stat().st_size//1024} KB, abstracts {(out/'abstracts.json').stat().st_size//1024} KB")
