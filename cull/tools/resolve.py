import json, math, os, sys
from collections import Counter

S = os.path.dirname(os.path.abspath(__file__))
os.chdir(S)
a = json.load(open('analysis.json'))
byn = {x['n']: x for x in a}
fm = {int(k): v for k, v in json.load(open('facemetrics.json')).items()}
CLOSED, SQUINT, MINPX = 0.15, 0.185, 250


def eyes(f):
    if 'le' not in f or 're' not in f:
        return None
    return max(f['le'], f['re'])


def face_info(n):
    fs = [f for f in fm.get(byn[n]['id'], []) if f['px'] >= MINPX]
    closed = sum(1 for f in fs if eyes(f) is not None and eyes(f) < CLOSED)
    squint = sum(1 for f in fs if eyes(f) is not None and CLOSED <= eyes(f) < SQUINT)
    return fs, closed, squint


def score(n):
    x = byn[n]
    fs, closed, squint = face_info(n)
    g = min(math.log(max(x['top4'], 1)) / math.log(3000), 1)
    if not fs:
        return 0.3 * g, fs, closed
    q = sum(f.get('q', 0) for f in fs) / len(fs)
    sh = sum(min(math.log(max(f['fs'], 1)) / math.log(400), 1.2) for f in fs) / len(fs)
    s = q + 0.6 * sh + 0.15 * g - 0.7 * (closed > 0) - 0.25 * closed / len(fs) - 0.1 * squint / len(fs)
    return s, fs, closed


def parse_ns(spec):
    out = []
    for part in spec.split(','):
        if '-' in part:
            lo, hi = map(int, part.split('-')); out += range(lo, hi + 1)
        else:
            out.append(int(part))
    return out


rating, why, sets = {}, {}, []
for line in open('dec.txt'):
    line = line.strip()
    if not line or line.startswith('#'):
        continue
    kind, spec, *rest = line.split()
    ns = parse_ns(spec)
    if kind == 'R':
        rating[ns[0]] = int(rest[0]); why[ns[0]] = 'single'
    elif kind == 'C':
        n = ns[0]; s, fs, closed = score(n)
        rating[n] = 2 if (fs and not closed and s > 0.95) else (1 if s > 0.5 or not fs else 0)
        why[n] = f'check s={s:.2f}'
    else:
        sc = {n: score(n) for n in ns}
        best = max(ns, key=lambda n: sc[n][0])
        top = {'S': 2, 'S1': 1, 'V': 2}[kind]
        rest_r = 1 if kind == 'V' else 0
        bs, bfs, bclosed = sc[best]
        if top == 2 and bclosed:
            top = 1  # every frame has a blink: keep as maybe, not a select
        for n in ns:
            rating[n] = top if n == best else rest_r
            why[n] = f'{kind} {spec} best=#{best}'
        sets.append((kind, ns, best, {n: round(sc[n][0], 2) for n in ns}))

# singles marked 2 with a blink on a sizeable face drop to 1
for n, r in list(rating.items()):
    if why[n] == 'single' and r == 2:
        _, closed, _ = face_info(n)
        if closed:
            rating[n] = 1; why[n] = 'single, blink'

missing = [n for n in byn if n not in rating]
print('missing', missing[:20], len(missing))
print('counts', sorted(Counter(rating.values()).items()))
json.dump({'rating': rating, 'why': why, 'sets': sets}, open('resolved.json', 'w'))

# promotions toward the ~200-250 select target
set_best = {tuple(ns): best for kind, ns, best, _ in sets}
promoted, skipped = [], []
for line in open('promote.txt'):
    p = line.split()
    if not p or p[0].startswith('#'):
        continue
    if p[0] == 'PS':
        best = set_best[tuple(parse_ns(p[1]))]
        _, closed, _ = face_info(best)
        (skipped if closed else promoted).append(best)
    else:
        for n in map(int, p[1:]):
            _, closed, _ = face_info(n)
            (skipped if closed or rating[n] != 1 else promoted).append(n)
for n in promoted:
    rating[n] = 2; why[n] += ' +promoted'
# manual override: smiling frame #5 over neutral #4 in the solo arch set
rating[4], rating[5] = 0, 2
print('promoted', len(promoted), 'skipped', skipped)
print('final', sorted(Counter(rating.values()).items()))
json.dump({'rating': rating, 'why': why, 'sets': sets}, open('resolved.json', 'w'))
