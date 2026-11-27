import json, os
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageOps

S = os.path.dirname(os.path.abspath(__file__))
paths = {x['id']: x['path'] for x in json.load(open(os.path.join(S, 'photos.json')))}
faces = {}
for line in open(os.path.join(S, 'faces.jsonl')):
    o = json.loads(line); faces[o['id']] = o['faces']


def main_faces(fs):
    # subjects = faces at least 45% the height of the largest face in frame
    if not fs:
        return []
    big = max(f['h'] for f in fs)
    return [f for f in fs if f['h'] >= 0.45 * big and f['h'] >= 0.012]


def work(pid):
    fs = main_faces(faces[pid])
    if not fs:
        return pid, []
    im = Image.open(paths[pid]); im.draft('RGB', (im.width // 2, im.height // 2))
    g = np.asarray(ImageOps.exif_transpose(im).convert('L'), dtype=np.float32)
    H, W = g.shape
    out = []
    for f in fs:
        x0, y0 = int(f['x'] * W), int(f['y'] * H)
        x1, y1 = int((f['x'] + f['w']) * W), int((f['y'] + f['h']) * H)
        c = g[max(y0, 0):y1, max(x0, 0):x1]
        if c.shape[0] < 8 or c.shape[1] < 8:
            continue
        # normalize crop to 128px so sharpness is comparable across face sizes
        c = np.asarray(Image.fromarray(c).resize((128, 128), Image.BILINEAR), dtype=np.float32)
        lap = -4 * c[1:-1, 1:-1] + c[:-2, 1:-1] + c[2:, 1:-1] + c[1:-1, :-2] + c[1:-1, 2:]
        out.append(dict(f, fs=float(lap.var()), px=int((y1 - y0) * 2)))
    return pid, out


if __name__ == '__main__':
    with Pool(9) as p:
        res = dict(p.map(work, list(paths), chunksize=8))
    json.dump(res, open(os.path.join(S, 'facemetrics.json'), 'w'))
    allf = [f for v in res.values() for f in v]
    print('photos with faces', sum(1 for v in res.values() if v), 'faces', len(allf))
    for k in ('q', 'fs', 'le', 're', 'px'):
        v = np.array([f[k] for f in allf if k in f])
        print(k, np.percentile(v, [1, 5, 10, 25, 50, 75, 95]).round(3))
