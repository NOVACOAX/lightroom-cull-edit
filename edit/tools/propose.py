"""Propose per-photo Develop settings from the learned style.

usage: python3 -I propose.py <style.json> <measure.json> <out.json> [--photos photos.json] [--preset NAME]
--preset picks the client's base from style.json 'presets' (default: style['default_preset']).
The base is the photographer's preset for that client/brand, e.g. Ceremony or Club.
measure.json comes from measure.py over the ORIGINALS (edit may be null).
photos.json (optional): [{"key", "orig", "id"}] to carry Lightroom ids through.
Output: {key: {"settings": {...}, "flags": [...], "why": [...], "scene": n}}

Rules are in style.json; the README explains where each one came from.
Flags are things Claude must check by eye before applying: bw_candidate, crop_check, upright_check, mask_check.
"""
import json, sys
from datetime import datetime
from PIL import Image

style = json.load(open(sys.argv[1])); R = style['rules']
meas = json.load(open(sys.argv[2])); out = sys.argv[3]
paths = {}
if '--photos' in sys.argv:
    paths = {p['key']: p for p in json.load(open(sys.argv[sys.argv.index('--photos') + 1]))}
preset = sys.argv[sys.argv.index('--preset') + 1] if '--preset' in sys.argv else style['default_preset']
BASE = style['presets'][preset]


def table(v, t):
    for lim, val in t:
        if v < lim:
            return val
    return t[-1][1]


def exif(path):
    try:
        e = Image.open(path).getexif().get_ifd(0x8769)
        t = datetime.strptime(e.get(36867), '%Y:%m:%d %H:%M:%S').timestamp()
        return t, float(e.get(37386, 0))
    except Exception:
        return None, 0.0


props = {}
for row in meas:
    k, o = row['key'], row['orig']
    s = dict(BASE); why, flags = [], []
    A = style.get('rules_' + preset.lower(), {}).get('auto')
    if A:  # skin-target exposure (Club): last week's finished look, not a per-preset lift table
        skin_over = 0
        amb = o['mean'] < A['ambient_mean_max']
        if 'skin_L' in o and o.get('skin_frac', 0) > 0.002:
            tgt = A['skin_target_ambient' if amb else 'skin_target_flash']
            e = A['base_exposure'] + (tgt - o['skin_L'] - A['preset_L_gain']) / A['L_per_ev']
            s['Exposure2012'] = round(min(max(e, A['exp_min']), A['exp_max']), 2)
            skin_over = o['skin_L'] - tgt
            why.append(f"skin L {o['skin_L']:.0f} -> {tgt} ({'ambient' if amb else 'flash'})")
        else:
            s['Exposure2012'] = A['no_skin_exposure']; why.append('no skin found')
        if o['clip_hi'] >= A['blown_clip_hi']:
            s['Highlights2012'] = A['blown_highlights']; why.append('blown highlights'); flags.append('mask_check')
        elif o['p98'] >= A['hot_p98']:
            s['Highlights2012'] = A['hot_highlights']; why.append('hot light')
        # 2026-11-23 (v6): skin well over target AND the top end near clipping -> pull below 0
        # (#428, #453 went to about -0.2; bright frames whose p98 stays <= 244 were all kept at 0)
        if skin_over >= A.get('bright_hot_over_L', 99) and o['p98'] >= A.get('bright_hot_p98', 999):
            s['Exposure2012'] = A['bright_hot_exposure']; why.append(f"bright + hot top end: {A['bright_hot_exposure']} EV")
        if amb and o['mean'] < A['dark_shadows_mean_max']:
            s['Shadows2012'] = A['dark_shadows']; why.append('dark foreground: Shadows up')
        W = style.get('rules_' + preset.lower(), {}).get('wb')
        if W and (o['b_mid'] < W['apply_if_b_mid_below'] or o['b_mid'] > W['apply_if_b_mid_above']):
            wt = round(min(max(W['slope'] * o['b_mid'] + W['intercept'], W['min']), W['max']))
            flags.append(f'wb_check {wt:+d}')  # a suggestion: which frames get WB is a judgement (auto-apply backtested worse)
            why.append(f"cast b {o['b_mid']:.0f}: suggest temp {wt:+d}")
        p = paths.get(k, {}); t, fl = exif(p.get('orig', '')) if p else (None, 0.0)
        flags += ['upright_check', 'crop_check']
        if s['Exposure2012'] >= A['exp_max']:
            flags.append('bw_candidate')
        props[k] = {'settings': s, 'flags': flags, 'why': why, 't': t, 'id': p.get('id'), 'skin_over': skin_over,
                    'dark_add': A.get('dark_add', 0) if o['mean'] < A.get('dark_mean', 0) else 0}
        continue
    if 'skin_L' in o and o.get('skin_frac', 0) > 0.002:
        s['Exposure2012'] = table(o['skin_L'], R['exposure_by_skin_L']); why.append(f"skin L {o['skin_L']:.0f}")
    else:
        s['Exposure2012'] = table(o['mean'], R['exposure_by_mean_no_skin']); why.append(f"no skin, mean {o['mean']:.0f}")
    if o['clip_hi'] >= R['blown_clip_hi']:
        s.update(Highlights2012=R['blown_highlights'], Whites2012=R['blown_whites'], Shadows2012=R['blown_shadows'])
        why.append('blown highlights'); flags.append('mask_check')
    elif o['p98'] >= R['bright_p98']:
        s.update(Highlights2012=R['bright_highlights'], Whites2012=R['bright_whites']); why.append('bright top end')
    elif o.get('skin_L', 99) < R['lifted_skin_L_max'] and o['p98'] < R['lifted_p98_max']:
        s.update(Highlights2012=0, Whites2012=0); why.append('dark frame lifted: highlights/whites 0')
    for lim, t in R['warm_b_mid']:
        if o['b_mid'] >= lim:
            s['IncrementalTemperature'] = t; why.append(f"warm cast b {o['b_mid']:.0f}"); break
    for lim, t in R['green_a_mid']:
        if o['a_mid'] <= lim:
            s['IncrementalTint'] = t; why.append(f"green cast a {o['a_mid']:.1f}"); break
    p = paths.get(k, {}); t, fl = exif(p.get('orig', '')) if p else (None, 0.0)
    if fl and fl <= R['upright_auto_max_focal']:
        s['PerspectiveUpright'] = 1; why.append('wide lens: Upright Auto')
    else:
        flags.append('upright_check')
    if o.get('skin_L', 99) <= R['bw_flag_skin_L_max'] or s['Exposure2012'] >= R['bw_flag_exposure_min']:
        flags.append('bw_candidate')
    flags.append('crop_check')
    # 2026-12-03 (2026-12-02 review): dark frames (low overall mean, e.g. night backdrop, dim lounge) are lifted
    # past the skin target, +ev_per_10 for every 10 luma under mean_max; applied after scene snapping
    DL = R.get('dark_lift')
    lift = round(DL['ev_per_10'] * (DL['mean_max'] - o['mean']) / 10, 2) if DL and o['mean'] < DL['mean_max'] else 0
    props[k] = {'settings': s, 'flags': flags, 'why': why, 't': t, 'id': p.get('id'), 'dark_lift': lift}

# harmonise exposure inside a scene (frames shot within scene_gap_s of each other)
keys = sorted(props, key=lambda k: (props[k]['t'] or 0, k))
scene, last = 0, None
for k in keys:
    t = props[k]['t']
    if last is None or t is None or t - last > R['scene_gap_s']:
        scene += 1
    props[k]['scene'] = scene; last = t if t is not None else last
import statistics as st
for sc in set(p['scene'] for p in props.values()):
    ks = [k for k in props if props[k]['scene'] == sc]
    med = st.median(props[k]['settings']['Exposure2012'] for k in ks)
    for k in ks:
        own = props[k]['settings']['Exposure2012']
        # 2026-11-22: never snap a frame UP when its own skin is already well over target
        # (#400, #615 were lifted 0 -> +0.2 by their scene; the photographer took both to about -0.15)
        if med > own and props[k].get('skin_over', 0) >= style.get('rules_' + preset.lower(), {}).get('auto', {}).get('bright_no_snap_L', 99):
            continue
        if abs(own - med) <= R['scene_snap_ev']:
            props[k]['settings']['Exposure2012'] = med
for p in props.values():
    p.pop('t', None); p.pop('skin_over', None)
    dl = p.pop('dark_lift', 0)
    if dl:
        p['settings']['Exposure2012'] = round(min(p['settings']['Exposure2012'] + dl, R['dark_lift']['cap']), 2)
        p['why'].append(f'dark frame: +{dl} EV')
    da = p.pop('dark_add', 0)
    if da:  # very dark frames (mean luma < 60): the photographer lifts these well past the skin target
        A = style['rules_' + preset.lower()]['auto']
        p['settings']['Exposure2012'] = round(min(p['settings']['Exposure2012'] + da, A['exp_max']), 2)
        p['why'].append(f'very dark: +{da} EV (capped at {A["exp_max"]})')
json.dump(props, open(out, 'w'), indent=1)
print(len(props), 'proposals ->', out)
