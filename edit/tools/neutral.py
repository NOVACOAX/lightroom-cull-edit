"""Measure neutral colour on small Lightroom renders (export_photos, ~600 px JPEGs).
usage: python3 -I tools/neutral.py <render_dir> <out.json>
Per file (keyed by the 4-digit file number): median a*/b* of bright low-chroma pixels (hi_*, L*>70, chroma<25)
and of mid greys (mid_*, 25<L*<85, chroma<20). Used by wb_plan.py."""
import sys, json, glob, os, numpy as np
from PIL import Image
def lab(rgb):
    c=rgb/255.0; c=np.where(c>0.04045,((c+0.055)/1.055)**2.4,c/12.92)
    M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]])
    xyz=c@M.T/np.array([0.95047,1.0,1.08883])
    f=np.where(xyz>0.008856,np.cbrt(xyz),7.787*xyz+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
out={}
for p in sorted(glob.glob(sys.argv[1]+'/*.jpg')):
    a=lab(np.asarray(Image.open(p).convert('RGB'),dtype=float)).reshape(-1,3)
    ch=np.hypot(a[:,1],a[:,2])
    hi=a[(a[:,0]>70)&(ch<25)]; mid=a[(a[:,0]>25)&(a[:,0]<85)&(ch<20)]
    r=lambda x,i: round(float(np.median(x[:,i])),1) if len(x)>200 else None
    out[os.path.basename(p)[4:8]]=dict(hi_a=r(hi,1),hi_b=r(hi,2),hi_n=len(hi),mid_a=r(mid,1),mid_b=r(mid,2))
json.dump(out,open(sys.argv[2],'w'),indent=0)
