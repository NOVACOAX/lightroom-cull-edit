"""Before/after and gallery contact sheets for eyeballing a job.

usage:
  python3 -I sheets.py pairs <pairs.json> <out_dir> [keys...]   # orig | edit side by side, 6 pairs per sheet
  python3 -I sheets.py gallery <pairs.json> <out_dir> orig|edit # all frames, 48 per sheet
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageOps

mode, pairs, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
os.makedirs(out, exist_ok=True)


def thumb(p, w):
    im = Image.open(p); im.draft('RGB', (w * 2, w * 2)); im = ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((w, w)); return im


def label(d, xy, t):
    d.rectangle([xy[0], xy[1], xy[0] + 8 * len(t) + 6, xy[1] + 16], fill=(0, 0, 0)); d.text((xy[0] + 3, xy[1] + 2), t, fill=(255, 255, 0))


if mode == 'pairs':
    sel = sys.argv[4:]
    ps = [p for p in pairs if not sel or p['key'] in sel]
    W = 560
    for s in range(0, len(ps), 6):
        sheet = Image.new('RGB', (W * 4 + 30, (W * 2 // 3 + 50) * 3), (40, 40, 40)); d = ImageDraw.Draw(sheet)
        for i, p in enumerate(ps[s:s + 6]):
            x0, y0 = (i % 2) * (W * 2 + 30), (i // 2) * (W * 2 // 3 + 50)
            for j, path in enumerate((p['orig'], p['edit'])):
                im = thumb(path, W); sheet.paste(im, (x0 + j * W, y0 + 20))
            label(d, (x0, y0), f"{p['key']}  {os.path.basename(p['orig'])}")
        sheet.save(os.path.join(out, f'pairs_{s // 6:03d}.jpg'), quality=82)
else:
    side = sys.argv[4]; T = 300
    for s in range(0, len(pairs), 48):
        sheet = Image.new('RGB', (T * 8, (T * 2 // 3 + 4) * 6), (30, 30, 30)); d = ImageDraw.Draw(sheet)
        for i, p in enumerate(pairs[s:s + 48]):
            im = thumb(p[side], T); x, y = (i % 8) * T, (i // 8) * (T * 2 // 3 + 4)
            sheet.paste(im, (x + (T - im.size[0]) // 2, y)); label(d, (x, y), p['key'][10:13])
        sheet.save(os.path.join(out, f'gallery_{side}_{s // 48}.jpg'), quality=80)
print('done', out)
