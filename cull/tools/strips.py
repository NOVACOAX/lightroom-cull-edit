import json, os, sys
from PIL import Image, ImageOps, ImageDraw, ImageFont

S = os.path.dirname(os.path.abspath(__file__)); os.chdir(S)
a = json.load(open('analysis.json')); byn = {x['n']: x for x in a}
paths = {x['id']: x['path'] for x in json.load(open('photos.json'))}
fm = {int(k): v for k, v in json.load(open('facemetrics.json')).items()}
res = json.load(open('resolved.json'))
font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 15)
H, MAXW, SHEETW = 170, 1800, 1800
OUT = os.path.join(S, 'strips'); os.makedirs(OUT, exist_ok=True)

# which sets to show: argv "2" = only sets whose winner got 2
only = sys.argv[1] if len(sys.argv) > 1 else 'all'


def crop_for(n):
    x = byn[n]
    im = Image.open(paths[x['id']]); im.draft('RGB', (im.width // 2, im.height // 2))
    im = ImageOps.exif_transpose(im).convert('RGB'); W, Hh = im.size
    fs = [f for f in fm.get(x['id'], []) if f['px'] >= 250]
    if fs:
        x0 = min(f['x'] for f in fs); y0 = min(f['y'] for f in fs)
        x1 = max(f['x'] + f['w'] for f in fs); y1 = max(f['y'] + f['h'] for f in fs)
        pw, ph = (x1 - x0) * 0.15 + 0.01, (y1 - y0) * 0.4 + 0.01
        box = (max(x0 - pw, 0) * W, max(y0 - ph, 0) * Hh, min(x1 + pw, 1) * W, min(y1 + ph, 1) * Hh)
        im = im.crop(tuple(map(int, box)))
    sc = H / im.height
    return im.resize((max(int(im.width * sc), 60), H))


rows = []
for kind, ns, best, scores in res['sets']:
    if only == '2' and res['rating'][str(best)] != 2:
        continue
    tiles = []
    for n in ns:
        t = crop_for(n)
        if t.width > 600:
            t = t.resize((600, int(H * 600 / t.width)))
        canvas = Image.new('RGB', (t.width, H + 20), (30, 30, 30))
        canvas.paste(t, (0, 0)); d = ImageDraw.Draw(canvas)
        col = (80, 220, 80) if n == best else (230, 230, 230)
        d.text((3, H + 2), f'#{n} {scores[str(n)] if str(n) in scores else scores[n]}', fill=col, font=font)
        if n == best:
            d.rectangle([0, 0, t.width - 1, H + 19], outline=(80, 220, 80), width=4)
        tiles.append(canvas)
    w = sum(t.width + 6 for t in tiles)
    row = Image.new('RGB', (min(w, SHEETW), H + 20), (15, 15, 15)); ox = 0
    for t in tiles:
        if ox + t.width > SHEETW:
            break
        row.paste(t, (ox, 0)); ox += t.width + 6
    rows.append(row)

per = 7
for i in range(0, len(rows), per):
    rs = rows[i:i + per]
    sh = Image.new('RGB', (SHEETW, sum(r.height + 8 for r in rs)), (0, 0, 0)); oy = 0
    for r in rs:
        sh.paste(r, (0, oy)); oy += r.height + 8
    sh.save(os.path.join(OUT, f'strip_{i // per + 1:02d}.jpg'), quality=80)
print(len(rows), 'rows ->', (len(rows) + per - 1) // per, 'sheets')
