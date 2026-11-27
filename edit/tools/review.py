"""Compare what Claude applied with the photographer's final edits, to learn from the changes.

usage: python3 -I review.py <job_dir> <their_edits.json>
<job_dir>/claude_settings.json: {key: {"settings": {...}, "flags": [...]}} - snapshot saved when Claude applied edits
                                (key = original filename, or export name for a back-test)
<their_edits.json>: extract_xmp.py output over their exported folder (matched on 'original' filename)
Writes <job_dir>/review.md: per-slider bias (their value - mine), the biggest misses,
B&W / crop / Upright agreement. Fold the lessons into ../style.json and the README Learnings.
"""
import json, os, sys, statistics as st

job, theirs = sys.argv[1], sys.argv[2]
mine = json.load(open(os.path.join(job, 'claude_settings.json')))
T = {}
for x in json.load(open(theirs)):
    T[x['original']] = x; T[x['export']] = x
keys = [k for k in mine if k in T]
S = ['Exposure2012', 'Contrast2012', 'Highlights2012', 'Shadows2012', 'Whites2012', 'Blacks2012',
     'Texture', 'Clarity2012', 'Vibrance', 'Saturation', 'IncrementalTemperature', 'IncrementalTint']
L = ['# Edit review', '', f'{len(keys)} photos matched of {len(mine)} I edited.', '',
     '| slider | mean (theirs − mine) | median | MAE | changed |', '|---|---|---|---|---|']
for s in S:
    d = [T[k]['attrs'].get(s, 0) - mine[k]['settings'].get(s, 0) for k in keys
         if T[k]['attrs'].get('ConvertToGrayscale') != 'True']
    if d:
        L.append(f'| {s} | {st.mean(d):+.2f} | {st.median(d):+.2f} | {st.mean(abs(x) for x in d):.2f} | {sum(1 for x in d if abs(x) > 1e-6)} |')
bw_t = {k for k in keys if T[k]['attrs'].get('ConvertToGrayscale') == 'True'}
bw_m = {k for k in keys if mine[k]['settings'].get('ConvertToGrayscale')}
L += ['', f'B&W: theirs {sorted(bw_t)}; mine {sorted(bw_m)}']
crop_t = {k for k in keys if T[k]['attrs'].get('HasCrop') == 'True'}
crop_m = {k for k in keys if 'CropLeft' in mine[k]['settings']}
L += [f'Crop: both {len(crop_t & crop_m)}, only theirs {sorted(crop_t - crop_m)}, only mine {sorted(crop_m - crop_t)}']
L += ['', '## Biggest exposure misses', '']
ex = sorted(keys, key=lambda k: -abs(T[k]['attrs'].get('Exposure2012', 0) - mine[k]['settings'].get('Exposure2012', 0)))
for k in ex[:15]:
    L.append(f"- {k}: mine {mine[k]['settings'].get('Exposure2012', 0):+.2f}, theirs {T[k]['attrs'].get('Exposure2012', 0):+.2f} | {'; '.join(mine[k].get('why', []))}")
dropped = [k for k in mine if k not in T]
L += ['', f'## Edited by me but not in their export ({len(dropped)})', ''] + [f'- {k}' for k in dropped]
open(os.path.join(job, 'review.md'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L[:20]))
