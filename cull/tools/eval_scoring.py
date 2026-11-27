"""Check how often each scoring formula's top frame is one the photographer selected."""
import json, math, sys, os
job = sys.argv[1]; export = sys.argv[2]
J = lambda f: os.path.join(job, f)
a = {x['n']: x for x in json.load(open(J('analysis.json')))}
fm = {int(k): v for k, v in json.load(open(J('facemetrics.json'))).items()}
user = {p['id']: (p.get('rating') or 0) for p in json.load(open(export))['photos']}
def F(n): return [f for f in fm.get(a[n]['id'], []) if f['px'] >= 250]
def eyes(f): return max(f['le'], f['re']) if 'le' in f and 're' in f else None
def feats(n):
    fs = F(n); x = a[n]
    g = min(math.log(max(x['top4'], 1)) / math.log(3000), 1)
    if not fs: return dict(g=g, sh=0, q=0, size=0, cut=0, closed=0, nf=0, allf=len(fm.get(x['id'], [])))
    return dict(g=g, sh=sum(min(math.log(max(f['fs'], 1)) / math.log(400), 1.2) for f in fs) / len(fs),
                q=sum(f.get('q', 0) for f in fs) / len(fs), size=min(max(f['h'] for f in fs) / 0.12, 1),
                cut=any(f['x'] < .02 or f['y'] < .02 or f['x'] + f['w'] > .98 for f in fs),
                closed=sum(1 for f in fs if eyes(f) is not None and eyes(f) < .15), nf=len(fs),
                allf=len(fm.get(x['id'], [])))
forms = {
 'v1': lambda f: f['q'] + .6 * f['sh'] + .15 * f['g'] - .7 * (f['closed'] > 0),
 'v2': lambda f: .9 * f['sh'] + .35 * f['q'] + .25 * f['size'] + .15 * f['g'] - .7 * (f['closed'] > 0) - .3 * f['cut'],
 'sharp+q': lambda f: .9 * f['sh'] + .5 * f['q'] + .15 * f['g'] - .7 * (f['closed'] > 0),
 'q+sharp+nf': lambda f: f['q'] + .6 * f['sh'] + .15 * f['g'] + .1 * f['nf'] - .7 * (f['closed'] > 0),
 'q+sharp+allf': lambda f: f['q'] + .6 * f['sh'] + .15 * f['g'] + .05 * min(f['allf'], 10) - .7 * (f['closed'] > 0),
 'q+sharp-cut': lambda f: f['q'] + .6 * f['sh'] + .15 * f['g'] - .7 * (f['closed'] > 0) - .3 * f['cut'],
}
sets = []
for l in open(J('dec_v2.txt')):
    p = l.split()
    if not p or p[0] in ('R', 'C') or p[0].startswith('#'): continue
    ns = []
    for part in p[1].split(','):
        lo, _, hi = part.partition('-'); ns += range(int(lo), int(hi or lo) + 1)
    u2 = [n for n in ns if user[a[n]['id']] == 2]
    if u2 and len(ns) > 1: sets.append((ns, u2))
for name, fn in forms.items():
    hit = sum(max(ns, key=lambda n: fn(feats(n))) in u2 for ns, u2 in sets)
    print(f'{name:14s} top pick is one of yours in {hit}/{len(sets)} sets')
