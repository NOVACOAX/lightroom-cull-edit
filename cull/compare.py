"""Compare the photographer's edited ratings with the ratings Claude applied.

usage: python3 -I compare.py <job_dir> <lightroom_export.json>
The export comes from Lightroom's export_photo_metadata over the job's photo ids.
Writes <job_dir>/review.md and prints a summary.
"""
import json, os, sys
from collections import Counter

job, export = sys.argv[1], sys.argv[2]
snap = json.load(open(os.path.join(job, 'claude_ratings.json'))); mine = snap['photos']
# select level: 2 on the select/maybe scale, 1 when the job uses 1 = deliver, 0 = reject
SEL = 1 if snap.get('scale', '').startswith('1 = deliver') else 2
now = {p['id']: (p.get('rating') or 0) for p in json.load(open(export))['photos']}
fm = {int(k): v for k, v in json.load(open(os.path.join(job, 'facemetrics.json'))).items()}
an = {x['id']: x for x in json.load(open(os.path.join(job, 'analysis.json')))}


def faces(pid):
    fs = [f for f in fm.get(pid, []) if f['px'] >= 250]
    if not fs:
        return 'no faces'
    eyes = [max(f['le'], f['re']) for f in fs if 'le' in f and 're' in f]
    return (f"{len(fs)} faces, min eye {min(eyes):.2f}, " if eyes else f"{len(fs)} faces, ") + \
        f"min face sharp {min(f['fs'] for f in fs):.0f}, mean q {sum(f.get('q', 0) for f in fs) / len(fs):.2f}"


matrix = Counter((p['rating'], now.get(p['id'], p['rating'])) for p in mine)
changed = [p for p in mine if now.get(p['id'], p['rating']) != p['rating']]

# a swap = inside one burst set, the photographer moved the 2 from my winner to another frame
swaps = []
byset = {}
for p in mine:
    # older snapshots carry 'set'; newer ones only the dec label in 'why' (e.g. "GRP 64-70")
    key = tuple(p['set']['members']) if p.get('set') else \
        (p['why'] if p['why'].split()[0] not in ('single', 'R', 'C') else None)
    if key:
        byset.setdefault(key, []).append(p)
for members, ps in byset.items():
    lost = [p for p in ps if p['rating'] == SEL and now.get(p['id']) < SEL]
    won = [p for p in ps if p['rating'] < SEL and now.get(p['id']) >= SEL]
    if lost and won:
        swaps.append((lost, won))

L = ['# Cull review', '', f'Changed {len(changed)} of {len(mine)} ratings.', '',
     '| mine \\ yours | 0 | 1 | 2 |', '|---|---|---|---|']
for r in (0, 1, 2):
    L.append(f'| {r} | ' + ' | '.join(str(matrix[(r, c)]) for c in (0, 1, 2)) + ' |')
L += ['', f'## Winner swaps inside a burst ({len(swaps)})', '']
for lost, won in swaps:
    for p in lost:
        L.append(f"- mine #{p['n']} {p['file']} ({faces(p['id'])})")
    for p in won:
        L.append(f"  - yours #{p['n']} {p['file']} ({faces(p['id'])})")
for title, cond in [('Promoted by you', lambda a, b: b > a), ('Demoted by you', lambda a, b: b < a)]:
    rows = [p for p in changed if cond(p['rating'], now[p['id']])]
    L += ['', f'## {title} ({len(rows)})', '']
    for p in rows:
        x = an[p['id']]
        L.append(f"- #{p['n']} {p['file']}: {p['rating']}→{now[p['id']]} | {p['why']} | "
                 f"frame sharp {x['top4']:.0f}, lum {x['lum']:.0f} | {faces(p['id'])}")
open(os.path.join(job, 'review.md'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L[:8]))
print('swaps', len(swaps), '-> review.md')
