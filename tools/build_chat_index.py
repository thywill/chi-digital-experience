"""Build the chat's knowledge file: which program items are really about which topic.

Usage: python3 -I tools/build_chat_index.py data/app/chi2026 [data/chi2026/latest.json]

Reads programme.json and abstracts.json from that folder and writes knowledge.json:
  topics – for each topic in TAXONOMY: its label, the words people use for it, and the items about it,
           strongest first. An item counts as "about" a topic when the topic is in its title (3) or its
           session's name (2), or comes up at least twice in its abstract (1). A passing mention doesn't count,
           which is what keeps "who is presenting on AI" from returning every paper that says "AI" once.
  people – (when the original feed is given) each person's affiliations as indexes into affs
           [institution, department, city, state, country], most used first, and the sessions they chair.
           The feed has no bios, photos, titles or links, so a profile is built from these and from the program.
The chat (chat.html) reads this file; app.html doesn't need it.
"""
import json, re, sys, pathlib

base = pathlib.Path(sys.argv[1])
P = json.load(open(base / "programme.json", encoding="utf-8"))
A = json.load(open(base / "abstracts.json", encoding="utf-8"))

# label, words people type for it (matched in the question), patterns that mark an item as about it.
# Patterns are case-insensitive unless they start with (?-i:...) — used for short acronyms like AI or VR.
TAXONOMY = [
    ("ai", "AI", ["ai", "a.i.", "artificial intelligence", "llm", "llms", "large language model", "large language models", "genai",
                  "generative ai", "gen ai", "machine learning", "ml", "chatgpt", "gpt", "chatbot", "chatbots", "ai agents", "agents", "copilot"],
     [r"(?-i:\bAI\b)", r"(?-i:\bLLMs?\b)", r"(?-i:\bGPT)", r"\bartificial intelligence", r"\blarge language model", r"\bgenerative (?:ai|model|tool|system)",
      r"\bgenai\b", r"\bmachine learning", r"\bchatgpt", r"\bchatbots?\b", r"\bconversational agents?", r"\bfoundation models?", r"\bdeep learning",
      r"\bneural network", r"\bai[- ]generated", r"\bai[- ](?:assisted|powered|driven|based)", r"\bagentic\b", r"\bai agents?\b", r"\bcopilot"]),
    ("xr", "VR and AR", ["vr", "ar", "xr", "mr", "virtual reality", "augmented reality", "mixed reality", "extended reality", "immersive", "metaverse", "headset"],
     [r"(?-i:\b(?:VR|AR|XR|MR)\b)", r"\bvirtual reality", r"\baugmented reality", r"\bmixed reality", r"\bextended reality", r"\bimmersive", r"\bhead[- ]mounted display", r"\bmetaverse", r"\bvision pro\b", r"\bquest 3\b"]),
    ("accessibility", "accessibility", ["accessibility", "accessible", "a11y", "disability", "disabilities", "disabled", "blind", "low vision", "deaf",
                                        "hard of hearing", "screen reader", "assistive", "neurodivergent", "autism", "autistic", "adhd", "dyslexia", "wheelchair"],
     [r"\baccessib", r"\bdisabilit", r"\bdisabled\b", r"\bblind\b", r"\blow[- ]vision", r"\bvisually impaired", r"\bdeaf", r"\bhard of hearing", r"\bscreen[- ]readers?",
      r"\bassistive", r"\bneurodiver", r"\bautis", r"\badhd\b", r"\bdyslexi", r"\bwheelchair", r"\baphasia", r"\bsign language", r"\bBLV\b"]),
    ("health", "health", ["health", "healthcare", "medical", "medicine", "clinical", "clinic", "patients", "doctors", "nurses", "hospital", "wellbeing", "well-being"],
     [r"\bhealth", r"\bmedical", r"\bclinic", r"\bpatients?\b", r"\bhospital", r"\bclinicians?", r"\bnurs(?:e|es|ing)\b", r"\bdiagnos", r"\bwell[- ]?being", r"\bchronic", r"\bcaregiv"]),
    ("mental", "mental health", ["mental health", "depression", "anxiety", "stress", "therapy", "loneliness", "mindfulness", "emotional wellbeing"],
     [r"\bmental health", r"\bdepressi", r"\banxiety", r"\bstress\b", r"\btherap", r"\bloneliness", r"\bmindful", r"\bsuicid", r"\bemotion regulation", r"\bpsycholog(?:ical)? (?:distress|wellbeing)"]),
    ("kids", "children and families", ["children", "child", "kids", "kid", "teens", "teenagers", "youth", "adolescents", "families", "family", "parents", "parenting"],
     [r"\bchild", r"\bkids?\b", r"\bteen", r"\byouth", r"\badolescen", r"\bfamil(?:y|ies)\b", r"\bparent"]),
    ("education", "education", ["education", "learning", "teaching", "students learning", "classroom", "school", "schools", "teachers", "tutoring", "edtech"],
     [r"\beducat", r"\bclassroom", r"\bteachers?\b", r"\bteaching\b", r"\bschools?\b", r"\btutor", r"\blearners?\b", r"\bcurricul", r"\bmoocs?\b", r"\bcomputing education"]),
    ("privacy", "privacy and security", ["privacy", "security", "surveillance", "data protection", "tracking", "passwords", "scams", "fraud"],
     [r"\bprivacy", r"\bsecurity\b", r"\bsurveillance", r"\bpasswords?", r"\bscams?\b", r"\bfraud", r"\bphishing", r"\bdata protection", r"\bconsent\b"]),
    ("games", "games", ["games", "game", "gaming", "play", "playful", "esports", "video games"],
     [r"\bgames?\b", r"\bgaming", r"\bgameplay", r"\bplayful", r"\besports?", r"\bplayers?\b", r"\bgamif"]),
    ("sustainability", "sustainability", ["sustainability", "sustainable", "climate", "environment", "environmental", "energy", "carbon", "green"],
     [r"\bsustainab", r"\bclimate", r"\benvironmental", r"\benergy consumption", r"\bcarbon", r"\bdecarboni", r"\brecycl", r"\bmore[- ]than[- ]human", r"\becolog"]),
    ("robots", "robots", ["robots", "robot", "robotics", "hri", "human-robot interaction", "drones", "drone"],
     [r"\brobot", r"(?-i:\bHRI\b)", r"\bhuman-robot", r"\bdrones?\b", r"\bcobots?\b"]),
    ("creativity", "creativity", ["creativity", "creative", "art", "arts", "artists", "music", "musicians", "design practice", "craft", "crafts", "writing", "writers", "storytelling"],
     [r"\bcreativ", r"\bartists?\b", r"\bartistic", r"\bmusic", r"\bcraft", r"\bcreative writing", r"\bwriters?\b", r"\bstorytell", r"\bdance", r"\bperformance art", r"\bfilmmak", r"\billustrat"]),
    ("older", "older adults", ["older adults", "older adult", "aging", "ageing", "elderly", "seniors", "dementia"],
     [r"\bolder adults?", r"\baging\b", r"\bageing\b", r"\belderly", r"\bseniors?\b", r"\bdementia", r"\blater life"]),
    ("wearables", "wearables and haptics", ["wearables", "wearable", "haptics", "haptic", "smartwatch", "smartwatches", "on-body", "e-textiles", "touch feedback"],
     [r"\bwearable", r"\bhaptic", r"\bsmartwatch", r"\bon-body", r"\be-textile", r"\btactile", r"\bvibrotactile", r"\bexoskeleton"]),
    ("viz", "data visualization", ["visualization", "visualisation", "data visualization", "dataviz", "charts", "dashboards", "visual analytics"],
     [r"\bvisuali[sz]ation", r"\bcharts?\b", r"\bdashboards?", r"\bvisual analytics", r"\binfographic"]),
    ("social", "social media", ["social media", "online communities", "online community", "tiktok", "instagram", "reddit", "twitter", "youtube", "influencers", "content creators", "moderation"],
     [r"\bsocial media", r"\bonline communit", r"\btiktok", r"\binstagram", r"\breddit", r"\btwitter", r"\byoutube", r"\binfluencer", r"\bcontent creators?", r"\bcontent moderation", r"\bmoderators?\b"]),
    ("misinfo", "misinformation", ["misinformation", "disinformation", "fake news", "fact-checking", "fact checking", "deepfakes", "propaganda"],
     [r"\bmisinformation", r"\bdisinformation", r"\bfake news", r"\bfact[- ]check", r"\bdeepfake", r"\bpropaganda", r"\bconspira"]),
    ("fabrication", "fabrication", ["fabrication", "3d printing", "making", "makers", "maker", "prototyping", "shape-changing", "materials"],
     [r"\bfabricat", r"\b3d[- ]print", r"\bmakers?\b", r"\bmakerspace", r"\bshape[- ]changing", r"\blaser[- ]cut", r"\bknit", r"\bmaterial(?:s)? (?:design|interaction)"]),
    ("work", "the future of work", ["work", "workplace", "future of work", "workers", "gig work", "productivity", "remote work", "labor", "labour", "jobs"],
     [r"\bworkplace", r"\bfuture of work", r"\bworkers?\b", r"\bgig\b", r"\bcrowd ?work", r"\bproductivity", r"\bremote work", r"\blabou?r\b", r"\bemployees?\b", r"\bknowledge work"]),
    ("programming", "programming", ["programming", "programmers", "developers", "developer", "coding", "code", "software engineering", "end-user programming"],
     [r"\bprogramm", r"\bdevelopers?\b", r"\bcoding\b", r"\bsoftware engineer", r"\bsource code", r"\bcode generation", r"\bend-user program"]),
    ("cars", "cars and mobility", ["cars", "car", "driving", "drivers", "automotive", "autonomous vehicles", "self-driving", "mobility", "transport", "transportation"],
     [r"\bdriv(?:er|ers|ing)\b", r"\bautomotive", r"\bautonomous vehicles?", r"\bself-driving", r"\bvehicles?\b", r"\bin-car\b", r"\btakeover", r"\bpedestrians?", r"\bmobility"]),
    ("ethics", "ethics and fairness", ["ethics", "ethical", "fairness", "bias", "justice", "equity", "responsible ai", "harms", "inclusion", "diversity"],
     [r"\bethic", r"\bfairness", r"\bbias(?:es|ed)?\b", r"\bjustice", r"\bequit(?:y|able)", r"\bresponsible ai", r"\bharms?\b", r"\binclusi", r"\bdecoloni", r"\bfeminis", r"\bmarginali[sz]ed"]),
    ("civic", "civic tech", ["cities", "city", "civic", "urban", "government", "democracy", "public sector", "participation", "community organizing"],
     [r"\bcivic", r"\burban", r"\bcities\b", r"\bsmart city", r"\bgovernment", r"\bdemocra", r"\bpublic sector", r"\bpolic(?:y|ymakers)", r"\bcitizens?"]),
    ("sensing", "sensing", ["sensing", "sensors", "ubicomp", "ubiquitous computing", "iot", "internet of things", "smart home", "activity recognition"],
     [r"\bsensing\b", r"\bsensors?\b", r"\bubiquitous", r"(?-i:\bIoT\b)", r"\binternet of things", r"\bsmart home", r"\bactivity recognition", r"\bwi-?fi sensing", r"\bradar\b"]),
    ("input", "interaction techniques", ["input", "interaction techniques", "gestures", "gesture", "touch", "pointing", "text entry", "typing", "eye tracking", "gaze", "voice input"],
     [r"\binteraction techniques?", r"\bgestur", r"\btouch ?screen", r"\bpointing\b", r"\btext entry", r"\btyping\b", r"\beye[- ]tracking", r"\bgaze\b", r"\bmid-air", r"\bkeyboards?\b", r"\bpen input"]),
    ("voice", "voice interfaces", ["voice", "voice assistants", "conversational", "conversational agents", "speech", "alexa", "siri", "smart speakers"],
     [r"\bvoice (?:assistant|interface|interaction|user interface)", r"\bconversational", r"\bspeech\b", r"\balexa\b", r"\bsiri\b", r"\bsmart speaker"]),
    ("trust", "trust and explainability", ["trust", "explainability", "explainable ai", "xai", "transparency", "overreliance", "reliance", "interpretability"],
     [r"\btrust\b", r"\bexplainab", r"(?-i:\bXAI\b)", r"\btransparen", r"\bover-?reliance", r"\breliance\b", r"\binterpretab"]),
    ("global", "the Global South", ["global south", "africa", "african", "india", "indian", "latin america", "south asia", "developing countries", "ictd", "hci4d"],
     [r"\bglobal south", r"\bafric", r"\bindia\b", r"\bindian\b", r"\blatin americ", r"\bsouth asia", r"\bdeveloping countr", r"(?-i:\bICTD\b)", r"(?-i:\bHCI4D\b)", r"\bbangladesh", r"\bkenya", r"\bnigeria", r"\bpakistan", r"\bbrazil"]),
]

def compile_pat(p):
    if p.startswith("(?-i:"):
        return re.compile(p[5:-1])          # case-sensitive acronym
    return re.compile(p, re.I)

topics = []
sessions = P["sessions"]
for key, label, words, pats in TAXONOMY:
    res = [compile_pat(p) for p in pats]
    def hits(text):
        return sum(len(r.findall(text)) for r in res)
    scored = []
    for it in P["items"]:
        title = it["title"]
        sname = " · ".join(sessions[str(s)]["name"] for s in it["s"] if str(s) in sessions)
        ab = A.get(str(it["id"]), "")
        t, s, b = hits(title), hits(sname), hits(ab)
        score = (3 if t else 0) + (2 if s else 0) + (1 if b >= 2 else 0)
        if score:
            # strength: title beats session beats abstract; more abstract mentions break ties
            scored.append((it["id"], score * 10 + min(b, 9)))
    scored.sort(key=lambda x: -x[1])
    topics.append({"key": key, "label": label, "words": words, "items": [[i, s] for i, s in scored]})
    print(f"{key:15} {len(scored):5} items")

out = {"topics": topics}
if len(sys.argv) > 2:
    import collections
    feed = json.load(open(sys.argv[2], encoding="utf-8"))
    affs, aff_ix = [], {}
    per = collections.defaultdict(collections.Counter)
    def aff_id(f):
        row = [f.get("institution") or "", f.get("dsl") or "", f.get("city") or "", f.get("state") or "", f.get("country") or ""]
        k = tuple(row)
        if k not in aff_ix:
            aff_ix[k] = len(affs); affs.append(row)
        return aff_ix[k]
    for c in feed.get("contents", []):
        for a in c.get("authors") or []:
            for f in a.get("affiliations") or []:
                if f.get("institution"):
                    per[a["personId"]][aff_id(f)] += 1
    for p in feed.get("people", []):
        for f in p.get("affiliations") or []:
            if f.get("institution") and not per[p["id"]]:
                per[p["id"]][aff_id(f)] += 1
    chairs = collections.defaultdict(list)
    for s in feed.get("sessions", []) + feed.get("events", []):
        for pid in s.get("chairIds") or []:
            if str(s["id"]) in P["sessions"]:
                chairs[pid].append(s["id"])
    people = {}
    for pid in set(per) | set(chairs):
        e = {}
        if per[pid]: e["a"] = [i for i, _ in per[pid].most_common()]
        if chairs[pid]: e["c"] = chairs[pid]
        people[str(pid)] = e
    out["affs"], out["people"] = affs, people
    print("people", len(people), "affiliations", len(affs), "chairs", sum(1 for e in people.values() if "c" in e))
(base / "knowledge.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
print("wrote", base / "knowledge.json", round((base / "knowledge.json").stat().st_size / 1024), "KB")
