"""White balance plan for a Club job (style.json -> rules_club.wb).
usage (from edit/): python3 -I tools/wb_plan.py jobs/<job>        reads <job>/wb_before.json (tools/neutral.py on
small renders of every kept frame), measure.json, photos.json, backdrop.txt; writes <job>/wb_plan.json.

- party (not in backdrop.txt): warm cool neutrals toward target_b (wb.party), from min_apply up to max; cool warm
  neutrals (above cool_if_above) toward cool_target_b, at most cool_max, and at most close_cool_max when a person fills
  >= close_area of the frame (people.jsonl); only frames with mid-grey a* >= cool_needs_mid_a (amber-only light stays)
- backdrop: cool from the whole-frame mid-tone b_mid (wb.backdrop), because the photographer judges the frame's warmth
- tint: on purple-lit party frames (mid-grey a* >= if_mid_a_at_least), unless more than skip_if_share of the party
  frames meet it (the whole venue is pink/purple: the cue no longer picks frames)
- tint, both ways, on any frame (tint.green / tint.magenta, 2026-12-19-20 review): neutral a* = mean of whites and mid
  greys (only with >= min_hi_n bright neutral pixels). Yellow-green (both <= if_a_at_most, mid b* above needs_mid_b_above)
  -> +per_a per a*, up to max; strong magenta (a* >= if_a_at_least) -> -per_a per a* above from_a, down to min.
  The stronger of this and the purple tint wins.
- it also lists frames to look at, without changing them (2026-12-26-27 review): blue backdrop sittings
  (b_mid < backdrop.check_warm_below) and strongly warmed party frames (>= party.check_amber_from: amber lamps in the
  frame turn orange). Then give each scene one white balance by eye before applying.
Apply each frame with {"WhiteBalance": "Custom", "IncrementalTemperature": t, "IncrementalTint": n} in ONE call:
without WhiteBalance Custom the write reports success but often does not stick."""
import json, os, sys

J = sys.argv[1]
E = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
W = json.load(open(os.path.join(E, 'style.json')))['rules_club']['wb']
neutral = json.load(open(os.path.join(J, 'wb_before.json')))
M = json.load(open(os.path.join(J, 'measure.json')))
orig = {m['key']: m['orig'] for m in (M.values() if isinstance(M, dict) else M)}
photos = json.load(open(os.path.join(J, 'photos.json')))
backdrop = set()
for part in open(os.path.join(J, 'backdrop.txt')).read().strip().split(','):
    lo, _, hi = part.partition('-'); backdrop |= set(range(int(lo), int(hi or lo) + 1))

P, B, T = W['party'], W['backdrop'], W['tint']
people = {}
if os.path.exists(os.path.join(J, 'people.jsonl')):
    for line in open(os.path.join(J, 'people.jsonl')):
        x = json.loads(line); people[x['key']] = max([h['w'] * h['h'] for h in x.get('humans', [])] + [0])
party = [p for p in photos if p['n'] not in backdrop]
tint_share = sum(neutral[p['key'][4:8]]['mid_a'] >= T['if_mid_a_at_least'] for p in party) / max(1, len(party))
use_tint = tint_share <= T.get('skip_if_share', 1)
plan = {}


def two_way_tint(v, tint):
    """Green casts get magenta, strong magenta casts get pulled; the purple-light tint above stays when stronger."""
    G, Mg = T.get('green'), T.get('magenta')
    if not G or v.get('hi_a') is None or v.get('hi_n', 0) < G['min_hi_n']:
        return tint
    a = (v['mid_a'] + v['hi_a']) / 2
    if v['mid_a'] <= G['if_a_at_most'] and v['hi_a'] <= G['if_a_at_most'] and v['mid_b'] > G['needs_mid_b_above']:
        return min(G['max'], round(-G['per_a'] * a))
    if Mg and a >= Mg['if_a_at_least']:
        return min(tint, max(Mg['min'], round(-Mg['per_a'] * (a - Mg['from_a']))))
    return tint


for p in photos:
    k = p['key'][4:8]; v = neutral[k]
    # neutral estimate: mean of whites and mid greys, or the greys alone when a light source skews the whites
    # (no bright neutrals at all, e.g. a warm late backdrop: the greys alone)
    e = v['mid_b'] if v['hi_b'] is None or abs(v['hi_b'] - v['mid_b']) > 8 else (v['hi_b'] + v['mid_b']) / 2
    t = tint = 0
    if p['n'] in backdrop:
        b = orig[p['key']]['b_mid']
        if b > B['apply_if_b_mid_above']:
            t = max(B['min'], round(-(b - B['target_b_mid'])))
    else:
        t = min(P['max'], max(0, round((P['target_b'] - e) / 0.5)))
        if t < P['min_apply']:
            t = 0
        if 'cool_if_above' in P and e > P['cool_if_above'] and v['mid_a'] >= P.get('cool_needs_mid_a', -99):
            cap = P['close_cool_max'] if people.get(p['key'], 0) >= P['close_area'] else P['cool_max']
            t = max(cap, -round((e - P['cool_target_b']) / 0.5))
        if use_tint and v['mid_a'] >= T['if_mid_a_at_least']:
            tint = T['tint']
    tint = two_way_tint(v, tint)
    if t or tint:
        plan[k] = dict(id=p['id'], n=p['n'], IncrementalTemperature=t, IncrementalTint=tint, neutral_b=round(e, 1),
                       mid_a=v['mid_a'], b_mid=round(orig[p['key']]['b_mid'], 1))
json.dump(plan, open(os.path.join(J, 'wb_plan.json'), 'w'), indent=1)
print(len(plan), 'frames with WB of', len(photos), '' if use_tint else
      f'(purple tint skipped: {tint_share:.0%} of party frames read purple; green/magenta tint still planned)')
cool = [p['key'][4:8] for p in photos if p['n'] in backdrop and orig[p['key']]['b_mid'] < B.get('check_warm_below', -999)]
warm = [k for k, v in plan.items() if v['n'] not in backdrop and v['IncrementalTemperature'] >= P.get('check_amber_from', 999)]
if cool:
    print(f"look: {len(cool)} blue backdrop frames, about +{B['check_warm_temp']} if skin and banner read blue:", *cool)
if warm:
    print(f'look: {len(warm)} party frames warmed a lot, about +2 instead if amber lamps are in the frame:', *warm)
