"""Per set: did each version give the moment the same number of selects as the photographer?"""
import json, os, sys, collections
job, export = sys.argv[1], sys.argv[2]
J = lambda f: os.path.join(job, f)
a = {x['n']: x for x in json.load(open(J('analysis.json')))}
user = {p['id']: (p.get('rating') or 0) for p in json.load(open(export))['photos']}
v1 = {int(n): r for n, r in json.load(open(J('resolved.json')))['rating'].items()}
v2 = {int(n): r for n, r in json.load(open(J('resolved_v2.json'))).items()}
st = collections.defaultdict(lambda: collections.Counter())
for l in open(J('dec_v2.txt')):
    p = l.split()
    if not p or p[0] in ('R', 'C') or p[0].startswith('#'): continue
    ns = []
    for part in p[1].split(','):
        lo, _, hi = part.partition('-'); ns += range(int(lo), int(hi or lo) + 1)
    u = sum(user[a[n]['id']] == 2 for n in ns)
    for name, v in (('v1', v1), ('v2', v2)):
        c = sum(v[n] == 2 for n in ns)
        st[p[0]][name + (' exact' if c == u else ' under' if c < u else ' over')] += 1
    st[p[0]]['sets'] += 1
    if p[0] == 'SPK':
        st[p[0]]['v1 speaker with no select'] += sum(v1[n] == 2 for n in ns) == 0
        st[p[0]]['v2 speaker with no select'] += sum(v2[n] == 2 for n in ns) == 0
for k, c in st.items():
    print(k, dict(sorted(c.items())))
