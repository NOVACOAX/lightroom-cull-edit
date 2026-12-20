"""Turn a job's dec_v2.txt plus face metrics into 0/1/2 ratings (v2, after the 2026-10-31 review).

usage: python3 -I resolve_v2.py <job_dir> [user_export.json] [--dec dec_v3.txt]
With a Lightroom export of the photographer's ratings, also prints how well v2 matches them.
--dec reads another label file and writes resolved_<name>.json instead of resolved_v2.json (backtests).

dec_v2.txt kinds:
  R n r        fixed rating
  C n          decide from face metrics
  S a-b        duplicates: the best frame is a select (rating 2), rest 0. One select only;
               use KEY for a repeated scene that deserves 2 (DJ booth, crowd at the headliner).
  S1 a-b       duplicates of a minor moment: best 1 (2 if it scores >= S1_PROMOTE), rest 0
  V a-b        varied poses: best 2, rest 1
  SPK a-b      one speaker, all their frames: 1 select, 2 when 5+ frames or both orientations,
               3 when 15+ frames; one per orientation first. Every speaker gets at least 1.
  GRP a-b      one sitting of a person or small group (under ~8 people): 1 select, 2 when 6+ frames
               (2026-11-14-15: 125 of 137 sittings of 2-5 frames kept 1; 7 of 13 sittings of 6+ kept 2).
               A person's separate visits or locations are separate GRP sets, not one merged set.
               So is a change of framing or pose inside one sitting: full length -> close vertical,
               seated, back turned, a friend joining (2026-12-05-06: they kept one of each).
  BIG a-b      large group (~8+ people, judged on the contact sheet): 2 selects, 3 when 7+ frames
  KEY a-b      key moment (blessing, cake, gifts): 1 select, 2 when 6+ frames, 3 when 10+
  PEAK a-b     the night's peak headliner run (crowd packed round the booth): half the frames
               (2026-11-21-22: they kept 6 of 11 and 3 of 7; KEY gave 3 and 2)
  REP a-b      a scene already covered earlier in the night (the headliner back at the same booth,
               the same dance-off again): 0 selects (2026-11-28-29: they kept 2 of my 24 there,
               and 0 of the late packed run)
  SW a b       swap the ratings of frames a and b after every set is rated: the focus check
               (tools/focuscheck.py) found the select's subject soft and frame b sharp
  F n r        final rating, set after the blink pass: for a frame checked by eye whose blink flag
               is wrong (eyes looking down read as closed; a tiny far face in a crowd)
In SPK/GRP/KEY/PEAK the runner-up frames get 1, the rest 0.
"""
import json, math, os, sys
from collections import Counter

args = sys.argv[1:]
dec = 'dec_v2.txt'
if '--dec' in args:
    i = args.index('--dec'); dec = args[i + 1]; del args[i:i + 2]
job = args[0]
J = lambda f: os.path.join(job, f)
a = json.load(open(J('analysis.json')))
byn = {x['n']: x for x in a}
fm = {int(k): v for k, v in json.load(open(J('facemetrics.json'))).items()}
CLOSED, SQUINT, MINPX = 0.15, 0.185, 250
S1_PROMOTE = 1.15  # an S1 winner this strong is still a select
DARK_LUM = 30  # mean luma of the original JPEG below this = flash misfire


def eyes(f):
    return max(f['le'], f['re']) if 'le' in f and 're' in f else None


def face_info(n):
    fs = [f for f in fm.get(byn[n]['id'], []) if f['px'] >= MINPX]
    closed = sum(1 for f in fs if eyes(f) is not None and eyes(f) < CLOSED)
    squint = sum(1 for f in fs if eyes(f) is not None and CLOSED <= eyes(f) < SQUINT)
    return fs, closed, squint


def score(n):
    """Expression quality + face sharpness, minus blinks. Matched the photographer's pick in 85% of sets."""
    x = byn[n]
    fs, closed, squint = face_info(n)
    g = min(math.log(max(x['top4'], 1)) / math.log(3000), 1)
    # flash didn't fire (2026-11-08-09: 67 such frames rejected, 6 kept)
    dark = 0.8 * (x['lum'] < DARK_LUM)
    if not fs:
        return 0.3 * g - dark
    q = sum(f.get('q', 0) for f in fs) / len(fs)
    sh = sum(min(math.log(max(f['fs'], 1)) / math.log(400), 1.2) for f in fs) / len(fs)
    return q + 0.6 * sh + 0.15 * g - 0.7 * (closed > 0) - 0.25 * closed / len(fs) - 0.1 * squint / len(fs) - dark


def ham(i, j):
    return bin(byn[i]['dh'] ^ byn[j]['dh']).count('1')


def portrait(n):
    return byn[n]['h'] > byn[n]['w']


def pick(ns, k, by_orientation=False):
    """Up to k winners, best first, each visibly different from the ones already picked."""
    ranked = sorted(ns, key=score, reverse=True)
    chosen = []
    if by_orientation:
        for want in (False, True):
            best = [n for n in ranked if portrait(n) == want]
            if best and len(chosen) < k:
                chosen.append(best[0])
    for n in ranked:
        if len(chosen) >= k:
            break
        if n not in chosen and all(ham(n, c) >= 4 or portrait(n) != portrait(c) for c in chosen):
            chosen.append(n)
    for n in ranked:  # fall back to near-duplicates if the set is too uniform
        if len(chosen) >= k:
            break
        if n not in chosen:
            chosen.append(n)
    runner = [n for n in ranked if n not in chosen][:1]
    return chosen, runner


def parse_ns(spec):
    out = []
    for part in spec.split(','):
        lo, _, hi = part.partition('-')
        out += range(int(lo), int(hi or lo) + 1)
    return out


rating = {}
set_of = {}  # frame -> the members of its labelled set
swaps = []   # "SW a b": swap the ratings of frames a and b once every set is rated
final = {}   # "F n r": by-eye rating that overrides the blink pass
for line in open(J(dec)):
    p = line.split()
    if not p or p[0].startswith('#'):
        continue
    if p[0] == 'SW':
        swaps.append((int(p[1]), int(p[2])))
        continue
    if p[0] == 'F':
        final[int(p[1])] = int(p[2])
        continue
    kind, ns = p[0], parse_ns(p[1])
    if kind not in ('R', 'C'):
        for n in ns:
            set_of[n] = ns
    if kind == 'R':
        rating[ns[0]] = int(p[2])
        continue
    if kind == 'REP':
        for n in ns:
            rating[n] = 0
        continue
    if kind == 'C':
        fs, closed, _ = face_info(ns[0])
        s = score(ns[0])
        rating[ns[0]] = 2 if fs and not closed and s > 1.1 else 1 if s > 0.6 or not fs else 0
        continue
    if kind in ('S', 'S1', 'V'):
        (best,), _ = pick(ns, 1)
        top = 2 if kind != 'S1' or score(best) >= S1_PROMOTE else 1  # blinks handled below
        for n in ns:
            rating[n] = top if n == best else (1 if kind == 'V' else 0)
        continue
    n_frames = len(ns)
    both_orients = len({portrait(n) for n in ns}) == 2
    k = {'GRP': 1 + (n_frames >= 6),
         'BIG': 3 if n_frames >= 7 else 2,
         'SPK': 1 + (n_frames >= 5 or both_orients) + (n_frames >= 15),
         'KEY': 1 + (n_frames >= 6) + (n_frames >= 10),
         'PEAK': max(1, n_frames // 2)}[kind]
    chosen, runner = pick(ns, min(k, len(ns)), by_orientation=(kind == 'SPK' and k > 1))
    for n in ns:
        rating[n] = 2 if n in chosen else 1 if n in runner else 0

# hand promotions toward the select target: "P n n ..." singles at 1, "PS a-b" a set's best frame
if os.path.exists(J('promote.txt')):
    for line in open(J('promote.txt')):
        p = line.split()
        if not p or p[0].startswith('#'):
            continue
        targets = [max(parse_ns(p[1]), key=score)] if p[0] == 'PS' else [int(n) for n in p[1:]]
        for n in targets:
            if rating[n] == 1 or p[0] == 'PS':
                rating[n] = 2

# focus-check fixes (tools/focuscheck.py, 2026-12-14): the select's subject is soft and a
# frame beside it is sharp, so the two trade ratings
for x, y in swaps:
    rating[x], rating[y] = rating[y], rating[x]

# anything marked 2 with a blink drops to 1, but never leaves its set without a select:
# the best blink-free frame of the set takes its place, else the blinking frame stays
# (2026-11-14-15: #437-439 lost its only select this way)
for n, r in list(rating.items()):
    if r == 2 and face_info(n)[1]:
        rating[n] = 1
        ns = set_of.get(n)
        if ns and not any(rating[m] == 2 for m in ns):
            alt = [m for m in sorted(ns, key=score, reverse=True) if rating[m] < 2 and not face_info(m)[1]]
            rating[alt[0] if alt else n] = 2
rating.update(final)

print('v2 counts', sorted(Counter(rating.values()).items()))
out = 'resolved_v2.json' if dec == 'dec_v2.txt' else 'resolved_' + os.path.splitext(dec)[0] + '.json'
json.dump({str(n): r for n, r in rating.items()}, open(J(out), 'w'))

if len(args) > 1:
    user = {p['id']: (p.get('rating') or 0) for p in json.load(open(args[1]))['photos']}
    # club scale (1 = deliver): any star is a keep; select/maybe scale: 2 is a select
    snap = J('claude_ratings.json')
    club = os.path.exists(snap) and json.load(open(snap)).get('scale', '').startswith('1 = deliver')
    u2 = {n for n in byn if (user[byn[n]['id']] >= 1 if club else user[byn[n]['id']] == 2)}
    runs = []
    if os.path.exists(J('resolved.json')):
        runs.append(('v1', {int(n) for n, r in json.load(open(J('resolved.json')))['rating'].items() if r == 2}))
    runs.append(('v2', {n for n, r in rating.items() if r == 2}))
    for name, s in runs:
        hit = len(s & u2)
        print(f'{name}: {len(s)} selects, {hit} match yours ({hit / len(s):.0%} precision, '
              f'{hit / len(u2):.0%} of your {len(u2)} selects)')
