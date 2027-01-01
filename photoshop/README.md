# Photoshop retouching

For the few photos that need more than Lightroom: studio backdrops with a paper roll in frame, scuffed floors, composites. It uses only local Photoshop tools, no Generative Fill or other credit-based features.

| File | What it does |
|---|---|
| `run.py` | Runs a script in Photoshop on one photo with settings from a job file. Checks free disk space first and never writes to the input. |
| `backdrop_retouch.jsx` | Covers a paper roll, extends the floor, crops, softens scuffs, lifts a dark side, and makes small subject adjustments (lift, softer lines, shine, contact shadow). Every step is optional. |
| `subject_mask.jsx` | Saves Photoshop's Select Subject cutout as a black and white JPEG. |
| `white_backdrop.py` | Cleans a white wall and floor using that cutout: reflector rim, ceiling, wall marks, uneven light, floor specks, moiré. Needs numpy, scipy and Pillow. |
| `landmarks.swift` | Finds the face landmarks in each photo with macOS Vision, one JSON line per photo. |
| `face_areas.py` | Turns the landmarks into `soften_lines` and `shine` areas in each job file, scaled to the face. |
| `jobs/` | Per-photo settings (git-ignored). |

## Steps

1. Save a snapshot of the photographer's Lightroom edit, then grade the photo.
2. Export a 16-bit TIFF, uncropped if the crop will change.
3. Write `jobs/<shoot>/<photo>.json`. Coordinates are pixels in the TIFF:

   ```json
   {
     "roll": {"seam": 1080, "band_to": 1790},
     "extend_bottom": {"px": 200, "band": 140},
     "crop": [180, 740, 5324, 8456],
     "scuffs": {"floor_top": 6740, "radius": 26, "noise": 0.9, "opacity": 82},
     "dark_side_lift": {"box": [-1320, 2240, 1480, 10240], "opacity": 35},
     "subject_lift": 5,
     "shine": {"opacity": 40, "areas": [[2650, 2105, 190, 85]]},
     "contact_shadow": {"top": 7800, "opacity": 55}
   }
   ```

   `roll` mirrors clean paper between `seam` and `band_to` over everything above `seam`. It repeats until it reaches the top. Start well below the roll's shadow, and end above the hair. `shine` areas are ellipses: centre x, centre y, radius x, radius y.

   Floor repairs: `heal` is a list of `[left, top, right, bottom]` boxes filled with local Content-Aware Fill, for small marks. `patch` copies clean floor sideways over a larger bad area: `[left, top, right, bottom, destination left, flip, feather]`. Keep the source box clear of clothes and shoes by more than the feather. `extend_bottom` with no `band` fills the new strip with Content-Aware Fill, for when shoes are too close to the edge to mirror. `extend_sides` widens the frame by that many pixels on each side by stretching the outer 800 px, which restores 3:2 after extending the floor without cropping.

   For faces, run this after the other settings are written:

   ```bash
   swift photoshop/landmarks.swift *.tif > faces.jsonl
   python3 photoshop/face_areas.py faces.jsonl photoshop/jobs/<shoot> --shine 22
   ```

   `lines_opacity` in a job sets the line softening for that photo: 38 for waist-up and 32 for full length worked well.
   For a white wall, make the cutout and clean the TIFF first, then use the cleaned TIFF as the input in step 4:

   ```bash
   python3 photoshop/run.py empty.json --input photo.tif --jpg mask.jpg --script photoshop/subject_mask.jsx
   python3 photoshop/white_backdrop.py photoshop/jobs/<shoot>/<photo>.json --input photo.tif --mask mask.jpg --output clean.tif
   ```

   `empty.json` contains `{}`. The settings go in the job's `white` block, described at the top of `white_backdrop.py`. Each photo needs about 2 GB of memory, so run two or three at a time. Look at the cutout before using it: thin chair legs can be missing, and then need a `protect` box.
4. Run it:

   ```bash
   python3 photoshop/run.py photoshop/jobs/<shoot>/<photo>.json --input photo.tif --jpg out.jpg
   ```

   Add `--psd out.psd` only when the layers are needed (about 750 MB for 45 MP).
5. Check at full size: the join, the cutout edges, the floor around the shoes, and the face next to the original.

## What the reviews taught

- **Keep the real backdrop.** Replacing the paper with a blurred copy looked fake and made the feet float. Real texture and real shadows stay; only marks are repaired.
- **"Brighten a bit" means very slight.** +15 levels on the face was far too much; +5 is the starting point.
- **Dust & Scratches with a threshold leaves contour lines** on mottled paper. A part-strength Median with a little grain doesn't.
- **Keep the floor's texture.** Scuff softening at 82 flattened it; 25 with grain 0.9 keeps the mottling.
- **Soften lines with a Lighten blend.** It lifts only the dark creases, so pores, moles and highlights stay.
- **Start the roll mirror well below the roll.** A seam near its shadow leaves a darker patch at the top of the frame.
- **Name the sliders when copying Lightroom settings between photos.** Copying everything once carried image data across and ghosted one photo onto the others.
- **Match skin brightness by measurement.** Compare the median skin value with the approved photo, then adjust orange luminance.
- **Don't crop in.** Cover rolls and stands and keep the original frame. Crop only what can't be covered, and say so first.
- **Richer skin, not only lighter.** The reviewed set raised orange saturation to 20-35. On full-length photos it also lowered orange luminance from 22 to 12.
- **Don't mirror the frame edges.** Marks near the edge turn into a symmetric pattern; stretch plain backdrop instead.
- **On a white wall, leave the temperature alone.** The cooler setting used on the blue backdrop tints white. The cleanup already makes the wall neutral.
- **Stretch fabric down over a reflector rim.** Folds stay continuous, with no crop. Start below the fingertips.
- **White walls should be light grey, not near white.** The reviewed set brought the wall down from 240-248 to about 220-239 and the skin median to about 115-131, with exposure -0.24 to -0.74, whites -17, shadows +16 and orange luminance 15. One look covered waist-up and full length.
