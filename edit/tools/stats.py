"""Summarise a job's develop settings: per-slider distribution, how often each is touched.

usage: python3 -I stats.py <edits.json> [--bw]
"""
import json, sys, statistics as st

r = json.load(open(sys.argv[1]))
if '--bw' in sys.argv:
    r = [x for x in r if x['attrs'].get('ConvertToGrayscale') == 'True']
SKIP = ('Upright', 'Split', 'Hue', 'Version', 'Digest', 'xmp', 'Defringe', 'Crop', 'Perspective')
keys = sorted({k for x in r for k, v in x['attrs'].items() if isinstance(v, float)})
print(f'n={len(r)}')
print(f"{'key':34} {'touched':>7} {'med':>7} {'p10':>7} {'p90':>7} {'min':>7} {'max':>7}")
for k in keys:
    if any(s in k for s in SKIP) and k not in ('ParametricShadowSplit',) and not k.startswith('HueAdjust'):
        continue
    vals = [x['attrs'][k] for x in r if isinstance(x['attrs'].get(k), float)]
    nz = [v for v in vals if v != 0]
    if not nz:
        continue
    q = st.quantiles(vals, n=10) if len(vals) > 2 else [vals[0]] * 9
    print(f'{k:34} {len(nz):7} {st.median(vals):7.2f} {q[0]:7.2f} {q[-1]:7.2f} {min(vals):7.2f} {max(vals):7.2f}')
for k in ('WhiteBalance', 'ConvertToGrayscale', 'ToneCurveName2012', 'CameraProfile', 'HasCrop', 'PerspectiveUpright', 'LensProfileEnable'):
    from collections import Counter
    print(k, dict(Counter(str(x['attrs'].get(k)) for x in r)))
