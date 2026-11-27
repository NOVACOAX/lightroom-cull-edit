import json, os, sys
from PIL import Image, ImageDraw, ImageFont

S = os.path.dirname(os.path.abspath(__file__))
a = json.load(open(os.path.join(S, 'analysis.json')))
OUT = os.path.join(S, 'sheets'); os.makedirs(OUT, exist_ok=True)
COLS, ROWS, TW, TH, LAB = 6, 5, 300, 220, 22
PER = COLS * ROWS
try:
    font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 17)
except OSError:
    font = ImageFont.load_default()
palette = [(230, 60, 60), (60, 140, 230)]

for si in range(0, len(a), PER):
    chunk = a[si:si + PER]
    sheet = Image.new('RGB', (COLS * TW, ROWS * (TH + LAB)), (25, 25, 25))
    d = ImageDraw.Draw(sheet)
    for k, x in enumerate(chunk):
        r, c = divmod(k, COLS)
        ox, oy = c * TW, r * (TH + LAB)
        t = Image.open(os.path.join(S, 'thumbs', f"{x['id']}.jpg"))
        t.thumbnail((TW - 8, TH - 8))
        sheet.paste(t, (ox + (TW - t.width) // 2, oy + (TH - t.height) // 2))
        multi = sum(1 for y in a if y['g'] == x['g']) > 1
        if multi:
            d.rectangle([ox + 1, oy + 1, ox + TW - 2, oy + TH - 2], outline=palette[x['g'] % 2], width=3)
        lab = f"#{x['n']}  g{x['g']}  s{int(x['top4'])}"
        d.text((ox + 6, oy + TH + 1), lab, fill=(255, 255, 255), font=font)
    sheet.save(os.path.join(OUT, f"sheet_{si // PER + 1:02d}.jpg"), quality=80)
print(len(range(0, len(a), PER)))
