#!/usr/bin/env python3
"""Add face retouch areas to job files from the landmarks printed by landmarks.swift.

    python3 photoshop/face_areas.py faces.jsonl photoshop/jobs/<shoot> [--lines 45] [--shine 35]

Sizes scale with face width. `soften_lines` covers the forehead, under-eyes, eye
corners and smile lines, and keeps clear of the eyes, brows, nostrils and lips.
"""
import argparse
import json
import math
from pathlib import Path


def mean(p):
    return [sum(c) / len(p) for c in zip(*p)]


def oval(cx, cy, rx, ry, tilt=0, n=36):
    c, s = math.cos(tilt), math.sin(tilt)
    pts = ((rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n)) for i in range(n))
    return [[round(cx + x * c - y * s), round(cy + x * s + y * c)] for x, y in pts]


def grow(poly, k, pad):
    c = mean(poly)
    out = []
    for x, y in sorted(poly, key=lambda p: math.atan2(p[1] - c[1], p[0] - c[0])):
        d = math.hypot(x - c[0], y - c[1]) or 1
        out.append([round(c[0] + (x - c[0]) * (k + pad / d)), round(c[1] + (y - c[1]) * (k + pad / d))])
    return out


def areas(f):
    w = f["box"][2] - f["box"][0]
    brows = [f["leftBrow"], f["rightBrow"]]
    eyes = [f["leftEye"], f["rightEye"]]
    bl, br = map(mean, brows)
    mid = [(bl[0] + br[0]) / 2, (bl[1] + br[1]) / 2]
    roll = math.atan2(br[1] - bl[1], br[0] - bl[0])
    span = math.hypot(br[0] - bl[0], br[1] - bl[1])
    up = lambda d: (mid[0] + math.sin(roll) * d, mid[1] - math.cos(roll) * d)
    nose, lips = mean(f["nose"]), f["lips"]
    lines = [oval(*up(.20 * w), span * .85, .125 * w, roll)]
    shine = [[round(v) for v in (*up(.16 * w), span * .62, .12 * w)], [round(nose[0]), round(nose[1] - .02 * w), round(.06 * w), round(.08 * w)]]
    for eye, side in zip(eyes, (-1, 1)):
        ex, ey = mean(eye)
        half = (max(p[0] for p in eye) - min(p[0] for p in eye)) / 2
        lines.append(oval(ex, ey + .115 * w, half * 1.25, .05 * w, roll))
        lines.append(oval(ex + side * (half + .065 * w), ey + .02 * w, .04 * w, .075 * w))
        corner = (min if side < 0 else max)(lips, key=lambda p: p[0])
        wing = (min if side < 0 else max)(f["nose"], key=lambda p: p[0])
        cx, cy = (corner[0] + wing[0]) / 2 + side * .045 * w, (corner[1] + wing[1]) / 2
        lines.append(oval(cx, cy, .045 * w, .12 * w, math.atan2(-(corner[0] - wing[0]), corner[1] - wing[1])))
        shine.append([round(ex + side * .02 * w), round(ey + .17 * w), round(half), round(.06 * w)])
    keep = [grow(p, 1.15, .02 * w) for p in eyes] + [grow(p, 1.05, .022 * w) for p in brows] + [grow(lips, 1, .02 * w), grow(f["nose"], .9, 0)]
    return w, lines, keep, shine


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("faces", type=Path)
    ap.add_argument("jobs", type=Path)
    ap.add_argument("--lines", type=int, default=45, help="opacity of the softened lines")
    ap.add_argument("--shine", type=int, default=35)
    a = ap.parse_args()
    for line in a.faces.read_text().splitlines():
        f = json.loads(line)
        p = a.jobs / (f["file"].split(".")[0][-4:] + ".json")
        if not p.exists():
            continue
        job = json.loads(p.read_text())
        w, lines, keep, shine = areas(f)
        job["soften_lines"] = {"opacity": job.pop("lines_opacity", a.lines), "blur": round(.02 * w, 1), "feather": round(.018 * w, 1), "areas": lines, "keep": keep}
        job["shine"] = {"opacity": a.shine, "blur": round(.08 * w), "feather": round(.04 * w), "areas": shine}
        p.write_text(json.dumps(job) + "\n")
        print(p.name, "face width", w)


if __name__ == "__main__":
    main()
