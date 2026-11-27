import json, os
import numpy as np

S = os.path.dirname(os.path.abspath(__file__))
a = json.load(open(os.path.join(S, 'analysis.json')))
a.sort(key=lambda x: x['t'])

def ham(x, y):
    return bin(x ^ y).count('1')

# chain consecutive frames into sequences: close in time and similar in look
groups, cur = [], [a[0]]
for prev, x in zip(a, a[1:]):
    if x['t'] - prev['t'] <= 4 and ham(x['dh'], prev['dh']) <= 14:
        cur.append(x)
    else:
        groups.append(cur); cur = [x]
groups.append(cur)

for gi, g in enumerate(groups):
    for x in g:
        x['g'] = gi
for i, x in enumerate(a):
    x['n'] = i + 1

json.dump(a, open(os.path.join(S, 'analysis.json'), 'w'))
sizes = [len(g) for g in groups]
print('groups', len(groups), 'singletons', sizes.count(1), 'max', max(sizes))
print('size hist', {k: sizes.count(k) for k in sorted(set(sizes))})
for k in ('sharp', 'top4', 'lum', 'hi', 'shadow'):
    v = np.array([x[k] for x in a])
    print(k, np.percentile(v, [1, 5, 25, 50, 75, 95, 99]).round(3))
