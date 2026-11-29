"""Propose crops and flag Upright candidates (Club style: crops keep the original ratio, never rotate).

usage: python3 -I geometry.py <job_dir> [last backdrop frame n | backdrop ranges like 2-21,47-124]
Side kept per crop comes from style.json rules_club.geometry (backdrop 0.96, party 0.93 after the 2026-11-16 review).
reads  <job_dir>/photos.json, people.jsonl (tools/humans.swift)
writes <job_dir>/geometry.json: {key: {crop: [l, t, r, b] display-normalized or None, tilt, keystone, why}}
and contact sheets <job_dir>/geom_sheets/*.jpg with the proposed crop drawn on each frame.

Learned from 2026-11-08-09: 46% cropped, median keep 86% of the area (about 0.93 of each side, same
fraction on both axes so the ratio holds), trims of a few percent to remove dead backdrop/floor and
people cut at the frame edge. Upright Auto on 13%, where verticals visibly lean.
"""
import json, math, os, sys
import numpy as np
GEO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'style.json')))['rules_club']['geometry']
BACKDROP_LAST_N = None  # frames <= this n are the backdrop phase
BACKDROP_NS = None  # or an explicit set, when backdrop sittings recur through the night
if len(sys.argv) > 2:
    if sys.argv[2].isdigit():
        BACKDROP_LAST_N = int(sys.argv[2])
    else:
        BACKDROP_NS = {n for part in sys.argv[2].split(',') for lo, _, hi in [part.partition('-')]
                       for n in range(int(lo), int(hi or lo) + 1)}


def is_backdrop(n):
    if BACKDROP_NS is not None:
        return n in BACKDROP_NS
    return bool(BACKDROP_LAST_N) and n <= BACKDROP_LAST_N

from PIL import Image, ImageOps, ImageDraw, ImageFont

job = sys.argv[1]
photos = json.load(open(os.path.join(job, 'photos.json')))
people = {}
for line in open(os.path.join(job, 'people.jsonl')):
    o = json.loads(line); people[o['key']] = o


def tilt_of(im):
    g = np.asarray(im.convert('L').resize((600, round(600 * im.height / im.width))), dtype=np.float32)
    gx = (g[1:-1, 2:] - g[1:-1, :-2]); gy = (g[2:, 1:-1] - g[:-2, 1:-1])
    mag = np.hypot(gx, gy)
    near_vert = np.abs(gx) > 3 * np.abs(gy)          # edge line within ~18 deg of vertical
    strong = mag > np.percentile(mag, 96)
    m = near_vert & strong
    ang = np.degrees(np.arctan2(gy, gx))
    ang = np.where(ang > 90, ang - 180, np.where(ang < -90, ang + 180, ang))  # deviation from vertical line
    H, W = g.shape[0] - 2, g.shape[1] - 2
    xs = np.arange(W)[None, :].repeat(H, 0)
    res = []
    for lo, hi in ((0, W / 3), (W / 3, 2 * W / 3), (2 * W / 3, W)):
        sel = m & (xs >= lo) & (xs < hi)
        res.append(float(np.median(ang[sel])) if sel.sum() > 50 else 0.0)
    return round(float(np.mean(res)), 2), round(res[2] - res[0], 2)


def union(bs):
    x0 = min(b['x'] for b in bs); y0 = min(b['y'] for b in bs)
    x1 = max(b['x'] + b['w'] for b in bs); y1 = max(b['y'] + b['h'] for b in bs)
    return [x0, y0, x1, y1]


a_n = {x['fn']: x['n'] for x in json.load(open(os.path.join(job, '../../../cull/jobs', os.path.basename(job.rstrip('/')), 'analysis.json')))}
out = {}
for p in photos:
    k = p['key']
    im = ImageOps.exif_transpose(Image.open(p['orig'])); im.draft('RGB', (1200, 1200)); im = im.convert('RGB')
    im.thumbnail((900, 900))
    tilt, key = tilt_of(im)
    ppl = people.get(k, {})
    hs = [h for h in ppl.get('humans', []) if h.get('c', 1) > 0.3]
    fs = ppl.get('faces', [])
    why = []
    crop = None
    if hs:
        big = max(h['h'] for h in hs)
        subj = [h for h in hs if h['h'] >= 0.5 * big]
        others = [h for h in hs if h not in subj]
        U = union(subj)
        need = U[2] - U[0] + 0.04
        side = GEO['backdrop_side'] if is_backdrop(a_n.get(k, 10**9)) else GEO['party_side']
        edge_cut = [h for h in hs if (h['x'] < 0.01 or h['x'] + h['w'] > 0.99) and h not in subj]
        if edge_cut:
            why.append(f'{len(edge_cut)} person(s) cut at edge')
        if need <= 0.95:
            s = max(side, need)
            cx = (U[0] + U[2]) / 2
            l = min(max(cx - s / 2, 0), 1 - s)
            # vertical: keep heads with headroom, then feet if they fit
            top = min(max(U[1] - 0.05, 0), 1 - s)
            if U[3] + 0.01 > top + s:      # feet would be cut: shift down as far as headroom allows
                top = min(max(U[3] + 0.01 - s, 0), max(U[1] - 0.02, 0), 1 - s)
            crop = [round(l, 4), round(top, 4), round(l + s, 4), round(top + s, 4)]
            why.append(f'subjects span {U[2] - U[0]:.2f} wide')
    out[k] = {'id': p['id'], 'crop': crop, 'tilt': tilt, 'keystone': key, 'why': why,
              'n_people': len(hs), 'w': im.width, 'h': im.height}
json.dump(out, open(os.path.join(job, 'geometry.json'), 'w'), indent=0)

# sheets
a = {x['fn']: x['n'] for x in json.load(open(os.path.join(job, '../../../cull/jobs', os.path.basename(job.rstrip('/')), 'analysis.json')))}
font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 15)
os.makedirs(os.path.join(job, 'geom_sheets'), exist_ok=True)
keys = sorted(out, key=lambda k: a[k])
C, R, TW, TH, L = 6, 4, 300, 300, 20
for si in range(0, len(keys), C * R):
    sh = Image.new('RGB', (C * TW, R * (TH + L)), (25, 25, 25)); d = ImageDraw.Draw(sh)
    for j, k in enumerate(keys[si:si + C * R]):
        r, c = divmod(j, C); ox, oy = c * TW, r * (TH + L)
        p = next(x for x in photos if x['key'] == k)
        im = ImageOps.exif_transpose(Image.open(p['orig'])); im.draft('RGB', (600, 600)); im = im.convert('RGB')
        im.thumbnail((TW - 8, TH - 8)); px, py = ox + (TW - im.width) // 2, oy + (TH - im.height) // 2
        sh.paste(im, (px, py))
        g = out[k]
        if g['crop']:
            l, t, rr, b = g['crop']
            d.rectangle([px + l * im.width, py + t * im.height, px + rr * im.width, py + b * im.height], outline=(60, 255, 60), width=3)
        # draw the image's own vertical as reference
        d.text((ox + 4, oy + TH + 1), f"#{a[k]} tilt {g['tilt']:+.1f} ks {g['keystone']:+.1f}", fill=(255, 255, 255), font=font)
    sh.save(os.path.join(job, 'geom_sheets', f'g{si // (C * R) + 1:02d}.jpg'), quality=80)
print(len(out), 'frames;', sum(1 for g in out.values() if g['crop']), 'crop proposals')
