import json, sys, collections
d = json.load(open(sys.argv[1]))
C=d['contents']; P={p['id']:p for p in d['people']}; TS={t['id']:t for t in d['timeSlots']}; R={r['id']:r for r in d['rooms']}
S=d['sessions']
print("sessions per timeslot max:", max(collections.Counter(s.get('timeSlotId') for s in S).values()))
ct={t['id']:t['name'] for t in d['contentTypes']}
print("session typeIds:", [(ct.get(k,k),n) for k,n in collections.Counter(s['typeId'] for s in S).most_common(10)])
s=[s for s in S if s.get('description')][0]; print("session desc ex:", s['name'], '|', s['description'][:160])
print("abstract len: min", min(len(c.get('abstract') or '') for c in C), "max", max(len(c.get('abstract') or '') for c in C))
apc=[len(c['authors']) for c in C]; print("authors/content max", max(apc), "avg", round(sum(apc)/len(apc),1))
cnt=collections.Counter(a.get('personId') for c in C for a in c['authors']); print("max items per person:", cnt.most_common(1)[0][1])
print("events:", [(e['name'], ct.get(e['typeId'])) for e in d['events']])
inst=collections.Counter(a['affiliations'][0]['institution'] for c in C for a in c['authors'] if a.get('affiliations')); print("top institutions:", inst.most_common(5))
ctry=collections.Counter(a['affiliations'][0].get('country') for c in C for a in c['authors'] if a.get('affiliations')); print("countries:", len(ctry), ctry.most_common(5))
# how does a paper get its time: session -> timeslot
c=[c for c in C if c['typeId']==[k for k,v in ct.items() if v=='Paper'][0]][0]
s=next(x for x in S if x['id']==c['sessionIds'][0]); t=TS.get(s.get('timeSlotId'))
print("paper->session->slot:", c['title'][:50], '|', s['name'], '|', R.get(s.get('roomId'),{}).get('name'), '|', t)
print("session order index? contentIds len", len(s['contentIds']))
# posters in multiple sessions
multi=[c for c in C if len(c['sessionIds'])>1]; print("multi-session types:", collections.Counter(ct[c['typeId']] for c in multi))
print("rooms no capacity:", sum(r.get('capacity') is None for r in d['rooms']))
print("days:", sorted({__import__('datetime').datetime.utcfromtimestamp((t['startDate']/1000)+d['conference']['timeZoneOffset']*60).strftime('%a %d') for t in d['timeSlots']}))
print("parallel sessions in busiest slot:", max(collections.Counter(s.get('timeSlotId') for s in S if s.get('timeSlotId')).values()))
