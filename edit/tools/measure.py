"""Measure tone and colour of JPEGs (originals and/or edits) at ~800 px.

usage: python3 -I measure.py <pairs.json> <out.json>
pairs.json: [{"key":..., "orig": path, "edit": path|null}, ...]
Per image: luma mean/p02/p05/p50/p95/p98, clip_lo (<4), clip_hi (>251),
sat (mean HSV S), Lab a/b means overall and in midtones, skin_L/skin_a/skin_b over skin-like pixels.
"""
import json, sys
import numpy as np
from PIL import Image, ImageOps


def lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def measure(path):
    im = Image.open(path)
    im.draft('RGB', (1000, 1000))
    im = ImageOps.exif_transpose(im).convert('RGB')
    im.thumbnail((800, 800))
    a = np.asarray(im, dtype=np.float32)
    y = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    L = lab(a)
    mid = (L[..., 0] > 25) & (L[..., 0] < 85)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    skin = (r > g) & (g > b) & (r - b > 15) & (L[..., 0] > 20) & (L[..., 0] < 85) & (L[..., 1] > 5) & (L[..., 2] > 5)
    q = np.percentile(y, [2, 5, 50, 95, 98])
    out = dict(w=im.size[0], h=im.size[1], mean=float(y.mean()), p02=q[0], p05=q[1], p50=q[2], p95=q[3], p98=q[4],
               clip_lo=float((y < 4).mean()), clip_hi=float((y > 251).mean()), sat=float(s.mean()),
               a=float(L[..., 1].mean()), b=float(L[..., 2].mean()),
               a_mid=float(L[..., 1][mid].mean()) if mid.any() else 0, b_mid=float(L[..., 2][mid].mean()) if mid.any() else 0,
               skin_frac=float(skin.mean()))
    if skin.sum() > 200:
        out.update(skin_L=float(L[..., 0][skin].mean()), skin_a=float(L[..., 1][skin].mean()), skin_b=float(L[..., 2][skin].mean()))
    return {k: (float(v) if not isinstance(v, int) else v) for k, v in out.items()}


pairs = json.load(open(sys.argv[1]))
res = []
for i, p in enumerate(pairs):
    row = {'key': p['key'], 'orig': measure(p['orig'])}
    if p.get('edit'):
        row['edit'] = measure(p['edit'])
    res.append(row)
    if i % 50 == 0:
        print(i, file=sys.stderr)
json.dump(res, open(sys.argv[2], 'w'), indent=0)
print(len(res), '->', sys.argv[2])
