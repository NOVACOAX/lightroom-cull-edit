"""Face brightness: median L* inside the Vision face boxes, per frame (height of the box, L*).
usage (from edit/): python3 tools/facelum.py jobs/<job> [render_dir]   (default: the originals)
reads <job>/photos.json, people.jsonl, and claude_settings.json for the crops when a render_dir is given.
A check for outdoor sets, where sand and stone are counted as skin (style.json rules_club.auto._note_2026_12_31_01)."""
import json,sys,os,glob
import numpy as np
from multiprocessing import Pool
from PIL import Image,ImageOps
J=sys.argv[1].rstrip('/')+'/'
C=json.load(open(J+'claude_settings.json')) if os.path.exists(J+'claude_settings.json') else {}
PE={o['key']:o for o in map(json.loads,open(J+'people.jsonl'))}
def f(p):
    k=p['key'];src=p['orig'];crop=[0,0,1,1]
    if len(sys.argv)>2: src=f"{sys.argv[2]}/{k[:-4]}.jpg";crop=C[k]['display_crop']
    im=Image.open(src);im.draft('RGB',(1600,1600));im=ImageOps.exif_transpose(im).convert('L');W,H=im.size;a=np.asarray(im,float)/255
    Y=np.where(a>.04045,((a+.055)/1.055)**2.4,a/12.92);L=np.where(Y>.008856,116*np.cbrt(Y)-16,903.3*Y);o=[]
    for b in sorted(PE[k]['faces'],key=lambda b:-b['h'])[:6]:
        x0,x1=[(b['x']+b['w']*q-crop[0])/(crop[2]-crop[0]) for q in(.25,.75)];y0,y1=[(b['y']+b['h']*q-crop[1])/(crop[3]-crop[1]) for q in(.25,.8)]
        r=L[max(0,int(y0*H)):int(y1*H),max(0,int(x0*W)):int(x1*W)]
        if r.size>20:o.append((round(b['h'],2),round(float(np.median(r)))))
    return k[4:8],p['n'],o
if __name__=='__main__':
    for r in Pool(4).map(f,json.load(open(J+'photos.json'))): print(*r)
