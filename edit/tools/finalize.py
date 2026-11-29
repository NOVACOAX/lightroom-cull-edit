"""Merge proposals with Claude's by-eye overrides into the snapshot that gets applied.

usage: python3 -I finalize.py <job_dir>
reads  <job_dir>/proposals.json and <job_dir>/overrides.txt
writes <job_dir>/claude_settings.json  (apply this, and keep it: review.py diffs against it)

overrides.txt, one per line ('#' comments):
  scene 12: Highlights2012=-30 Whites2012=-40      # every frame in scene 12
  _DSC6001.JPG: BW Exposure2012=0.6 CropLeft=0.08 CropRight=0.95 CropTop=0.05 CropBottom=0.95
  _DSC5779.JPG: PerspectiveUpright=1
  _DSC5800.JPG: why=window light blown, gradient mask on ceiling needed
'BW' applies the learned B&W recipe from ../style.json (bw block). Values are numbers unless they fail to parse.
"""
import json, os, re, sys

job = sys.argv[1]
style = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'style.json')))
P = json.load(open(os.path.join(job, 'proposals.json')))
ov = os.path.join(job, 'overrides.txt')
lines = open(ov).read().splitlines() if os.path.exists(ov) else []


def apply(k, toks):
    p = P[k]
    for t in toks:
        if t == 'BW':
            p['settings'].update({k2: v for k2, v in style['bw'].items() if not k2.startswith('_')}); p.setdefault('why', []).append('B&W')
        elif t.startswith('why='):
            p.setdefault('why', []).append(t[4:])
        elif '=' in t:
            a, v = t.split('=', 1)
            try:
                v = float(v)
            except ValueError:
                v = {'true': True, 'false': False}.get(v.lower(), v)
            p['settings'][a] = v


for ln in lines:
    ln = ln.split('#', 1)[0].strip()
    if not ln:
        continue
    head, _, rest = ln.partition(':')
    toks = re.findall(r'why=.*$|\S+', rest.strip())
    m = re.fullmatch(r'scene\s+(\d+)', head.strip())
    targets = [k for k in P if P[k]['scene'] == int(m.group(1))] if m else [head.strip()]
    for k in targets:
        if k not in P:
            sys.exit(f'unknown photo {k}')
        apply(k, toks)
json.dump(P, open(os.path.join(job, 'claude_settings.json'), 'w'), indent=1)
print(len(P), 'photos,', len(lines), 'override lines -> claude_settings.json')
