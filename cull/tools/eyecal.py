import json, os
from PIL import Image, ImageOps, ImageDraw
S='.'
paths={x['id']:x['path'] for x in json.load(open('photos.json'))}
fm={int(k):v for k,v in json.load(open('facemetrics.json')).items()}
cands=[]
for pid,fs in fm.items():
    for f in fs:
        if 'le' in f and 're' in f and f['px']>=300:
            cands.append((max(f['le'],f['re']),pid,f))
cands.sort(key=lambda c:c[0])
pick=cands[:24]+cands[len(cands)//2:len(cands)//2+6]
sheet=Image.new('RGB',(6*200,5*220),(20,20,20)); d=ImageDraw.Draw(sheet)
for k,(e,pid,f) in enumerate(pick):
    im=Image.open(paths[pid]); im.draft('RGB',(im.width//2,im.height//2)); im=ImageOps.exif_transpose(im)
    W,H=im.size; box=(int(f['x']*W),int(f['y']*H),int((f['x']+f['w'])*W),int((f['y']+f['h'])*H))
    c=im.crop(box).resize((200,200)); r,cc=divmod(k,6)
    sheet.paste(c,(cc*200,r*220)); d.text((cc*200+4,r*220+202),f"{pid} e{e:.2f} q{f.get('q',0):.2f}",fill='white')
sheet.save('eyecal.jpg',quality=85)
