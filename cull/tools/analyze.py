import json, sys, os
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageOps

S = os.path.dirname(os.path.abspath(__file__))
photos = json.load(open(os.path.join(S, 'photos.json')))
THUMBS = os.path.join(S, 'thumbs')
os.makedirs(THUMBS, exist_ok=True)


def lap_var_tiles(g, n=8):
    # Laplacian on grayscale, then variance per tile; focus = top tiles
    lap = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    h, w = lap.shape
    th, tw = h // n, w // n
    v = [lap[i*th:(i+1)*th, j*tw:(j+1)*tw].var() for i in range(n) for j in range(n)]
    v = np.sort(np.array(v))
    return float(lap.var()), float(v[-1]), float(v[-4:].mean())


def dhash(img):
    s = img.convert('L').resize((9, 8), Image.LANCZOS)
    a = np.asarray(s, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    return int(''.join('1' if b else '0' for b in bits), 2)


def work(p):
    try:
        im = Image.open(p['path'])
        im.draft('RGB', (im.width // 4, im.height // 4))
        im = ImageOps.exif_transpose(im).convert('RGB')
        # sharpness at fixed 1500px long edge so values are comparable
        sc = 1500 / max(im.size)
        sm = im.resize((round(im.width * sc), round(im.height * sc)), Image.BILINEAR)
        g = np.asarray(sm.convert('L'), dtype=np.float32)
        glob, peak, top4 = lap_var_tiles(g)
        lum = g.mean()
        shadow = float((g <= 4).mean()); hi = float((g >= 251).mean())
        t = im.copy(); t.thumbnail((400, 400)); t.save(os.path.join(THUMBS, f"{p['id']}.jpg"), quality=85)
        return dict(id=p['id'], fn=p['filename'], t=p['t'], w=im.width, h=im.height,
                    sharp=glob, peak=peak, top4=top4, lum=float(lum), shadow=shadow, hi=hi,
                    dh=dhash(im))
    except Exception as e:
        return dict(id=p['id'], fn=p['filename'], t=p['t'], err=str(e))


if __name__ == '__main__':
    with Pool(9) as pool:
        out = pool.map(work, photos, chunksize=8)
    json.dump(out, open(os.path.join(S, 'analysis.json'), 'w'))
    print(len(out), sum('err' in o for o in out))
