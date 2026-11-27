"""Score proposals against the photographer's final settings.

usage: python3 -I backtest.py <proposals.json> <edits.json>
Prints mean absolute error per slider for the proposal and for "base preset only",
and how often the B&W flag caught their B&W conversions.
"""
import json, sys
P = json.load(open(sys.argv[1])); E = {x['export']: x for x in json.load(open(sys.argv[2]))}
base = next(iter(P.values()))['settings']
S = ['Exposure2012', 'Highlights2012', 'Whites2012', 'Shadows2012', 'Blacks2012', 'IncrementalTemperature', 'IncrementalTint', 'Contrast2012']
print(f"{'slider':24} {'proposal MAE':>13} {'base-only MAE':>14}")
for s in S:
    ks = [k for k in P if k in E and E[k]['attrs'].get('ConvertToGrayscale') != 'True']
    from statistics import median
    bo = median(E[k]['attrs'].get(s, 0) for k in ks) if s == 'Exposure2012' else None
    mp = sum(abs(P[k]['settings'].get(s, 0) - E[k]['attrs'].get(s, 0)) for k in ks) / len(ks)
    mb = sum(abs((bo if bo is not None else P[k]['settings'].get(s, 0) if s not in ('Highlights2012','Whites2012','Shadows2012','IncrementalTemperature','IncrementalTint') else {'Highlights2012':-8,'Whites2012':-16,'Shadows2012':0,'IncrementalTemperature':0,'IncrementalTint':0}[s]) - E[k]['attrs'].get(s, 0)) for k in ks) / len(ks)
    print(f'{s:24} {mp:13.3f} {mb:14.3f}')
bw = [k for k in E if E[k]['attrs'].get('ConvertToGrayscale') == 'True']
fl = [k for k in P if 'bw_candidate' in P[k]['flags']]
print('BW: theirs', len(bw), 'flagged', len(fl), 'caught', len(set(bw) & set(fl)))
up = [k for k in P if P[k]['settings'].get('PerspectiveUpright') == 1]
print('Upright Auto proposed', len(up), 'of which they used it', sum(1 for k in up if E[k]['attrs'].get('PerspectiveUpright') == 1))
