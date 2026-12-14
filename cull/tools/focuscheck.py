"""Focus check: render each select's subject large, next to the other frames of its set (2026-12-14).

usage: python3 -I focuscheck.py <job_dir> [resolved_v2.json]
Writes focus/focus_NN.jpg in the job folder. One row per labelled set that got a select: every
frame of the set (up to 7), cropped to the main subject and shown ~320 px tall, the select
framed in green, the runner-up in yellow. Singles that got a select are shown in rows of 7.

Why: on 2026-12-13 (f/2.8 all day) the photographer demoted 59 selects, and most of the early
candids were focus misses: the main subject soft, a person behind them sharp. Those misses are
invisible on the 180 px contact sheets but obvious at this size. No sharpness number separated
them (face Laplacian, full-resolution Laplacian, contrast-normalised and Crete blur all scored
AUC 0.4-0.6), so the check is by eye. Fix a soft select with "SW a b" in dec_v2.txt (swap the
ratings of frames a and b) or "R n 1" when the whole set is soft.
"""
import json, os, sys
from multiprocessing import Pool
from PIL import Image, ImageOps, ImageDraw, ImageFont

job = sys.argv[1]
J = lambda f: os.path.join(job, f)
res = sys.argv[2] if len(sys.argv) > 2 else 'resolved_v2.json'
a = {x['n']: x for x in json.load(open(J('analysis.json')))}
paths = {x['id']: x['path'] for x in json.load(open(J('photos.json')))}
fm = {int(k): v for k, v in json.load(open(J('facemetrics.json'))).items()}
rating = {int(k): v for k, v in json.load(open(J(res))).items()}
snap = J('claude_ratings.json')
TOP = 1 if os.path.exists(snap) and json.load(open(snap)).get('scale', '').startswith('1 = deliver') else 2
H, MAXW, PER_ROW, ROWS = 320, 300, 7, 6


def parse_ns(spec):
    out = []
    for part in spec.split(','):
        lo, _, hi = part.partition('-')
        out += range(int(lo), int(hi or lo) + 1)
    return out


def crop(n):
    """The main subject: the box round the larger faces, widened 1.8x; the centre when no face."""
    im = Image.open(paths[a[n]['id']]); im.draft('RGB', (im.width // 2, im.height // 2))
    im = ImageOps.exif_transpose(im).convert('RGB'); W, Hh = im.size
    fs = fm.get(a[n]['id'], [])
    if fs:
        big = max(f['h'] for f in fs)
        fs = [f for f in fs if f['h'] >= 0.6 * big]
        x0 = min(f['x'] for f in fs) * W; x1 = max(f['x'] + f['w'] for f in fs) * W
        y0 = min(f['y'] for f in fs) * Hh; y1 = max(f['y'] + f['h'] for f in fs) * Hh
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 0.3 * (y1 - y0)
        s = max(x1 - x0, (y1 - y0) * 2.2) * 1.8
    else:
        cx, cy, s = W / 2, Hh / 2, min(W, Hh) * 0.55
    s = min(s, min(W, Hh))
    box = (int(max(0, cx - s / 2)), int(max(0, cy - s / 2)), int(min(W, cx + s / 2)), int(min(Hh, cy + s / 2)))
    c = im.crop(box); c.thumbnail((MAXW, H))
    return n, c



def main():
    rows = []
    seen = set()
    for line in open(J('dec_v2.txt')):
        p = line.split()
        if not p or p[0].startswith('#') or p[0] in ('R', 'C', 'SW', 'REP'):
            continue
        ns = parse_ns(p[1])
        if any(rating.get(n, 0) >= TOP for n in ns) and len(ns) > 1:
            rows.append((f"{p[0]} {p[1][:18]}", ns[:PER_ROW] if len(ns) <= PER_ROW else
                         sorted(sorted(ns, key=lambda n: -rating.get(n, 0))[:PER_ROW])))
            seen.update(ns)
    singles = [n for n in sorted(a) if rating.get(n, 0) >= TOP and n not in seen]
    for i in range(0, len(singles), PER_ROW):
        rows.append(('singles', singles[i:i + PER_ROW]))

    need = sorted({n for _, ns in rows for n in ns})
    with Pool(8) as pool:
        crops = dict(pool.map(crop, need, chunksize=4))
    try:
        font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 18)
    except OSError:
        font = ImageFont.load_default()
    os.makedirs(J('focus'), exist_ok=True)
    RW, RH = PER_ROW * (MAXW + 10) + 10, H + 34
    for si in range(0, len(rows), ROWS):
        sheet = Image.new('RGB', (RW, ROWS * RH), (18, 18, 18)); d = ImageDraw.Draw(sheet)
        for r, (label, ns) in enumerate(rows[si:si + ROWS]):
            y = r * RH
            for k, n in enumerate(ns):
                x = 10 + k * (MAXW + 10); c = crops[n]
                sheet.paste(c, (x, y + 4))
                col = (40, 200, 70) if rating.get(n, 0) >= TOP else (230, 200, 40) if rating.get(n, 0) == 1 and TOP == 2 else None
                if col:
                    d.rectangle([x - 3, y + 1, x + c.width + 2, y + c.height + 6], outline=col, width=4)
                d.text((x, y + H + 8), f"#{n} {a[n]['fn'][4:8]}", fill='white', font=font)
            d.text((RW - 260, y + H + 8), label, fill=(160, 160, 160), font=font)
        sheet.save(J(f'focus/focus_{si // ROWS + 1:02d}.jpg'), quality=82)
    print(len(rows), 'rows,', (len(rows) + ROWS - 1) // ROWS, 'sheets')


if __name__ == '__main__':
    main()
