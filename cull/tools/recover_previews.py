"""Recover a shoot from Lightroom's preview cache after the original JPEGs were deleted.

usage: python3 -I recover_previews.py <job_dir> <folder_photos.json> [long_edge=900]
<folder_photos.json>: the get_folder_photos result for the shoot (id, filename, dateTimeOriginal, rating).
Writes <job_dir>/p900/<id>.jpg (upright, every frame resized to the same long edge so sharpness is comparable)
and <job_dir>/photos.json in the format analyze.py expects (id, filename, path, t, rating).

How the cache works (Lightroom Classic 15, 2026-11-15):
- <catalog> Previews.lrdata/previews.db, table ImageCacheEntry(imageId = catalog photo id, uuid, digest, orientation)
- PyramidLevel(uuid, digest, longDimension) lists the cached sizes
- the file is <lrdata>/<uuid[0]>/<uuid[:4]>/<uuid>-<digest>_<longDimension>, a plain JPEG
- the JPEG is stored unrotated; orientation 'DA' means rotate 90 degrees counter-clockwise
- previews are rendered WITH the photographer's develop settings and crop, so tone measures are of the edit
- delivered frames often only have the 900 px level; rejects keep 1:1 (8256), hence the common resize
"""
import json, os, sqlite3, shutil, sys, tempfile, datetime, collections
from PIL import Image

job, listing = sys.argv[1], sys.argv[2]
edge = int(sys.argv[3]) if len(sys.argv) > 3 else 900
LR = os.path.expanduser(os.environ.get('LR_PREVIEWS', '~/Pictures/Lightroom/Lightroom Catalog Previews.lrdata'))  # override with LR_PREVIEWS
tmp = os.path.join(tempfile.mkdtemp(), 'previews.db')
shutil.copyfile(os.path.join(LR, 'previews.db'), tmp)  # copy: Lightroom keeps the live db open
db = sqlite3.connect(tmp)
raw = json.load(open(listing))
fp = {p['id']: p for p in (raw['photos'] if isinstance(raw, dict) else raw)}
levels = collections.defaultdict(list)
for u, d, m in db.execute('select uuid, digest, longDimension from PyramidLevel'):
    levels[(u, d)].append(int(m))
os.makedirs(os.path.join(job, 'p900'), exist_ok=True)
out, missing = [], set(fp)
for i, u, d, o in db.execute('select imageId, uuid, digest, orientation from ImageCacheEntry'):
    i = int(i)
    if i not in fp or not levels.get((u, d)):
        continue
    ls = sorted(levels[(u, d)])
    pick = min([l for l in ls if l >= edge] or [max(ls)])
    im = Image.open(f'{LR}/{u[0]}/{u[:4]}/{u}-{d}_{pick}').convert('RGB')
    if o == 'DA':
        im = im.rotate(90, expand=True)
    im.thumbnail((edge, edge), Image.LANCZOS)
    path = os.path.abspath(os.path.join(job, 'p900', f'{i}.jpg'))
    im.save(path, quality=92)
    p = fp[i]; missing.discard(i)
    out.append(dict(id=i, filename=p['filename'], path=path, rating=p.get('rating', 0) or 0,
                    t=datetime.datetime.strptime(p['dateTimeOriginal'], '%d/%m/%Y %H:%M:%S.%f').timestamp()))
out.sort(key=lambda p: p['t'])
json.dump(out, open(os.path.join(job, 'photos.json'), 'w'), indent=0)
print(len(out), 'recovered;', len(missing), 'with no cached preview')
