"""White balance plan for a Club job (style.json -> rules_club.wb).
usage (from edit/): python3 -I tools/wb_plan.py jobs/<job>        reads <job>/wb_before.json (tools/neutral.py on
small renders of every kept frame), measure.json, photos.json, backdrop.txt; writes <job>/wb_plan.json.

- party (not in backdrop.txt): warm the measured neutrals toward target_b (wb.party), from min_apply up to max
- backdrop: cool from the whole-frame mid-tone b_mid (wb.backdrop), because the photographer judges the frame's warmth
- tint: on purple-lit party frames (mid-grey a* >= if_mid_a_at_least)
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
plan = {}
for p in photos:
    k = p['key'][4:8]; v = neutral[k]
    # neutral estimate: mean of whites and mid greys, or the greys alone when a light source skews the whites
    e = v['mid_b'] if abs(v['hi_b'] - v['mid_b']) > 8 else (v['hi_b'] + v['mid_b']) / 2
    t = tint = 0
    if p['n'] in backdrop:
        b = orig[p['key']]['b_mid']
        if b > B['apply_if_b_mid_above']:
            t = max(B['min'], round(-(b - B['target_b_mid'])))
    else:
        t = min(P['max'], max(0, round((P['target_b'] - e) / 0.5)))
        if t < P['min_apply']:
            t = 0
        if v['mid_a'] >= T['if_mid_a_at_least']:
            tint = T['tint']
    if t or tint:
        plan[k] = dict(id=p['id'], n=p['n'], IncrementalTemperature=t, IncrementalTint=tint, neutral_b=round(e, 1),
                       mid_a=v['mid_a'], b_mid=round(orig[p['key']]['b_mid'], 1))
json.dump(plan, open(os.path.join(J, 'wb_plan.json'), 'w'), indent=1)
print(len(plan), 'frames with WB of', len(photos))
