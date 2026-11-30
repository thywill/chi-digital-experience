import json, sys, collections
d = json.load(open(sys.argv[1]))
print("top keys:", {k: (len(v) if isinstance(v,(list,dict)) else v) for k,v in d.items() if k!='cc_licence'})
print("licence:", d.get('cc_licence'))
print("conference:", d['conference'])
for k in ['rooms','tracks','sessions','events','contents','people','recognitions','floors','contentTypes','timeSlots','sponsors']:
    v = d.get(k)
    if isinstance(v, list) and v:
        keys = collections.Counter(kk for x in v for kk in x)
        print(f"\n== {k} ({len(v)}) keys:", dict(keys))
        print(json.dumps(v[0], ensure_ascii=False)[:700])
