"""Pull the Lightroom develop settings embedded in exported JPEGs.

usage: python3 -I extract_xmp.py <edited_dir> <out.json>
Each Lightroom export carries its crs: (Camera Raw settings) XMP, including the
original filename (crs:RawFileName). Writes one record per export:
{export, original, attrs:{crs key: value}, curves:{name:[pts]}, masks:int, mask_xml:str, crop:{...}}
"""
import json, os, re, sys

src, out = sys.argv[1], sys.argv[2]
ATTR = re.compile(r'(crs|xmp|xmpMM):([A-Za-z0-9_]+)="([^"]*)"')


def xmp(path):
    d = open(path, 'rb').read()
    i = d.find(b'<x:xmpmeta')
    j = d.find(b'</x:xmpmeta>', i)
    return d[i:j].decode('utf8', 'replace') if i >= 0 else ''


def num(v):
    try:
        return float(v.replace('+', '')) if re.fullmatch(r'[+-]?\d+(\.\d+)?', v) else v
    except ValueError:
        return v


recs = []
for f in sorted(os.listdir(src)):
    if not f.lower().endswith(('.jpg', '.jpeg')):
        continue
    x = xmp(os.path.join(src, f))
    attrs = {}
    for ns, k, v in ATTR.findall(x):
        attrs[k if ns == 'crs' else f'{ns}:{k}'] = num(v)
    curves = {}
    for name in ('ToneCurvePV2012', 'ToneCurvePV2012Red', 'ToneCurvePV2012Green', 'ToneCurvePV2012Blue'):
        m = re.search(rf'<crs:{name}>\s*<rdf:Seq>(.*?)</rdf:Seq>', x, re.S)
        if m:
            curves[name] = re.findall(r'<rdf:li>([^<]*)</rdf:li>', m.group(1))
    mm = re.search(r'<crs:MaskGroupBasedCorrections>(.*?)</crs:MaskGroupBasedCorrections>', x, re.S)
    mask_xml = mm.group(1) if mm else ''
    recs.append({'export': f, 'original': attrs.get('RawFileName') or attrs.get('xmpMM:PreservedFileName'),
                 'attrs': attrs, 'curves': curves,
                 'masks': mask_xml.count('<crs:CorrectionName') or mask_xml.count('crs:CorrectionName='),
                 'mask_xml': mask_xml})
json.dump(recs, open(out, 'w'), indent=1)
print(len(recs), 'records ->', out)
