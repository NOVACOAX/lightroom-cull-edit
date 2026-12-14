"""Measure how blurred each detected face is, at full resolution (added 2026-12-14).

usage: python3 -I subjectblur.py <job_dir>
Reads photos.json and faces.jsonl, writes subjectblur.json: {photo id: [{"i": face index, "px": face
height in pixels, "blur": 0..1}]}.

The blur value is the no-reference blur metric of Crete-Roffet et al. (2007): compare the image's
own pixel-to-pixel variation with that of a copy smeared by a 9-pixel box filter. A sharp face
loses most of its variation when smeared (blur near 0.2); a face that is already soft from motion
or missed focus barely changes (0.5 and up). Unlike the Laplacian variance in facesharp.py it
does not depend on skin contrast, so it can be compared across faces and frames.
Each face is resized to 200 px tall first, so the value reads like a face seen at screen size.

Result on 2026-12-13: it did not separate the selects the photographer demoted for blur from the
ones they kept (quartiles 0.33/0.37/0.42 against 0.31/0.34/0.38), so the resolver does not use it.
Kept for the next attempt; use tools/focuscheck.py to catch focus misses by eye.
"""
import json, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageOps

job = sys.argv[1]
J = lambda f: os.path.join(job, f)
paths = {x['id']: x['path'] for x in json.load(open(J('photos.json')))}
faces = {}
for line in open(J('faces.jsonl')):
    o = json.loads(line); faces[o['id']] = o['faces']
MIN_PX = 80  # faces shorter than this (full-resolution pixels) are too small to judge


def crete(g):
    def axis(a, ax):
        k = np.ones(9) / 9
        b = np.apply_along_axis(lambda v: np.convolve(v, k, mode='same'), ax, a)
        df = np.abs(np.diff(a, axis=ax)); db = np.abs(np.diff(b, axis=ax))
        sl = (slice(4, -4), slice(4, -4))
        df, db = df[sl], db[sl]
        sf = df.sum()
        return 1.0 if sf == 0 else float((sf - np.maximum(0, df - db).sum()) / sf)
    return max(axis(g, 0), axis(g, 1))


def work(pid):
    fs = faces.get(pid) or []
    if not fs:
        return pid, []
    im = Image.open(paths[pid]); im = ImageOps.exif_transpose(im).convert('L')
    W, H = im.size
    out = []
    for i, f in enumerate(fs):
        x0, y0 = int(f['x'] * W), int(f['y'] * H)
        x1, y1 = int((f['x'] + f['w']) * W), int((f['y'] + f['h']) * H)
        if y1 - y0 < MIN_PX:
            continue
        c = im.crop((max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)))
        sc = 200 / c.height
        c = c.resize((max(int(c.width * sc), 24), 200), Image.LANCZOS)
        out.append(dict(i=i, px=y1 - y0, blur=round(crete(np.asarray(c, dtype=np.float32)), 4)))
    return pid, out


if __name__ == '__main__':
    with Pool(8) as p:
        res = dict(p.map(work, list(paths), chunksize=4))
    json.dump(res, open(J('subjectblur.json'), 'w'))
    print(len(res), sum(len(v) for v in res.values()), 'faces')
