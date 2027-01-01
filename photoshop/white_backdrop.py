#!/usr/bin/env python3
"""Clean a white studio wall and floor in a 16-bit TIFF, before the Photoshop retouch.

    python3 photoshop/white_backdrop.py job.json --input photo.tif --mask mask.jpg --output clean.tif

The mask comes from subject_mask.jsx (subject white). Settings are in the job's
"white" block; every step is optional and coordinates are pixels in the TIFF:

  rim      {"points": [[x, y], ...], "margin": [wall, subject], "reach": [base, factor]}
           Covers something along the bottom edge (reflector rim) by stretching
           the plain wall and fabric just above it down to the edge.
  ceiling  {"seam": y, "band_to": y}  Mirrors clean wall over everything above seam.
  bottom   y; mirrors the floor above y over a strip along the bottom edge.
  floor    y of the wall/floor line. Without it the whole backdrop is wall.
  neutral  0-1, how far the wall colour is pulled to neutral (default 0.8).
  even     0-1, how far shadows and vignetting are evened out (default 0.5).
  specks   0-1, how strongly dark marks on the floor are removed (default 0.85).
  moire    true removes false colour bands from a plain blue dress.
  protect  [[l, t, r, b], ...] areas to leave alone, such as chair legs.
"""
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import binary_dilation, gaussian_filter, median_filter, zoom

Image.MAX_IMAGE_PIXELS = None


def layout(path):
    im = Image.open(path)
    t = im.tag_v2
    if t[259] != 1 or tuple(t[258]) != (16, 16, 16) or t.get(284, 1) != 1:
        raise SystemExit("needs an uncompressed 16-bit RGB TIFF")
    return im.size, t[273], t[279], "<u2" if t.prefix == b"II" else ">u2"


def read(path):
    (w, h), offs, counts, dt = layout(path)
    raw = np.memmap(path, np.uint8, "r")
    buf = np.concatenate([raw[o:o + c] for o, c in zip(offs, counts)])
    return buf.view(dt).reshape(h, w, 3).astype(np.float32) / 65535


def write(src, dst, img):
    """Copy the source so its colour profile stays, then replace the pixels."""
    shutil.copyfile(src, dst)
    _, offs, counts, dt = layout(dst)
    buf = (np.clip(img, 0, 1) * 65535 + 0.5).astype(dt).reshape(-1).view(np.uint8)
    raw = np.memmap(dst, np.uint8, "r+")
    i = 0
    for o, c in zip(offs, counts):
        raw[o:o + c] = buf[i:i + c]
        i += c
    raw.flush()


def up(a, shape):
    return zoom(a, (shape[0] / a.shape[0], shape[1] / a.shape[1]), order=1, grid_mode=True, mode="nearest")[:shape[0], :shape[1]]


def rim(img, mask, o):
    h, w = mask.shape
    x = np.arange(w)
    px, py = zip(*o["points"])
    top = PchipInterpolator(px, py)(np.clip(x, px[0], px[-1]))
    row = mask[max(0, int(top.min()) - 250)]
    mw, ms = o.get("margin", [130, 75])
    top = gaussian_filter(top - (mw + (ms - mw) * row), 40, mode="nearest")
    base, factor = o.get("reach", [300, 0.8])
    start = top - (base + factor * (h - top))
    y0 = int(start.min())
    for c in range(w):
        a = int(start[c])
        t = (np.arange(a, h) - start[c]) / (h - 1 - start[c])
        k = (top[c] - start[c]) / (h - 1 - start[c])
        # Starts at the original scale and stretches gradually, so there is no visible join.
        ys = start[c] + (h - 1 - start[c]) * (t - (1 - k) * t * t)
        lo = np.clip(ys.astype(int), 0, h - 2)
        f = (ys - lo)[:, None]
        col = img[:, c]
        new = col[lo] * (1 - f) + col[lo + 1] * f
        m = mask[:, c]
        newm = m[lo] * (1 - f[:, 0]) + m[lo + 1] * f[:, 0]
        img[a:, c] = new
        mask[a:, c] = newm
    return y0


def ceiling(img, o):
    s, b = o["seam"], o["band_to"]
    n = b - s
    for y in range(s - 1, -1, -1):
        d = (s - y) % (2 * n)
        img[y] = img[s + (d if d < n else 2 * n - d - (d == n))]


def wall(img, mask, o):
    h, w = mask.shape
    k = 8
    area = np.ones((h, w), np.float32)
    if o.get("floor"):
        area = 1 / (1 + np.exp(np.clip((np.arange(h, dtype=np.float32) - o["floor"] + 50) / 12, -50, 50)))[:, None] * area
    for l, t, r, b in o.get("protect", []):
        area[t:b, l:r] = 0
    solid = gaussian_filter(up(binary_dilation(mask[::4, ::4] > 0.02, iterations=4).astype(np.float32), (h, w)), 7)
    clean = np.clip(1 - solid, 0, 1) * gaussian_filter(area, 12)
    cs = clean[::k, ::k]
    den = gaussian_filter(cs, 130 / k) + 1e-4
    gains, lows = [], []
    for c in range(3):
        small = gaussian_filter(img[..., c], 4)[::k, ::k]
        low = gaussian_filter(small * cs, 130 / k) / den
        ref = np.percentile(low[cs > 0.9], 75)
        gains.append(np.clip(ref / np.maximum(low, 0.05), 0.9, 1.6) ** o.get("even", 0.5))
        lows.append(low)
    # One brightness gain for all channels, plus a pull towards neutral so the wall matches across a set.
    g = np.mean(gains, 0)
    tone = [(np.mean(lows, 0) / np.maximum(l, 0.05)) ** o.get("neutral", 0.8) for l in lows]
    for c in range(3):
        low = up(lows[c], (h, w))
        ch = img[..., c]
        soft = gaussian_filter(ch, 3)
        # Keep the fine grain, remove most of the bumps between grain and light falloff.
        smooth = low + 0.2 * (soft - low) + (ch - soft)
        flat = clean * (np.abs(soft - low) < 0.12)
        ch = ch + (smooth - ch) * flat
        img[..., c] = ch * (1 + (up(g * tone[c], (h, w)) - 1) * (1 - mask) * gaussian_filter(area, 12))


def floor(img, mask, o):
    h, w = mask.shape
    y0 = o["floor"]
    sub, k = img[y0:], 4
    lum = gaussian_filter(sub.mean(2), 1.5)
    med = up(median_filter(lum[::k, ::k], size=21, mode="nearest"), lum.shape)
    near = up(binary_dilation(mask[y0::k, ::k] > 0.02, iterations=9).astype(np.float32), lum.shape)
    keep = np.clip(1 - near, 0, 1)
    for l, t, r, b in o.get("protect", []):
        keep[max(0, t - y0):max(0, b - y0), l:r] = 0
    bad = (med - lum > 0.022) & (keep > 0.5)
    bad = binary_dilation(bad, iterations=5)
    a = np.clip(gaussian_filter(bad.astype(np.float32), 4) * 1.3, 0, 1) * keep * o.get("specks", 0.85)
    rng = np.random.default_rng(1)
    grain = gaussian_filter(rng.normal(0, 1, lum.shape).astype(np.float32), 0.8) * 0.006
    for c in range(3):
        m = up(median_filter(sub[::k, ::k, c], size=21, mode="nearest"), lum.shape)
        sub[..., c] += (m + grain - sub[..., c]) * a


def moire(img, mask):
    blue = gaussian_filter(((img[..., 2] > 1.5 * img[..., 0]) & (mask > 0.9)).astype(np.float32), 25)
    region = np.clip((blue - 0.93) / 0.06, 0, 1)
    region = gaussian_filter(region, 6) * (region > 0)
    y = img @ np.array([0.3, 0.59, 0.11], np.float32)
    k, r = 4, region[::4, ::4]
    ysoft = gaussian_filter(y, 5)
    ys = gaussian_filter(gaussian_filter(y, 2)[::k, ::k] * r, 70 / k) + 1e-5
    ratios, off = [], 0
    for c in range(3):
        cs = gaussian_filter(gaussian_filter(img[..., c], 2)[::k, ::k] * r, 70 / k)
        ratios.append(up(cs / ys, y.shape))
        off = off + np.abs(gaussian_filter(img[..., c], 5) - ysoft * ratios[-1])
    # Where the colour is off, the brightness is banded too: smooth the band-sized part only.
    banded = np.clip(gaussian_filter(off, 30) / 0.05 - 0.3, 0, 1) * region
    den = gaussian_filter(region, 28) + 1e-4
    y = y + (gaussian_filter(y * region, 28) / den - ysoft) * banded * 0.8
    for c in range(3):
        img[..., c] += (y * ratios[c] - img[..., c]) * region


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job", type=Path)
    for a in ("--input", "--mask", "--output"):
        ap.add_argument(a, type=Path, required=True)
    args = ap.parse_args()
    if args.output.resolve() == args.input.resolve():
        raise SystemExit("output would overwrite the input")
    o = json.loads(args.job.read_text()).get("white", {})
    img = read(args.input)
    mask = np.asarray(Image.open(args.mask).convert("L"), np.float32) / 255
    if "rim" in o:
        rim(img, mask, o["rim"])
    if "ceiling" in o:
        ceiling(img, o["ceiling"])
    if "bottom" in o:
        n = img.shape[0] - o["bottom"]
        img[o["bottom"]:] = img[o["bottom"] - n:o["bottom"]][::-1]
    wall(img, mask, o)
    if o.get("floor"):
        floor(img, mask, o)
    if o.get("moire"):
        moire(img, mask)
    write(args.input, args.output, img)
    print("ok", args.output.name)


if __name__ == "__main__":
    main()
