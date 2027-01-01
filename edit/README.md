# Lightroom editing

Claude edits a culled Lightroom Classic folder in the photographer's style, then learns from what they change before export. This is the companion to `../cull/`: cull first, then edit the 2-star selects.

`style.json` holds the learned style. It has **one base preset per client or brand** (`presets`: Ceremony, Club), the per-photo rules `tools/propose.py` reads, and the B&W recipe. The README explains where each value came from. Update both after every review.

## Pick the preset first

The photographer picks the base preset by event or brand, then edits on top. Ask which preset a new job uses, or match the brand on the backdrop. Pass it with `propose.py --preset NAME`.

| Preset | Job | How it was used |
|---|---|---|
| Ceremony | 2026-10-31 graduation | toned down for the job (Vibrance 25, Blacks −23, Shadows 0) |
| Club | 2026-11-08-09 club night | exactly as saved: Exposure +0.1, Contrast +5, Highlights +5, Whites −14, Blacks −28, Texture +5, Vibrance +29, Saturation +5; curve Shadows +19 / Highlights −38 (shadow split 25); Purple sat −36, Magenta sat −19 |

The club-night exports carry the brand's logo watermark, so that client has its own export preset.

## The Ceremony style (learned from 2026-10-31: 247 edits vs. their originals)

Camera: Nikon D850 shooting **JPEG**, not raw (camera profile "Embedded"). JPEGs have little latitude, so colour casts and underexposure can't always be fixed. That is why B&W exists as a rescue (see below). White balance moves are `IncrementalTemperature` / `IncrementalTint`, not Kelvin. The stock connector can't write them; the local patch in [`mcp/`](../mcp/README.md) adds them (2026-12-12).

### The gallery as a whole

- **One look across the set.** The photographer edits scene by scene and syncs: neighbouring frames share identical tone settings. Every series (arch portraits, stage, speeches, dance floor) reads the same. Consistency beats squeezing the last bit out of a single frame.
- **Bright, clean and colourful, but not washed out.** Mean brightness barely moves (139 → 140). The ends spread: the 2nd percentile goes 37 → 24 (deeper blacks) and the 95th percentile goes 205 → 218 (brighter highlights). The punch comes from the Blacks slider and the parametric curve, not the Contrast slider, which stays at 0 in 63% of frames.
- **Saturated and vivid.** Mean saturation is up about 55% (0.22 → 0.34). It comes mostly from Vibrance, which protects skin. The event colour (purple) pops. Blue walls become clean sky blue, and green walls become saturated lime.
- **Rich, warm skin.** Skin Lab a* goes 9.5 → 14.8 and b* goes 15 → 22.5. Skin brightness is lifted to about L* 45–50 (median 49.5).
- **Neutral to slightly cool white balance.** Warm casts get cooled (a yellow corridor got −16). Small cool nudges (−1 to −5) keep walls and backdrops clean. A green-wall cast on skin gets Tint +5 to +10 (magenta). On 2026-12-02 daylight frames were warmed (+1 to +12, Tint +2 to +16) and only evening tungsten frames were cooled.

### Base: applied to every select

This is the **Ceremony** user preset, toned down for this job (Vibrance 33 → 25, Blacks −28 → −23, Shadows +15 → 0). The preset's absolute Temperature/Tint do nothing on JPEGs.

| Setting | Value |
|---|---|
| Exposure / Contrast | 0 / 0 |
| Highlights / Shadows / Whites / Blacks | −8 / 0 / −16 / −23 |
| Vibrance / Saturation | +25 / +5 |
| Parametric curve | Shadows −4, Highlights +17 |
| HSL | Green hue +18 and sat +19; Aqua hue −24 |
| Texture, Clarity, Dehaze, sharpening, noise reduction, grain | 0 (camera JPEG) |

### Per photo, on top of the base

- **Exposure follows skin brightness.** It correlates −0.55 with skin brightness and only −0.2 with overall brightness. Original skin L* below 38 gets about +0.45; 38–43 gets +0.35; 43–53 gets +0.10 to +0.15; 53 and up gets 0. The darkest rescues go up to +1.0. The median is +0.18, and 82% of frames get some lift. Since 2026-12-02, dark frames (mean luma under 75) also get +0.15 EV per 10 luma below 75 (`rules.dark_lift`).
- **Dark frames lifted a lot** often have Highlights and Whites reset to 0, so the lift doesn't go flat. The stage, cake and blessing frames show this.
- **Bright venue and window shots** pull Highlights −45 to −60 and Whites −45, and lift Shadows +35 to +40. These are often paired with a linear gradient mask that pulls down the ceiling or window (006, 053), or lifts a dark foreground crowd (171, 244–247). All masks are mild linear gradients, with local exposure of ±0.1–0.5 EV.
- **Contrast** is +5 to +10 on flat stage and blue-wall series and on food. Texture +12 to +15 goes on food and night portraits.
- **Crop: 42% of frames, always 3:2, never rotated.** The median crop keeps 87% of the frame. Crops trim:
  - dead wall space above and beside the subject
  - people cut at the frame edge
  - light stands
  - the **red fire-hose reel** next to the balloon backdrop
- **Heavy crops (56–70%) rescue a moment** from a busy or backlit frame (048, 054, 069, 190).
- **Upright Auto**: 10/13 wide-lens (≤24 mm) frames, and about 40% of others where verticals show (walls, backdrop, stage).
- **Distraction removal**: the Remove tool took the fire-hose reel out of backdrop portraits it couldn't be cropped from (030–049).

### Black & white: a rescue, not a style

B&W is used on 3 of 247 frames (1.2%). The photographer's rule: **only when the colour or light can't be recovered, and the image is needed or everything else (composition, focus, emotion) is good.** In this job:

- **015**: a joyful hug, but the colours clash (green hat, denim, red) and the foreground is soft.
- **067**: the graduate dancing, with a blurred foreground figure and mixed green/blue walls. B&W, a −23 vignette and gradient masks.
- **198**: the cake feeding, underexposed (+0.98) with blue-wall light on the skin.

The recipe (`style.json` → `bw`):
- lift Exposure as needed
- Highlights −16 to −47
- Whites up (+5 to +38)
- a gentle S-curve
- Texture/Clarity +4 to +20
- a vignette when the edges are busy

Never convert a frame whose colour can be fixed.

## Pipeline (`tools/`)

Run from this folder. Each job lives in `jobs/<folder>/`.

1. **Select.** After the cull, list the 2-star photos (`export_photo_metadata` gives filename, id and rating). Write `jobs/<job>/photos.json` as `[{"key": filename, "orig": full path, "id": catalog id}]`.
2. **Measure.** `measure.py <pairs.json> <job>/measure.json` measures tone, saturation, Lab casts and skin brightness for each original. Pairs are `{key, orig, edit: null}`. It applies EXIF rotation.
3. **Propose.** `propose.py style.json <job>/measure.json <job>/proposals.json --photos <job>/photos.json` builds base + rules for each photo. It groups frames into scenes by capture time and snaps exposure to the scene median, so a series stays consistent. It flags `bw_candidate`, `crop_check`, `upright_check` and `mask_check`.
4. **Look, scene by scene.** `sheets.py gallery <pairs.json> <dir> orig` builds contact sheets. For each scene, render one or two frames in Lightroom with the proposal applied (`get_photo_preview`) and decide:
   - scene-wide Highlights/Whites/Temperature/Tint/Contrast
   - crops (3:2: trim dead space, edge-cut people and the distractions above)
   - Upright
   - B&W, by the rule above

   Write the decisions to `jobs/<job>/overrides.txt` (format in the `finalize.py` docstring).
5. **Finalize.** `finalize.py <job>` writes `claude_settings.json`, the snapshot the review diffs against. Keep it.
6. **Apply.** Call `set_develop_settings` once per photo; Lightroom only runs one Develop call at a time. Then check:
   - the before/after sheets: `sheets.py pairs` on Lightroom-rendered previews
   - a gallery sheet, for consistency across scenes
7. Masks and the Remove tool are flagged for the photographer. Claude does not paint them yet.

## After each edit: the learning loop

Ask the photographer whether to review their changes. On a yes:

1. Once they export, run `extract_xmp.py <their export folder> jobs/<job>/edits.json`. Exports carry the full develop settings and the original filename in their XMP. If they haven't exported, read the settings with `get_photo_metadata` and `sections: ["developSettings"]`.
2. Run `review.py jobs/<job> jobs/<job>/edits.json`. It writes `review.md` with:
   - each slider's bias (theirs − mine) and error
   - where we agreed on B&W, crops and Upright
   - the biggest exposure misses
   - frames they dropped
3. Look at the biggest misses side by side (`sheets.py pairs`).
4. Update `style.json`, bumping `version`. Re-run `backtest.py` on every past job so a change doesn't help one job and hurt another. Log the result below.

`backtest.py <proposals.json> <edits.json>` scores proposals against a job the photographer edited without Claude. That gives a baseline.

## Jobs

| Job | Event | Selects | Exported | B&W | Cropped | Reviewed |
|---|---|---|---|---|---|---|
| 2026-10-31 | Graduation party | 252 | 247 | 3 | 104 | learning source (they edited it themselves) |
| 2026-11-08-09 | Club night | 238 | 238 (218 + 20 in `Edited-1`) | 1 | 110 | learning source; originals deleted, settings only |
| 2026-11-14-15 | Club night (outdoor venue) | 253 (223 1★ + 30 2★) | — | 0 | 112 | edited by Claude 2026-11-16; reviewed 2026-11-16 |
| 2026-11-21-22 | Club night (outdoor venue, headliner DJ) | 237 (209 1★ + 23 2★ + 5 3★) | 235 (206 `Edited`, 24 `Edited-1`, 5 `Edited-2`) | 0 | 107 (+4 theirs) | edited by Claude 2026-11-22; reviewed 2026-11-22 |
| 2026-11-22-23 | Club night (indoor venue, band then DJ) | 125 (111 1★ + 14 2★) | 121 (107 `Edited`, 14 `Edited-1`) | 0 | 68 (+1 theirs) | edited by Claude 2026-11-23; reviewed 2026-11-23 |
| 2026-11-28-29 | Club night (outdoor venue, band then headliner DJ) | 170 (153 1★ + 17 2★) | — | 2 (#533 theirs before the edit, #126 theirs after) | 88 (+7 theirs) | edited by Claude 2026-11-30; reviewed 2026-11-30 (catalog, not exported) |
| 2026-12-02 | 50th birthday dinner (family event, outdoor terrace + indoor lounge) | 185 2★ (183 after review) | 184 (`Edited`) | 1 (#27, theirs) | 108 (117 theirs) | edited by Claude 2026-12-03; reviewed 2026-12-03 (catalog) |
| 2026-12-05-06 | Club night (indoor venue, backdrop-heavy, band then headliner DJ) | 162 (141 1★ + 21 2★) | 162 (141 `Edited`, 21 `Edited-1`) | 0 | 103 (104 theirs) | edited by Claude 2026-12-06; reviewed 2026-12-06 (catalog) |
| 2026-12-11-12 | Club night (indoor venue, backdrop-heavy, host at the booth) | 107 (93 1★ + 14 2★) | — | 0 | 89 | edited by Claude 2026-12-12; reviewed 2026-12-12 (catalog, 46 changed) |
| 2026-12-12-13 | Club night (indoor bar, backdrop then headliner DJ) | 112 (94 1★ + 18 2★; 106 after the edit) | — | 0 | 77 | edited by Claude 2026-12-14; reviewed 2026-12-14 (catalog, 45 changed) |
| 2026-12-13 | Graduation party (family event: hall, stage dances, cake, arch portraits) | 272 2★ | — | 0 | 138 | edited by Claude 2026-12-14; second pass on their notes (121 changed); reviewed 2026-12-14 (catalog, 233 changed) |
| 2026-12-18-19 | Club night (sports bar, backdrop then headliner at the booth, packed late dance) | 103 1★ | — | 0 | 58 | edited by Claude 2026-12-19; reviewed 2026-12-19 (catalog, 30 changed) |
| 2026-12-19-20 | Club night (bar with garden; three backdrop sessions, glow-stick parade, headliner at the booth) | 204 (198 1★ + 6 2★; 198 after the edit) | — | 0 | 119 (+1 theirs) | edited by Claude 2026-12-20; reviewed 2026-12-20 (catalog, 70 changed; style v10 two-way tint) |
| 2026-12-26-27 | Club night (lounge with a covered terrace; backdrop, band, headliner at the booth, stage and floor dances) | 112 1★ | — | 0 | 66 | edited by Claude 2026-12-27; reviewed 2026-12-28 (catalog, 50 changed; style v11 look lists, no rule numbers changed) |
| 2026-12-31-01 | Club night (outdoor New Year's Eve party; tent-wall portraits, stage, crowd dances, headliner at the decks, fireworks) | 81 JPEG (65 1★ + 16 2★) + 4 fireworks NEF + 1 composite | — | 0 | 34 | edited by Claude 2027-01-01; reviewed 2027-01-01 (catalog, 4 of 81 JPEGs and 4 of 5 fireworks files changed; style v12 fireworks look) |

## Learnings

### 2026-10-31: style extraction (2026-11-09)

- The base preset explains most of the look. 243–247 of 247 frames carry it unchanged.
- **Back-test of `propose.py` v1**, as mean absolute error (base preset only → proposal):
  - Exposure 0.158 → 0.133 EV
  - Highlights 6.6 → 6.5
  - Whites 7.3 → 6.9
  - Temperature 1.57 → 1.53

  Tint, Contrast, Shadows and Blacks have no rule that beats the base, so they stay at base and are set by eye per scene.
- **Highlights, Whites and Tint follow the scene, not the frame.** Single-frame metrics predicted them weakly (|r| ≤ 0.4). A green-cast tint rule did worse than leaving Tint at 0, so it was dropped. This is why step 4 is scene by scene.
- The B&W flag (very dark skin or exposure ≥ +0.8) caught 1 of 3. B&W is a judgement call: flag candidates, decide by eye.
- They dropped 5 of 252 selects at export, though all 5 had the base preset synced: `_DSC6045` (mostly flat green wall), `_DSC6252`, `_DSC6298`, `_DSC6391`, `_DSC6661`. These are worth passing to the cull's learnings.
- The other shoot folders (`2026-08-08-09` … `2026-10-31-01`) each have an `Edited-1` export. Running `extract_xmp.py` over them would show whether the base changes between venues and events (other presets exist too).

### 2026-11-08-09: Club style (2026-11-15)

The photographer edited it themselves and deleted the originals. `extract_xmp.py` over both export folders gave every slider (`jobs/2026-11-08-09/edits_main.json`, `edits_sep.json`). Without the originals, the exposure rules can't be back-tested for this preset.

- **The preset changes by client.** Club is the base of 224 of 238 frames. 13 got the alternate look and 1 went B&W. Ceremony's toned-down base would be wrong here.
- **Backdrop portraits are flash-lit, so the preset needs no per-frame changes.** Exposure stays at the preset's +0.1. 77 of 141 are cropped (median keeps 86%, always the original ratio) to trim dead backdrop and floor. 27 got Upright for the backdrop verticals.
- **Party frames are ambient light and get lifted.** Exposure median +0.3 (p90 +0.58, max +0.92). Shadows +19 to +37 on dark foreground people. Dehaze +9 to +17 on smoky frames. Highlights −16 to −44 only where a light or face is hot. Under the late cool LED (DJ booth, cake) Temperature goes **up** +2 to +8. That is warming, the opposite of the cooling on 2026-10-31.
- **The alternate matte look** (`style.json` → `alt_look`) went on 13 frames, 8 of them in the separate 2★ set: ultra-wide selfies, close candid portraits and the cake feeding. It sets Vibrance and Saturation to 0, Whites and Blacks to 0, Texture +25, Clarity −11, and adds a darkening point curve (57→44, 115→104). Treat it as a mood choice for intimate, close frames, and ask before using it.
- **B&W is still a rescue:** 1 of 238 (_DSC8000, a laughing close-up that needed +1.2 EV).
- **Crop and Upright are this preset's main per-frame work**, as on 2026-10-31: 110 of 238 cropped, 32 Upright, no masks, no Remove tool.

### 2026-11-14-15: first Club edit by Claude (2026-11-16)

- **Same preset, different venue light.** These originals are about 5 L* darker than 2026-11-08-09 (skin L* 38.6 vs ~44 finished), so "preset as-is" would have left them dull. Exposure now **targets last week's finished skin brightness** (flash 44.8, ambient 43.6) instead of copying last week's slider values. See `style.json` → `rules_club.auto` and `propose.py --preset Club`.
- **Calibrated on a Lightroom render:** +0.35 EV moved skin L* 39.7 → 44.3, about 13 L* per EV. The result was median +0.49 EV, with 10% at +0.85 to +0.95. Spot renders at 0, +0.5 and +0.95 all looked right.
- **Shadows +20** on 60 dark ambient frames; Highlights −20/−35 on 4 hot or blown ones.
- **Matte alt look on 9 close selfies and close-ups:** #26, #129–130, #221–222, #245, #247–248, #485.
- **No B&W.**
- **Applied in two passes, about 90 Lightroom calls instead of 253.** First the shared preset was copied from one finished frame with `copy_develop_settings` (whitelisted keys). Then each Exposure/Shadows/Highlights group was set once and copied. `verify.py` read every frame back: 253/253 match `claude_settings.json`.
- **Crops, Upright and white balance were added in a second pass the same day:**
  - **Crops: 112 of 253 (44%).** `tools/humans.swift` (macOS Vision people + face boxes) feeds `tools/geometry.py`, which proposes a crop keeping 0.93 of each side, so the ratio holds and the area kept is 86%, last week's median. It anchors on the main subjects (heads keep headroom; feet stay in when they fit). Crops are only applied where they help: backdrop sittings whose subjects span less than 0.75 of the width, party frames under 0.6, or someone cut at the edge. Each proposal is drawn on `jobs/<job>/geom_sheets/` and was checked by eye. Vetoed: the face-paint mirror shot (#94), the two selfies (#221–222), the dense crowd at the booth (#336), the smoke shot (#516) and the dark group by the gas cylinders (#611).
  - **Crops must be written in sensor coordinates.** Lightroom's Crop values are relative to the unrotated sensor image. A portrait frame with EXIF orientation 8 maps display (l, t, r, b) to Top=l, Bottom=r, Left=1−b, Right=1−t; orientation 6 maps to Left=t, Right=b, Top=1−r, Bottom=1−l. This was verified on one frame of each before the batch.
  - **Upright Auto: 25 (10%).** It goes on frames whose verticals (measured with numpy gradients) lean at least 1.4° on the backdrop or 3° in the party, and never on alt-look selfies. Two frames had it removed after rendering: #454, where the warp left white corners, and #165, a pose tilted on purpose. Check Upright renders for white wedges, and re-request at 1024 px before trusting a small cached thumbnail.
  - **White balance: +6 on the 6 blue-lit DJ/dance frames (#325, #698–705).** The connector won't write `IncrementalTemperature`, and an absolute `Temperature` write is accepted but does nothing on a JPEG (checked by render). It works by `copy_develop_settings` from one of last week's frames that carries IncrementalTemperature +6, with no whitelist. That copy also overwrites Exposure and Highlights, so those are re-set right after. `verify.py` checks `whiteBalance` = Custom on exactly those 6.
  - The readback after all writes: 253/253 frames match `claude_settings.json` (tone, crop, Upright, WB).

### 2026-11-14-15 review (2026-11-16)

The photographer changed 105 of my 253 edits. They exported 76 of them (49 of 223 1★ and 27 of 30 2★), so the review reads all 253 from the catalog. `get_photo_metadata` doesn't return the relative white balance, so for the 20 frames not yet exported it was read with a `copy_develop_settings` dry run, which reports the target's current values. Tools: `jobs/2026-11-14-15/review_catalog.py` (per-frame diff), `review_exposure.py` (rule back-test), `their_wb.json`.

- **Exposure: the skin target holds.** 190 of 253 were kept as I set them.
  - Where they changed it, the median was −0.1 EV at every level.
  - Big misses in both directions came from frames with few skin pixels (`skin_frac` < 0.1), where the skin reading is unreliable: #62, #159, #253, #403, #406 were lifted too much, #603, #608 too little.
  - Very dark frames (mean luma < 60) got more lift, e.g. #540–542 went 0.42 → 0.93.
  - The bright LED stage frames #698 and #702 went to −0.7 EV and much warmer.
  - **v4:** very dark frames get +0.5 EV, capped at 0.95. Back-test error: 0.065 EV on all frames (v3: 0.063) and 0.235 on the frames they changed (v3: 0.249). Lowering the target by 1.3 L* would fit the changed frames better (0.19) but moves the 190 accepted ones, so the target stays; check the −0.1 trend on the next club-night job.
- **White balance: they changed 30 frames,** and the amount follows the cast (r = −0.79 with mid-tone b*).
  - Blue-cast frames got +3 to +6; orange-lit frames got −6 to −22, median −13.
  - Two tint rescues: #393 (+19 / −20) and #446 (−12 / +29).
  - My +6 on the DJ frames was kept on 4 of 6. #698 went to +26 and #702 to +13.
  - **Auto-applying the formula back-tested worse than doing nothing,** because they corrected only about half of the strong casts. `propose.py` now flags `wb_check ±N` (b* < −8 or > 20), and Claude picks frames by eye per scene.
  - How to copy a given temperature from a donor frame is in `style.json` → `rules_club.wb.how`.
- **Alt look was wrong.** It replaces the Club curve and HSL; it isn't layered on them.
  - All 13 alt frames on 2026-11-08-09 had the parametric curve at 0, purple/magenta saturation at 0 and, on 11 of them, vignette −20. They fixed #129–130 that way and gave #98, the face-paint mirror close-up, the full look.
  - `style.json` `alt_look` is corrected. 7 frames in this job still carry my old version: #26, #221, #222, #245, #247, #248, #485, all 2★ and already exported. The photographer chose to leave them as delivered (2026-11-16), so don't flag them in a later review.
- **Crops: 92 of my 112 were kept unchanged.**
  - Backdrop crops were too tight: they loosened 16 of 57 to about 0.95 per side. Backdrop crops now keep 0.96 per side.
  - Party crops were right (51 of 55 kept). They added 12 more party crops for clutter and edges, which the subject-span rule doesn't see; that stays a by-eye call.
  - Upright: they kept 24 of my 25, removed #282, and added #31 and #685.
- **Small extras:** Red hue +10 to +13 on 3 frames, −3 to −10 on 2 (skin under coloured light). Highlights −15 to −55 on 4 bright frames.

### 2026-11-21-22: Club edit by Claude (2026-11-22)

- **All 237 starred frames** (1★, 2★ and 3★) got the Club preset, with exposure from the skin target. The median is +0.23 EV (last job +0.49). This venue's flash frames were brighter, so many backdrop frames stayed near 0. Shadows +20 went on dark ambient frames, and Highlights −20/−35 on 7 frames with hot tent lights.
- **Crops: 107 (45%)** from `geometry.py` (backdrop 0.96 per side, party 0.93). Vetoed: the outfit detail #493, the close-up #542, and the packed booth runs #555–572 and #583–590. **Upright: 29.** Vetoed on #48 (keystone −15.8) and #467, where the risk of white wedges was high.
- **Alt matte look (the corrected version, which replaces the curve and HSL, with vignette −20) on 10 frames:** the ultra-wide selfies #235–239 and #266–268, and one guest's tight ultra-wide portraits #103 and #111.
- **No B&W.** The candidates #119, #538 and #593 are dark, but their colour is recoverable.
- **White balance could not be applied.** #408 and #467 have a blue LED cast (suggested +6 to +8). The connector rejects `IncrementalTemperature`, and **the donor frames listed in `style.json` → `rules_club.wb.how` are gone**, because the 2026-11-08-09 and 2026-11-14-15 folders were removed from the catalog. Both frames are flagged for the photographer. To restore auto-WB, keep one donor frame per temperature in the catalog, or set it by hand.
- **Masks flagged:** blown tent lights on #568, #571 and #635.
- **Applied in about 140 Lightroom calls:** one copy of the shared preset to 226 frames, then a set call per frame or group for exposure, crop and Upright, then the 10 alt frames one by one. `verify.py` on the readback: 237/237 match `claude_settings.json`, and the vignette is on the alt frames only.

### 2026-11-21-22 review (2026-11-22)

They exported 235 of 237 frames into `Edited` (1★), `Edited-1` (2★) and `Edited-2` (3★). Export names collide across the three folders, so `edits.json` keys them by `original`. **They changed only 10 of the 235 frames**, against 105 of 253 on 2026-11-14-15. `review.py` miscounts crops: it reports crops on uncropped frames. `jobs/2026-11-21-22/review_diff.py` is the reliable per-frame diff.

- **Exposure: kept on 229 of 235.**
  - The very-dark +0.5 add was kept on 13 of 16 frames. Three late-night frames were pulled back: #573 0.93 → 0.30, #578 → 0.60, #593 → 0.62. The rule stays; watch it next job.
  - **Scene snapping lifted two over-bright frames** (skin 9 and 18 L* over target) from 0 to +0.2. They took both to about −0.15 (#400, #615).
  - **v5:** a frame whose skin is at least `bright_no_snap_L` (8) L* over target is never snapped up. Backtest MAE on this job went 0.0094 → 0.0078 EV, and 2026-11-14-15 is unchanged (0.0951, no frame differs).
- **Crops:** all 107 were kept. They added 4: #360 (and removed its Upright), #400, #573, and #493, the outfit detail I had vetoed, which was wrong. They tightened #119 and #532 (top +0.05, right −0.05). That is a small hint that party crops could go a little tighter; not changed yet.
- **White balance: they did not touch my two blue-cast flags (#408, #467).** Instead they cooled the orange-lit #532 (−15 / −6) and #531 (−2). This confirms WB is a by-eye call, not a rule.
- **The alt look was kept on all 10 frames**, so the corrected recipe holds. No B&W, as I had it.
- **Dropped at export:** #607 (a two-shot by the building) and #635 (blown tent lights, flagged for a mask). Both were 1★; worth noting for the cull.

### 2026-11-22-23: Club edit by Claude (2026-11-23)

- **All 125 starred frames** (1★ and 2★) got the Club preset, with exposure from the skin target. The median is +0.19 EV. This indoor venue's backdrop flash was dimmer (skin L* 35–39), so most backdrop frames got +0.5 to +0.75. Most party frames were flash-lit and stayed at 0. Shadows +20 went on 22 dark ambient frames, and Highlights −20 on 7 frames with hot lights near the booth. Test renders of #11 (+0.69) and #201 (+0.95) looked right before the batch.
- **Crops: 68 (54%)**, using the README rule (backdrop span < 0.75, party < 0.6, or someone cut at the edge) on `geometry.py` proposals. `build_final.py` now applies that rule itself instead of a hand-made `final_crop`. Vetoed: #136 (the crop cut a dancer at the right edge) and #395 (a close two-shot).
- **Upright: 11, all backdrop.** On this backdrop it zooms slightly and cuts a little more leg (#34 goes from mid-shin to the knee). The originals are already framed tight, so check that trade-off in the review.
- **Alt matte look on #395 only**, a close two-shot (2★).
- **No B&W, and no white balance**, because there are no donor frames to copy it from.
- **Applied in about 85 Lightroom calls:** one preset copy from a finished 2026-11-21-22 frame to 124 frames, 12 groups set once and copied, 59 single writes and the alt frame. `verify.py` on the readback: 125/125 match `claude_settings.json`, and the vignette is on #395 only. One write timed out but had landed.

### 2026-11-22-23 review (2026-11-23)

They exported 121 of 125 (107 1★ to `Edited`, 14 2★ to `Edited-1`) and **changed only 12**, against 10 of 235 last job. `review_diff.py` (copied from the last job) gives the per-frame diff.

- **Crops and Upright held.** All 68 crops and all 11 Upright frames were kept, including the backdrop ones that zoom to the knee. They added Upright to #11 and #473, and tightened #11, the first backdrop frame (top +0.03, right −0.06, bottom −0.03). The alt look on #395 was kept.
- **Exposure: kept on 113 of 121.**
  - **Bright and hot frames go below 0.** #428 went to −0.21 and #453 to −0.16. They are the only frames at least 8 L* over target whose p98 is ≥ 247; the 14 bright frames they kept at 0 all have p98 ≤ 244. **v6** sets those frames to −0.2 (`bright_hot_over_L` 8, `bright_hot_p98` 246, `bright_hot_exposure` −0.2). Backtest exposure MAE: this job 0.0144 → 0.0118 EV. 2026-11-21-22 (0.0474) and 2026-11-14-15 are unchanged, with no frame affected.
  - **The late ambient frames were lifted a bit more:** #426 +0.33, #463 +0.28, #473 +0.20, #468 +0.10, and #470 +0.10 even though it is flash-lit. Last job they pulled late frames *down*, so there is no rule yet. Watch the last scene of the night next time.
- **Shadows +26/+35 on #433–434**, dancers in dark tops under flash: a by-eye call.
- **Tint +18 on the 2★ seated couple by the glass doors (#316, #325).** No measurement predicts it (#162 has a much stronger green cast and was left alone), so it stays a by-eye call. The connector can't write tint anyway.
- **Dropped at export:** #201 (the very dark +0.95 lift of a guest whose other frames went to the 2★ set), #344, #377 and #457. All four were 1★; worth noting for the cull.

### 2026-11-28-29: Club edit by Claude (2026-11-30)

- **All 170 kept frames** (153 1★ and 17 2★, after the cull review) got the Club preset, with exposure from the skin target. The median is +0.1 EV. Backdrop frames under this venue's flash mostly sit at 0 to +0.36. The late dark couples (#603–618) and #112 got the full +0.95, which a test render of #618 confirmed looks right. Shadows +20 went on 27 dark frames, Highlights −20/−35 on 12 frames with hot lights, and −0.2 EV on 3 bright, hot booth frames (v6 rule).
- **Backdrop sittings recur through the night** (#1–23, #47–124, #153, #187–253, #436–438, #475–485), so `geometry.py` now also takes a range list instead of only a last-frame number. `build_final.py` reads the same list from `backdrop.txt`.
- **Crops: 88 (52%).** The README rule picked them from `geometry.py`, plus one by eye. Vetoed: the tight close-up #626. **Upright: 18.** Vetoed on #603 (tilted close two-shot), and removed from #645 and #679 after the render showed white wedges.
- **B&W: #533, the photographer's choice.** They had already converted it before the edit (grayscale on, every other slider at default), and asked for it to stay B&W. It got the `bw` recipe on top of +0.95 EV and Shadows +20. The recipe replaces the Club curve and colour work, as the alt look does, and adds a −15 vignette. A hand crop (L 0.08, T 0.17, R 0.88, B 0.97) takes out the club flag on the right. This is a dark, single-subject frame against busy foliage, which fits the rescue rule.
- **Alt matte look on 4 frames:** the 2★ close portraits #112 and #114, the tight close-up #626 and the ultra-wide selfie #681.
- **No white balance.** #612 and #624 are flagged with an orange cast (−8/−9), but there is still no way to write it.
- **Applied in about 130 Lightroom calls:** one preset copy from a finished 2026-11-21-22 frame to 165 frames, 99 groups (23 of them copied to their members), the 4 alt frames, and #533. `verify.py` on the readback: 170/170 match `claude_settings.json`. The only difference is Vibrance and Saturation on the B&W frame, which Lightroom doesn't report for grayscale. The #533 crop read back differently once. I took that for Lightroom and re-set it, but the review showed it was the photographer's own crop. They have since put it back.

### 2026-11-28-29 review (2026-11-30)

They haven't exported yet, so the review reads all 170 frames from the catalog (`get_photo_metadata`). `jobs/2026-11-28-29/review_catalog.py` gives the per-frame diff, written to `review_catalog.json`. White balance and the gray mixer were read with a `copy_develop_settings` dry run, and masks with `list_masks` / `get_mask`. **They changed 47 of 170**, against 12 of 121 last job, but most changes are small.

- **Exposure: kept on 145 of 170.** Where they changed it the median was −0.12 EV.
  - Flash frames over the skin target went below 0: #37, #283, #666, #670 to −0.2, the face-paint pair #175/#176 to −0.4, and #5, #410, #426 slightly.
  - Scene 27 (#376–380, flash-lit guests against the black night sky) went from +0.65–0.69 to +0.1–0.2. The very-dark +0.5 add fired on #376 because the black sky makes the frame read as dark.
  - **No rule change.** Two fixes help this job but hurt 2026-11-21-22 or 2026-11-22-23, so neither was adopted: lowering `bright_hot_p98` to 240 or 230, and applying the very-dark add only when the skin itself is dark. Exposure MAE for 2026-11-21-22 / 2026-11-22-23 / this job was 0.0486 / 0.0299 / 0.0317 as is, 0.0486 / 0.0316 / 0.0307 with p98 240, and 0.0593 / 0.0341 / 0.0286 with the skin-gated add.
  - The +0.95 lifts on the dark late couples (#603–618), #112 and #126 were kept.
- **B&W: they edited #533 further and added a second B&W, #126.**
  - **#533:** they kept the bw recipe and the +0.95 lift, then added:
    - a gray mixer: Orange +16 (lifts the skin), Green −19 (darkens the foliage), Red +6
    - two linear-gradient burns, at −0.85 and −0.23 EV, that pull the bright background down
    - a looser crop than my hand crop: it keeps the edge of the flag and leaves more headroom

    The finished frame is much moodier than mine. `style.json` → `bw_gray_mixer_foliage` keeps the mixer for frames full of foliage. Gradient burns stay a flag for the photographer.
  - **#126**, a dim interior crowd under mixed LED light (2★), went B&W with the Club tone sliders and curve unchanged, grayscale on, a −16 vignette and their own crop. It is the rescue rule again: the mixed colour couldn't be saved.
- **Crops:**
  - **Backdrop:** they kept 50 of my 60 crops. On 10 they went tighter, to about 0.90 per side, taking more off the top (0.06–0.13) and keeping the feet: #3, #58, #60, #62, #116, #124 and others.
  - **Party:** they added 7 crops on portrait frames (#37, #376, #418, #453, #607, #663, #707), each trimming the top.
  - **Rotation:** #108 got −5.7° rotation instead of Upright.
- **Upright: they added it on 6 backdrop frames** that lean less than 1.4° (#3, #47, #51, #58, #63, #101), so they straighten the backdrop more often than my threshold does. With one job behind it, that is a note, not a rule.
- **White balance: 4 frames by hand.** #2 +5, #5 +3 (tint +4, and Contrast 15 / Shadows −14), #261 −7 / +3, #442 −3. None of them were my flags (#612, #624), which again shows WB is a by-eye call.
- **Small extras:**
  - #292 (the headliner from behind over the crowd): Dehaze +16, Clarity +10, Texture 9, vignette −32.
  - #126: vignette −16.
- **Dropped from delivery:** #147, #329 and #659 are now unrated. These are worth noting for the cull.
- `style.json` v7 records these notes only. `finalize.py` now skips `_note` keys when it applies the bw recipe.

### 2026-12-02: Ceremony edit by Claude (2026-12-03)

The first family event edited by Claude, and the first with the Ceremony preset since the graduation it was learned from.

- **All 185 selects (2★)** got the toned-down Ceremony base (Vibrance 25, Blacks −23, Shadows 0, the Ceremony curve and green/aqua HSL), with exposure from the skin target. The median is +0.15 EV and the range is 0 to +0.45. Highlights −8 / Whites −16 on most frames; the 42 dark lifted frames have both at 0, as the graduation's were.
- **Crops: 108 (58%)**, more than the graduation's 42%. The terrace backdrop sittings and long dinner tables leave dead space at the edges, and the README rule picked them. Vetoed after the `geom_sheets` check: the big sung tribute group (#448, #451), where a 0.93 side cut clips the people on the end, and the final group (#616).
- **Upright: 70**, on frames at 24 mm or wider or leaning ≥ 1.4°. This follows the graduation (Upright on 10 of 13 wide-lens frames), not the 3° party threshold of the club nights. Vetoed on the guestbook flat-lay (#481), whose −26 keystone is the camera angle, not a lean. Test renders of the strongest corrections (#147, #163, #242, #394, #400, #431, #451, #616) show no white wedges.
- **No B&W.** `propose.py` flagged #27 (no skin found, mean 54), but it is a colour arrival shot through glass doors that holds up in colour.
- **No white balance.** Ceremony cools warm casts, and `propose.py` asks for −3 on 32 frames, −5 on 12 and −10 on 10, mostly under the terrace bulbs and the indoor lounge's tungsten pendants. The connector won't write `IncrementalTemperature`, and no catalog frame carries a cooling value to copy from. The 22 frames at −5/−10 are flagged for the photographer.
- **Applied in about 65 Lightroom calls:** the base from one finished frame to the other 184 (whitelisted keys), Upright copied to 69, 13 exposure groups set once and copied, the 4 common crop shapes set once and copied, and 18 one-off crops. `verify.py` on the readback: 185/185 match `claude_settings.json`.

### 2026-12-02 review (2026-12-03)

They exported 184 to `Edited/`; the review reads all 185 from the catalog (`get_photo_metadata`, `theirs_1/2.json`) with `jobs/2026-12-02/review_catalog.py`. White balance came from `copy_develop_settings` dry runs (`their_wb.json`). **They changed 134 of 185**, most of them only in exposure.

- **Exposure: they lifted dark frames past the skin target.** 106 changed, 89 up and 17 down. The lifts follow the overall frame mean, not skin: night backdrop sittings (scenes at mean 53–59) went +0.3, the dim lounge tribute (#347–355) to +0.9–1.0, while frames with the same skin L* in brighter scenes stayed put.
  - **New rule (`style.json` v8, `rules.dark_lift`):** +0.15 EV per 10 luma the frame mean is under 75, capped at +1.0, added after scene snapping. Exposure MAE: 2026-12-02 0.130 → 0.106, 2026-10-31 0.128 → 0.129 (unchanged; few frames there are that dark). The Club output is byte-identical.
  - Not adopted: −0.1 EV for p98 ≥ 230. They darkened 8 of 19 such frames here, but the rule backtested 0.106 → 0.108 here and 0.129 → 0.127 on the graduation, which isn't consistent.
- **B&W: they made #27 (_DSC3112) B&W.** It was the one `bw_candidate` (no skin, mean 54) and I kept it in colour. Their version: grayscale, +1.69 EV, Highlights −34, Blacks 0, no gray mixer. When the flag fires on a frame this dark, take it B&W.
- **White balance goes both ways by light, not one way.** 30 frames got a custom WB:
  - Daylight arrival frames before sunset (#3–112, except #64) were *warmed* +1 to +12 and tinted magenta +2 to +16, including two I flagged to cool (#14 b* 17, #17).
  - Evening frames under the bulbs and lounge pendants were cooled −1 to −10 (17 frames). Where they did, my magnitudes matched (#142, #431, #473, #569 exactly). But only 9 of my 54 cooling flags were acted on (4 of the 22 strong ones), so the flags are low precision on this kind of event. Still not writable; keep them as flags only.
- **Crops agree.** They kept 74 of my crops exactly and moved 32 (median area unchanged, 0.86 party / 0.92 backdrop), added 11 and removed 2. My veto on the tribute group was wrong: they cropped #451 to 0.76. They also cropped the 16 mm toasts (#581, #584) to about 0.76.
- **Upright: 82% agreement, rule unchanged.** They kept 56 of my 70, removed 14, added 20 (76 in all). Removed: mostly the balloon/hedge backdrop sittings (#163–196) and the 16 mm toasts (#581–588). Added: whole indoor-lounge scenes with strong lines (#421–427, #503–514, #551–569) at 30 mm and small tilt. No focal/tilt/backdrop rule scored better (best 153/185 vs 151/185); it follows the room's lines, which `geometry.py` doesn't measure.
- **Other:** Highlights pulled hard on 6 bright-window frames (−19 to −50), a −12 vignette on #23, and Vibrance 20 on #56.
- **Cull feedback:** #149 (_DSC3242, backdrop) and #242 (_DSC3337, the buffet) went down to 1★.

### 2026-12-05-06: Club edit by Claude (2026-12-06)

- **All 162 kept frames** (141 1★ and 21 2★, after the cull review) got the Club preset, with exposure from the skin target. The median is +0.23 EV. The backdrop flash at this venue sits at skin L* 38–47, so most sittings got +0.1 to +0.3. The dim late tables and dance floor got +0.4 to +0.95 with Shadows +20, and the frames in the headliner booth are flash-bright (skin L* 51–63) but stay at 0, because only #322 is hot enough for the v6 −0.2 rule. Test renders of #6, #234, #368, #105 and #11 looked right before the batch.
- **Crops: 103 (64%)** by the README rule on `geometry.py` proposals. Backdrop sittings recur all evening (`backdrop.txt`: #2–26, #40–142, #147–179, #183–227, #237–305). There were no vetoes.
- **Upright: 35**, 31 of them backdrop. On #11 (_DSC3832) Upright clips the shoes of a full-length frame; it was kept, as on 2026-11-22-23.
- **Alt matte look on #105 (_DSC3932)**, the ultra-wide close-up, 2★.
- **No B&W.** `bw_candidate` fired on #384 (_DSC4241) and #458 (_DSC4317), but both show skin and hold up in colour, so by the rescue rule they stay colour.
- **No white balance.** 14 frames are flagged for warming (+6 to +10, a blue cast under the booth's LED and the backdrop light), but it still can't be written.
- **Applied in about 120 Lightroom calls:** one preset copy from the 2026-11-21-22 donor frame to 161 frames, 117 per-frame groups (25 set once and copied), and the alt frame. `verify.py` on the readback: 162/162 match `claude_settings.json`.

### 2026-12-05-06 review (2026-12-06)

They exported all 162 (141 1★ to `Edited`, 21 2★ to `Edited-1`). The review reads the catalog (`theirs_1/2.json`) with `jobs/2026-12-05-06/review_catalog.py` (copied from 2026-12-02). **They changed 31 of 162**, the fewest since 2026-11-22-23, and every change is small. `style.json` is unchanged.

- **Exposure: kept on 148 of 162**, MAE 0.014 EV. The 14 changes go both ways (−0.3 to +0.3, median +0.1), so they don't point to a rule:
  - The four biggest single-frame backdrop lifts were pulled back: #24 0.56 → 0.36, #88 0.90 → 0.60, #78 0.57 → 0.47, #63 0.40 → 0.30, plus #74 to +0.03. On 2026-11-22-23 they kept +0.5 to +0.75 on dim backdrop flash, so it isn't a cap yet. Watch flash backdrop frames lifted past +0.5.
  - Others went up 0.1–0.2 (#32, #34, #75, #85, #91, #118), and two headliner-booth frames went up despite bright skin (#349 0 → +0.3, #350 0 → +0.2). That is the opposite of 2026-11-28-29, where bright booth frames went below 0.
- **Upright: they kept 30 of my 35 and added 5**, 94% agreement per frame. They removed it from #147, #160, #173, #238 and #251, which lean 1.9–3.4°, more than most frames, and added it on #12, #15, #34, #218 and #349, which lean only 0.2–1.3°. The tilt `geometry.py` measures is not what they straighten by. That's the same finding as 2026-12-02; no rule.
- **Late dim frames lose a little colour.** The fur-hat dancer (#462, #464), #366, #456 and #473 went from Vibrance 29 to 20–24, all lifted ambient frames. Dehaze +35 on #456 and +18 on #473, two hazy late frames (as #292 on 2026-11-28-29). Two jobs now show Dehaze on haze; still a by-eye call.
- **Crops:** they kept 99 of my 103 exactly. They loosened #51 and #174 to almost full frame and nudged #60 and #251 (with a 0.03° straighten). They added one crop: the close pair #368, 10% off the top and right.
- **White balance:** only #41 (Tint +5, Temperature as shot). None of my 14 warming flags were acted on, so on Club nights the flags remain low value.

### 2026-12-11-12: Club edit by Claude (2026-12-12)

- **All 107 kept frames** (93 1★ and 14 2★, after the cull review) got the Club preset, with exposure from the skin target. This venue's backdrop flash is bright (skin L* 48–64), so most sittings stay at 0 and three hot frames go to −0.2 (v6 rule: #209, #220, #221). Party frames got +0.2 to +0.76, with Shadows +20 on the dim ones; the face-painting run (#26–30) got +0.5 to +0.73.
- **Crops: 89 (83%)**, by the README rule on `geometry.py` proposals (`backdrop.txt`: #1–17, #31–34, #36–138, #209–244). That is higher than usual because the job is mostly backdrop sittings. There were no vetoes.
- **Upright: 23**, 21 of them backdrop.
- **No alt look.** The face-painting frames (2★) were the candidate, but they are wide environmental shots under the venue's red and blue light, not tight close-ups; a test render of #27 in the Club look held up.
- **No B&W** (no `bw_candidate`).
- **White balance on 29 frames, added the same day once the connector patch could write it.** Each frame was measured on a small Lightroom render: the median b* of its near-neutral pixels (bright whites and mid greys). I calibrated with a test render: +10 `IncrementalTemperature` moves those neutrals about +5 b*, and −10 `IncrementalTint` moves a* only about −1.7.
  - **Party frames (24):** all ambient party frames read cool (b* −6 to −13). They were warmed toward b* −4, not fully neutral, so the venue still reads as night: +4 to +14, median +8.
  - **Backdrop frames:** whites were already neutral to slightly warm (b* 0 to +5). Their high cull-time b* came from the orange banner and red carpet, so they were left alone. Only the three with warm whites were cooled: #98 −16, #231 −14, #237 −7.
  - **Tint −10** on the four purple-lit frames (mid-grey a* ≥ 3.5): #28, #35, #141, #185.
  - After the change the party neutrals sit at b* −1 to −6, and before/after sheets (`wb_sheets/`) look cleaner with no overcorrection. `wb_plan.json` holds the values, and `verify.py` now checks `incrementalTemperature` / `incrementalTint` too: 107/107 match.
  - **A write needs `WhiteBalance: "Custom"` in the same call.** `IncrementalTemperature` alone on an As Shot photo reports success but often doesn't stick (2 of 3 test writes were lost).
- **Applied in about 75 Lightroom calls:** the preset copy from the 2026-11-21-22 donor frame, then 70 per-frame groups. `verify.py` on the readback: 107/107 match `claude_settings.json`.
- **Apply mistake, fixed:** the first preset copy used a hand-typed target list, which hit 6 rejected frames and missed 7 kept ones. The 6 were restored by copying the same keys from an untouched frame (a dry run confirms they match it), and the 7 were copied. **Always take target ids from `apply_plan.json`, never retype them.**

### 2026-12-11-12 review (2026-12-12)

They haven't exported yet (2 frames in `Edited/`), so the review reads all 107 frames from the catalog: `theirs_1/2.json`, with `review_catalog.py`, which now compares white balance against mine. **They changed 46 of 107**, and 36 of those changes are white balance.

- **They kept all of my white balance:** the 24 warmed party frames (one got +2 more), the 3 cooled backdrop frames and the 4 tint fixes.
- **They cooled the backdrop, which I had left alone:** 38 of 76 backdrop frames, median −10 (−4 to −19). Their result is that the banner whites read slightly cool and the red carpet less orange.
  - The amount follows the whole-frame mid-tone b* from `measure.py` (r = −0.61) better than my neutral-white measurement (r = −0.49). I had dismissed that number as banner and carpet colour, but that warmth is exactly what they correct.
  - New rule (`style.json` → `rules_club.wb.backdrop`): b_mid > 10 → temperature −(b_mid − 8), down to −20. On the backdrop this back-tests at MAE 3.05 against 4.55 for doing nothing.
  - Some whole runs were left as shot (#64–127: 5 of 29 touched), so check each sitting by eye.
- **White balance is now applied, not only flagged.** `tools/neutral.py` measures neutrals on small renders, and `tools/wb_plan.py` turns those and `measure.py`'s b_mid into a plan. On this job the new rules would have been off by 2.2 units per frame on average, against 2.9 for what I applied and 5.1 for doing nothing. The 2.9 is flattered, because they started from my values.
- **Upright: they added it on 10 backdrop frames leaning 0.5–1.3° and removed it from #80 (1.6°).** This is the second job in a row, so the backdrop threshold drops from 1.4° to 1.2° (`rules_club.geometry.upright_tilt_backdrop`, which `build_final.py` now reads). On these 76 frames that gives 3 wrong adds and 6 misses, against 1 and 10 before. Keystone predicts nothing.
- **Crops:** they zoomed 7 backdrop crops in to about 0.87–0.95 per side, mostly group sittings with a lot of carpet, and added one on #209 and one on the party frame #246. This is by eye, so there is no rule change; the 0.96 default stays.
- **The 2★ personal set got darker shadows:** Shadows −10 to −45 on 5 of the 2★ backdrop portraits (#11, #12, #14, #34, #133). This is a mood choice for that set, not a Club rule.
- **Exposure:** only 4 small tweaks (+0.2 on #37 and #98, +0.1 on #246, −0.1 on #35). The skin-target exposure holds.

### 2026-12-12-13: Club edit by Claude (2026-12-14)

- **All 112 kept frames** (94 1★ and 18 2★, after the cull review) got the Club preset, with exposure from the skin target. On 45 backdrop frames, 28 stay at 0 and the rest get up to +0.95. On 67 party frames, exposure runs −0.2 to +0.95 (median +0.16). Shadows go to +20 on 19 dim frames. Highlights go to −20 on 9 hot frames and to −35 on one.
- **Crops: 77 (69%)** by the README rule on the `geometry.py` proposals (`backdrop.txt`: #1–64, #98–117, #119–153). There were no vetoes.
- **Upright: 11.**
- **Alt look: one frame (#157)**, a tight selfie close-up.
- **No B&W** (no `bw_candidate`).
- **White balance on 19 frames.** This night's party frames read the other way from 2026-12-11-12. Under flash and the venue's warm wood, their near-neutral pixels were warm (b* up to +12), not cool.
  - `wb_plan.py` proposed −10 tint on 54 frames and almost no temperature. Mid-grey a* was ≥ 3.5 on nearly every frame (pink and purple venue light everywhere), so the tint rule could not tell frames apart, and I did not apply it.
  - **Temperature instead** (`wb_plan_v2.json`):
    - 18 frames whose neutrals read above b* +4 were cooled toward b* +2: −4 to −20, median −9. Slightly warm is kept on purpose, so the room still reads as warm.
    - One cool frame was warmed +5.
    - No tint on any frame.
  - The after render puts the highlight neutrals at about b* +1 to +3. The before/after sheet (`wb_sheets/`) shows cleaner whites with the wood still warm.
- **Applied in about 95 Lightroom calls:**
  - The preset copy from the 2026-11-21-22 donor frame to 111 frames.
  - 82 per-frame groups. The 10 multi-frame groups were set once and copied.
  - The alt frame on its own.
  - 19 white balance writes.
- **Check:** `verify.py` on the readback: 112/112 match `claude_settings.json` (tone, crop, Upright, WB). The vignette is on #157 only.
- **Render size:** an export of all 112 kept frames at 600 px is enough for `neutral.py`. Small renders run in the background and can be paused without harm.

### 2026-12-12-13 review (2026-12-14)

Read from the catalog: 45 of 112 frames differ from `claude_settings.json`.

- **Ratings:** they dropped 6 kept frames to 0 after editing: #122, #275, #283, #333, #400 and #427. Those were a solo backdrop portrait, two bottle parade frames, two casual bar frames and one end-of-night dance frame. No frame was added.
- **Backdrop exposure:** they reset my big lifts on the early sittings to 0: #7 +0.95, #9 +0.52, #16 +0.52, #21 +0.62. Those subjects measure skin L* 36–38, so the skin target pushed hard. They trimmed #12 and #26 to +0.2 and kept the +0.3 lifts.
  - **No rule change.** A +0.3 backdrop cap was back-tested and is worse on 2026-11-28-29 and 2026-12-05-06, where they kept lifts of +0.4 to +0.95 on the same kind of frame. No measurement separates the two cases.
- **Party exposure holds:** the median change is +0.00 (mean −0.03), with changes of ±0.1–0.4 in both directions. The two big misses are one close sitting (#271, #273: +0.835 → +0.2 / +0.3).
- **White balance:**
  - They kept 13 of my 18 coolings exactly (−4 to −17).
  - They cut the two −20s to −5 (#181, #271). In both, a person fills ≥ 0.2 of the frame.
  - They softened #186 (−14 → −9), turned #204 warm (−8 → +5) and cooled #78 further (−4 → −14).
  - They added −5 on two warm frames (#211, #273). They warmed five end-of-night frames by +3 to +15 (#218, #369, #427, #430, #453), by eye: neighbours that measure the same were left alone.
  - They added no tint.
- **Rule changes:** `tools/wb_plan.py` now plans the party cooling I did by hand (`rules_club.wb.party`):
  - Neutrals above b* +4 are cooled toward b* +2, by at most −20, and by at most −10 when a person fills ≥ 0.2 of the frame.
  - Cooling applies only when mid-grey a* is ≥ 3.5. They left 7 warm frames with plain amber light uncooled.
  - Tint is skipped when more than 60% of the party frames read purple (`rules_club.wb.tint.skip_if_share`). Here 81% did.
  - Back-test MAE (temperature): 2026-12-12-13 0.81, against 0.99 for what I applied and 1.97 for nothing. On 2026-12-11-12 it is 2.21, against 2.91 and 5.07.
- **Crops and Upright:**
  - They tightened 5 crops on the 2★ backdrop set (#57, #59, #60, #135) and one party frame (#78).
  - They added a crop on #211 and reframed #7.
  - They added Upright on #57 and #85 and removed it from #135 and #227.
  - These were by eye, so there is no rule change.

### 2026-12-13: Ceremony edit by Claude (2026-12-14)

The second graduation party, and the third family event. The Ceremony preset was used, since the style was learned from the first graduation.

- **All 272 selects (2★, after the cull review)** got the toned-down Ceremony base, with exposure from the skin target and `rules.dark_lift`. The median is +0.1 EV and the range is 0 to +0.5 (−0.33 on two of their own). The hall is daylight plus flash, so most frames need little lift. The 25 dark-lifted frames have Highlights and Whites at 0, and the 6 frames with blown windows have Highlights −10 / Whites −45.
- **Their own edits were kept:** the photographer had already set exposure on 5847 (+0.33), 6017 (−0.33) and 6403 (−0.33), and tint +25 on 5817, after the cull review. Those values stay; `build_final.py` carries the exposures, and white balance was never copied.
- **Crops: 138 (51%)**, by the README rule on the `geometry.py` proposals (`backdrop.txt`: #794–924, the arch portraits). There were no vetoes after the crop sheets.
- **Upright: 120.** Frames at 24 mm or wider, or leaning ≥ 1.4°, get it. The arch portraits never do: balloon backdrop, as in the 2026-12-02 review.
- **No B&W.** `propose.py` flagged 5 frames (5796, 5835, 5847, 5949, 5969), but they are flagged for dark skin (L* 31–33) in normal light, not for colour that can't be recovered.
- **White balance on 12 frames**, measured with `neutral.py` on 600 px renders of all 272:
  - Six frames read warm (neutral b* +4.7 to +13.9): the corridor arrivals 5725, 5727 and 5729, plus 5754, the buffet 5863 and 6124. They were cooled toward b* +2: −5 to −14.
  - The last three arch portraits (6655, 6657, 6661) had a strong green cast (neutral a* −8 to −11), probably because the flash missed. A test render calibrated the fix: +30 tint moved a* +9 and b* −6. They got tint +28 to +38 and temperature +4 to +8, which brought a* to about 0.
  - Three hall wides (5773, 5775, 5777) with a mild green cast from the walls and ceiling got tint +8, the graduation's green-wall rule.
  - Frames that read cool (b* down to −22) were left alone. In those frames, the bright neutrals were white and blue clothing in shade, and the frames looked right by eye.
  - The before/after sheet is `wb_sheets/` in the job folder.
- **Applied in about 170 Lightroom calls:**
  - The base was set on one frame and copied to 271.
  - 128 group leaders were set (tone, crop and Upright), then 31 copies within the groups.
  - 6 white balance writes, then 6 more after the tint test.
  - Parallel calls in one message worked: Lightroom queued them.
- **Check:** `verify_catalog.py` reads the catalog read-only (SQLite) instead of 272 metadata dumps. 272/272 match `claude_settings.json`, white balance included.

#### Second pass on the photographer's notes (2026-12-14)

The photographer's notes on the first pass: exposure wasn't uniform (5710 was dark), some frames were green from the ceiling, some needed dehaze, and some were too saturated. All 272 were re-rendered at 600 px and measured. 121 frames were changed; the plan is `pass2_plan.json` in the job folder, and `build_final.py` folds it into `claude_settings.json`.

- **Exposure, 58 frames.** The skin-target exposure left the darker hall and corner frames well below the rest: rendered means went down to 63, against a median of 121. Frames with a mean under 98 were lifted by 60% of the gap to a mean of 110, capped at +0.7 EV and at skin L* 57. Frames with skin above L* 58 on a bright render were pulled down 0.1–0.3. The darkest tenth went from a mean of 92 to 105, while the median stayed the same. 5710 went from +0.26 to +0.96 EV. **Lesson:** the skin target alone doesn't even out a set. Check the rendered mean across the job too, because a frame with a small face in a dark green hall reads fine on skin but looks dark in the set.
- **Green ceiling cast, 26 frames.** The teal ceiling and curtains turn the room's light green (neutral a* down to −8). Any frame whose highlight neutrals read a* ≤ −1 got tint toward a* +1.5: +0.31 a* per tint point, at most +25, plus about 0.4× as much temperature. Where the mid-tones weren't green, only the highlights, it was capped at +12, so green curtains aren't pushed magenta. After the fix, only one frame reads below −1 (5862, at −1.1). **Lesson:** in a green or teal room, check neutral a* on every frame, not only frames with a cast you can see.
- **Dehaze, 21 frames.** Frames with a lifted black point (2nd percentile above 26) and a flat 5–95% range (below 190) got Dehaze 10, or 15 when the black point was above 35. Bright white-dominated frames were left out (the cake, the place setting).
- **Saturation, 62 frames.** The royal-blue dress code and balloons pushed the Ceremony base's Vibrance 25 too far. Frames with a mean saturation above 0.5, and the scenes whose median is above 0.5 (the arch portraits, the tables), got Vibrance 16 and Blue saturation −10. Frames at 0.56 or more got Vibrance 10, Saturation −4 and Blue −15. The top tenth went from 0.54 to 0.48, and none are above 0.52 now. **Lesson:** when a dress code is one strong colour, take it down in HSL for that colour rather than in global vibrance.
- **Kept as theirs:** 5869's crop (re-cropped by hand between the passes), plus the earlier exposures and 5817's tint.
- **Check:** `verify_catalog.py` shows 272/272 match except 5869's crop, which is theirs.

#### 2026-12-13 review (2026-12-14)

They went over the whole job after my second pass, and changed 233 of 272 frames (903 history steps). They said this wasn't their best shoot or edit, so the lessons go into `style.json` v9 as starting points to confirm on the next Ceremony job, and the bigger habits stay notes. Read from the catalog (read-only SQLite) with `jobs/2026-12-13/review_catalog.py`. Its parser reads top-level keys only, since masks nest the same names, and handles exponents (`7.7e-05`).

- **Exposure:** they changed 148 frames.
  - On the 31 hall and party frames I lifted in pass 2, they kept a median 78% of the lift: 5710 is +0.96 mine, +0.46 theirs. On the 14 arch portraits they took the lift back (10% kept). The dark mean there is the blue clothes and balloons, not the light. **v9 `set_check`:** lift 0.45 of the gap, at most +0.6, never on backdrop frames.
  - Other frames moved both ways by about 0.1 (60 up, 48 down).
- **Green tint:** my a* ≤ −1 threshold matched them exactly. They tinted all 26 frames below it and only a few above, mostly +5 to +10 by eye. They cut my biggest tints (+25 down to about +15). Their median is +10 at a* −3 to −1 and +18.5 below −3. **v9:** about 3.2 tint per a*, capped at 20.
- **White balance cooling:** they softened my strong coolings on close-people frames (−14 to −5 or 0, −10 to −5), as in the 2026-12-12-13 Club review. **v9:** cap cooling at −5 when people fill the frame.
- **Saturation:** they kept my cuts on 42 of 62. On the arch portraits they settled on Vibrance 15, Saturation 5 (the base) and Blue −15. **v9:** take the dress-code colour down in HSL rather than pushing Saturation negative. They pushed a few close-ups back up by eye.
- **Dehaze:** they kept 20 of my 21 and added 5 more.
- **Upright on arch portraits:** they added it on 22 of 48, mostly the frames leaning 1.5° to 4° (handheld). **v9 `upright_tilt_backdrop` 1.5:** agreement went from 0.54 to 0.75 here, and 2026-12-02 is unchanged at 0.86. This replaces "never on the arch" from the 2026-12-02 review. The rule sits behind `FROM_V9` in this job's `build_final.py`; set it to True in the next job's copy. Away from the arch they removed Upright on 5 frames and added it on 11.
- **Crops (notes only):** they cropped tighter on 104 frames (median area kept 0.92 down to 0.82) and added crops on 51 frames I left full. They trimmed dead wall, light stands and ceiling around the people. I kept 80 of my 138 unchanged. They said the shooting wasn't their best, so this probably makes up for loose framing rather than showing a new taste. Watch it on the next job.
- **Also by hand (notes only):**
  - Highlights −30 to −47 on 35 frames with bright windows or backdrop.
  - Contrast +5 to +29 on 19 frames.
  - Shadows +10 to +30 on 14 frames.
  - Gradients and brushes on 16 hall frames, for ceiling and window exposure.
  - 5 generative spot removals.
  - One lens-profile fix.
- **Ratings:** they dropped 13 selects to 1★ after editing (5712, 5747, 5779, 5997, 6018, 6032, 6083, 6119, 6132, 6143, 6215, 6327, 6436). Edited frames are judged harder than cull thumbnails.

### 2026-12-18-19: Club edit by Claude (2026-12-19)

- **All 103 kept frames** (all 1★, after the cull review) got the Club preset, with exposure from the skin target.
  - On 31 backdrop frames, 23 stay at 0 and the rest go up to +0.82. The headliner's close vertical sitting (#78–80) is synced to its median, +0.34, so the three frames read alike.
  - On 72 party frames, exposure runs −0.2 to +0.95 (median 0).
  - Shadows go to +20 on 7 dim frames. Highlights go to −20 on 7 hot frames and to −35 on 3.
- **Crops: 58 (56%)** by the README rule on the `geometry.py` proposals (`backdrop.txt`: #4–21, #30–35, #41–80, #89–90, #126–128, #221–228). There were no vetoes.
- **Upright: 12.**
- **Alt look: one frame (#83)**, a wide-angle face close-up.
- **No B&W.** `propose.py` flagged #95 as a `bw_candidate`, but it has skin in normal light, so it stays colour (B&W only as a rescue).
- **White balance on 23 frames**, from `wb_plan.py` on 600 px renders of all 103:
  - Blue screen light and white walls made most of them read cool, so 15 frames were warmed by +4 to +14.
  - Two frames on the purple-lit floor were cooled by −6 to −10.
  - The purple-light tint (−10) went on 8 frames. Here it picked frames out: well under the 60% share at which the rule skips.
  - The night car sitting outside under street lamps (#246, #250) was planned −10/−10 and 0/0. Both got the mean, −5/−5, because they are one scene.
- **Set check on the renders.** The Ceremony set check from 2026-12-13 flags 25 party frames as dark (mean under 98, the set median is 115) and 39 frames as flat. By eye, neither list holds up on a club night:
  - The dark frames are flash-lit people against a dark room or night street, at the skin target. They were left alone.
  - Most of the flat frames are backdrop portraits, where the white banner lifts the black point. They were left alone.
  - Dehaze went only on the two frames that really are hazy: #308, hookah smoke (15), and #101, washed out by light flare (10).
  - Three frames read above 0.5 saturation: an orange car, a red-striped wall, and a green dress. They were left at the base.
  - **Lesson:** keep the mean-lift and flatness checks for Ceremony jobs. On Club jobs, look for smoke or flare haze and for scenes that need syncing.
- **Applied in about 85 Lightroom calls:**
  - The base was set on one frame and copied to 101.
  - 55 group leaders were set, then 12 in-group copies.
  - The alt frame was set on its own.
  - 22 white balance writes, then 4 set-check fixes.
- **Check:** `verify_catalog.py` reads the catalog read-only: 103/103 frames match `claude_settings.json`, white balance included.
  - It now skips point curves, which are stored as a table.
  - It now knows the default split points (25/50/75). Lightroom leaves those out of the settings text.

### 2026-12-18-19 review (2026-12-19)

Read from the catalog with `jobs/2026-12-18-19/review_catalog.py` (the 2026-12-13 script, with ratings on the club scale): 30 of 103 frames differ. No rule change yet. These are notes, to check on the next club job.

- **Ratings:** they dropped one frame, #3 (an off-centre early backdrop portrait). None were added.
- **Exposure, 25 frames** (median −0.1):
  - **Night street sitting (#246, #250):** +0.71 cut to about +0.2. The `dark_add` (+0.5 below an original mean of 60) fired on an outdoor night street, where dark is the look. On the indoor jobs it was kept on 13 of 16. Watch whether `dark_add` should skip outdoor night frames.
  - **Ambient lifts of +0.24 to +0.37:** they trimmed 5 of 10 by about 0.1. This is the same −0.1 trend as the 2026-11-14-15 review, and it is again 50/50, so the target stays.
  - **`bright_hot_exposure` −0.2:** they kept it on 3 of 6 (skin 11 or more L* over target) and took it back to 0 or −0.1 on 3 (skin 8.2–9.4 over). Raising `bright_hot_over_L` from 8 to about 10 would fit this job. It needs a back-test on 2026-11-22-23, where the rule came from, before it changes.
  - **Bright flash party frames:** they pulled 4 of 16 with skin ≥ 54 down by 0.2–0.4 (#87, #97, #163, #211). No measurement separates them from the 12 they left.
  - **Backdrop:** small lifts of +0.1 to +0.3 on 5 of 31, the opposite of 2026-12-12-13.
  - **Banter frame #95:** +0.95 cut to +0.1, and cropped. Weighed lightly.
- **White balance:** they kept 21 of my 23. They re-applied the preset on #246, which cleared its −5/−5. They warmed one backdrop frame (+7) and the red-wall bar couple (#124: +6 temperature, +11 tint). The set check's −5/−5 sync on #250 stayed.
- **Upright:** added on 3 frames (#10, #67, #142) and removed on 1 (#211).
- **Crops:** 4 changed. On the band frame #23 they took the crop off and added a gradient on the ceiling. They shifted the crop on #101 and #246, and cropped #95.
- **Set check:** both Dehaze frames and the matte close-up were kept, and none of the dark party frames I left alone were lifted. This supports skipping the Ceremony lift on club nights.

### 2026-12-19-20: Club edit by Claude (2026-12-20)

- **All 204 kept frames** (198 1★ + 6 2★, after the cull review) got the Club preset, with exposure from the skin target.
  - Backdrop: 105 frames in three sessions (opening, an orange-lit one after midnight, and a late one 03:27–04:08; `backdrop.txt`). 56 stay at 0 and the rest go up to +0.51. The headliner's own portraits (7857–7861) already share +0.21.
  - Party: 99 frames, −0.2 to +0.95 (median +0.21). Shadows go to +20 on 25 dim frames. Highlights go to −35 on one hot frame and −20 on one.
- **Crops: 119 (58%)** from the `geometry.py` proposals by the README rule, with no vetoes. The photographer had already cropped 8277 tightly before the edit, so `build_final.py` keeps their crop (`HAND_CROP`).
- **Upright: 47**, almost all backdrop frames leaning 1.5° or more.
- **Alt look: one frame**, the close face portrait 8168 (one of their 2★).
- **No B&W.** `bw_candidate` fired on 7932, 8014 and 8080, but all three have skin in normal light, so they stay colour (rescue rule).
- **White balance on 84 frames** from `wb_plan.py` on 600 px renders:
  - 47 backdrop frames cooled. The orange-lit session and the late session read b_mid +20 to +34, so many hit the −20 cap. The late session still reads a little warm at −20.
  - 27 party frames cooled (−4 to −14; −10 where a person fills the frame) and 10 warmed (+4 to +8), mostly booth frames under blue light.
  - No tint: 62% of party frames read purple, over the 60% skip share.
  - `wb_plan.py` now falls back to the mid-grey reading when a render has no bright neutrals (three late backdrop frames, 8322, 8327 and 8331). Before, it crashed.
- **Set check on the renders:** the median mean is 115. The darkest renders (8263 and 8147, mean 63) are flash-lit people against a dark room, so they were left alone, as the 2026-12-18-19 lesson says for club nights. The only "flat" frames are backdrop portraits (8041, 8042, 8337). There is no smoke or flare haze, so no Dehaze.
- **Applied in about 230 Lightroom calls:**
  - The base was set on one frame and copied to 202.
  - 128 group leaders were set, then 18 in-group copies.
  - The alt frame was set on its own.
  - 84 white balance writes.
- **Check:** `verify_catalog.py`: 204/204 match `claude_settings.json`, white balance included.

### 2026-12-19-20 review (2026-12-20)

Read from the catalog with `jobs/2026-12-19-20/review_catalog.py`: 70 of 204 frames differ. The photographer pointed out that I wasn't using tint, which the patched connector can write. That is the main change: **style.json v10 adds two-way tint** to `wb_plan.py`.

- **Tint, 32 frames (−31 to +37).** My planner skipped tint, because 62% of party frames read purple under the old −10 cue. They used it both ways:
  - **Green → magenta:** +10 to +23 on the late backdrop session (warm light that reads yellow-green), +37 on the face-painting close-up by the hedge (8211), +29 on the throne by the hedge (8250), and +35 on a parade frame. On the late session, they tinted the near-neutral frames too (+4 to +12), so it was a scene call.
  - **Magenta pulls:** −6 to −31 on the 8020–8031 garden run, the 8069–8097 tables and the orange-lit second backdrop. They left just as many frames reading a* +7 to +9 alone, so only the two strongest frames (a* ≥ 10: 8023, 8028) separate.
  - **Left alone:** frames where only the mid greys read green (the corridor) and cyan frames (the opening backdrop at b* −16, the street).
  - **Rule (`rules_club.wb.tint.green` / `.magenta`):** neutral a* is the mean of the whites and the mid greys, read only when a render has 1000 or more bright neutral pixels.
    - Yellow-green: both readings at a* ≤ −2 and mid b* > 0 → +7 per a*, at most +30.
    - Strong magenta: a* ≥ 10 → −4 per a* above 7, at most −30.
    - It runs on backdrop and party frames, and the purple −10 rule still runs underneath (the stronger pull wins).
  - **Back-test (tint MAE against their final tint):** 2026-12-11-12 0.00, 2026-12-12-13 0.00 and 2026-12-18-19 0.25, all the same as the old rule; this job 2.18 → 1.50; all four 0.90 → 0.63. A looser b* guard (−4) also fired on cyan frames of the older jobs that they left alone.
- **Temperature, 18 frames.** On the orange-lit second backdrop they cooled further than the b_mid rule: −16 to −24 where I had −8 to −17 (8036, 8039, 8045, 8114), plus −37 on the late frame 8327. The backdrop cap of −20 may be too tight on orange-lit sessions. Watch for it on the next job before widening it. Small party changes went both ways (+4 to +7 on the band and two late frames, −12 to −18 on three).
- **Exposure, 27 frames:**
  - **Ambient lifts:** they trimmed 5 of my 23 lifts of +0.5 or more, by 0.1 to 0.4, and raised one (7941). That matches the −0.1 trend of past reviews, and the rest held, so the target stays.
  - **Backdrop:** small lifts (+0.1 to +0.3) on 13 of 105, mostly the late session after its cooling and tint. Bright backdrop frames (skin L 60 or more) were not pulled down.
- **Crops:** they loosened 12 of my 80 backdrop crops, usually taking the top trim off so the banner logo stays (8041, 8042, 8058, 8118, 8203). They added crops on 4 party frames I left full and adjusted about 10 others.
- **Upright:** added on 6 (four party frames, 8193, 8334). None removed.
- **Other:**
  - Hue shifts on orange/yellow (−12 to −19) on the two band frames under stage light.
  - Red hue +6 on 8069.
  - Calibration red saturation +27 on 8327.
  - A gradient mask on 7934.
- **Ratings:** they dropped 7 frames after the edit (7812, 7978, 8069, 8096, 8147, 8178, 8337) and added 8148, which they edited themselves.

### 2026-12-26-27: Club edit by Claude (2026-12-27)

- **All 112 kept frames** (all 1★, from the ratings in the catalog: the photographer had dropped two and added one since the cull) got the Club preset. Exposure comes from the skin target, now rounded to 0.05 steps, with anything under 0.1 EV set to 0.
- **Scenes synced by hand where a threshold split them:** `dark_add` (mean under 60) put one table sitting at +0.71, 0, 0, +0.93 and +0.5. Set to +0.35 to +0.75 by skin. The band and the late backdrop sitting were synced too.
- **Crops: 66**, two of them by eye (`HAND_CROP`: a person cut off at the edge, a figure cut off at the top). One veto, where the crop cut into an outstretched arm.
- **Upright: 5.** It was planned on a sixth, a portrait leaning 4° (9007), where Upright Auto left white corners. **Lesson:** after Upright, check the render's corners for pure white.
- **White balance on 65 frames.** The late-night flash neutrals read cool, so most were warmed (+4 to +14), 11 got tint −10 and one got tint +10.
  - The per-frame plan jumped by up to 10 points between neighbours, so `wb_sync.py` in the job folder gives each scene one value.
  - Two cues misled the planner: a clipped lamp reads as neutral white (b* 0) and hides a cool cast, and a lilac shirt reads as purple light.
  - The backdrop sessions stay uncorrected: the banner reads b* −14, and cool backdrops were left alone on the last job.
- **Dehaze** on two frames with lamp flare (8854 at 10, 8974 at 12). No B&W and no alt look.
- **Check:** `verify_catalog.py`: 112/112 match, white balance included, and no rejected frame was edited.

### 2026-12-26-27 review (2026-12-28)

Read from the catalog with `jobs/2026-12-26-27/review_catalog.py`: 50 of 112 frames differ. Ratings were left out of this review at the photographer's request. **style.json v11** adds notes and two look lists in `wb_plan.py`. No automatic number changed, because no candidate rule held up on the older jobs.

- **What worked: setting scenes by eye.** On the 12 frames where I overrode the exposure rule, I was 0.08 EV from their finals and the rule was 0.27. Temperature was 0.71 off with one value per scene, 1.78 with the per-frame plan and 3.96 doing nothing. They started from my values, which flatters mine. Syncing the plan by scene is now a standing step.
- **White balance, 12 frames** (51 of my 57 party warmings kept):
  - **Table sitting under amber strip lights (8942–8950):** my +12 cut to +2 on four frames and +7 on one. The flash-lit greys read blue, but warming turns the ceiling and skin orange. Amber share, skin b* and b_mid don't separate these from the frames that kept +11 to +14, so the planner lists strong warmings to check.
  - **Blue backdrop frames:** they warmed all five with b_mid under −5 (+5 to +10), where I had left them. On older jobs, 24 such frames were left alone, so this is also a list to check, not a rule.
- **Exposure, 26 frames, all small.**
  - Late backdrop with dark faces: +0.65 cut to +0.45–0.55 on three of four, with a weak gradient (−0.04 to −0.20 EV) on the banner of all four. 8730 went from +0.40 to +0.12.
  - Booth frames with the dancers: +0.2 to +0.3 on three of six.
  - Late table: three frames from the 0.95 cap to 1.05. A higher cap back-tests worse, so it stays.
- **Upright: added on 14, removed on none.** Thirteen are backdrop portraits, ten of them in a run (8736–8776) with tilts from 0.02° to 1.13°. Later portraits with the same tilt were left. 1.2° is still the best threshold over seven jobs (53 errors on 462 frames).
- **Crops, 19 frames:** 11 slid at the same size, 10 of them back from the edge they were pinned to. Six were added on frames I left full, one was tightened and one removed. A limit on pinning back-tested worse at every setting: 321 of 324 pinned crops were kept on the six older jobs. Watch it on the next job.
- **Kept as they were:** all the tints, both Dehaze frames, 9007 without Upright and 8918 without a crop.

### 2026-12-31-01: Club edit by Claude (2027-01-01)

- **All 81 kept JPEGs** got the Club preset. The 4 fireworks NEFs and the composite got their own light edit instead (Highlights -40 to -70 to hold the lit tents, Vibrance +18 to +25, exposure -0.2 to +0.8).
- **Exposure from faces, not the skin mask.** Sandy ground and stone walls counted as skin in the wide outdoor frames, so the rule read them as bright enough. I measured brightness inside the face boxes (`facelum.py` in the job folder) and set one exposure per scene by eye: 0 to +0.65, +0.85 on three dark portraits, -0.15 on one bright flash frame. **Lesson:** use face boxes outdoors.
- **White balance on 34 frames, synced by scene:** the whole tent-wall sitting +6 (a cool tube light), two crowd frames and the 9671-9672 moment +6, arms-up stage scene and two decks frames +4, a blue selfie +8, and the cyan opening stage frame +6 with tint +8.
- **Crops: 34.** Three by eye, to remove people cut off at the edge (9571, 9648, 9653). Four proposals vetoed: two cut into the MC, one into the headliner, one into the fireworks.
- **Upright: 1** (9682). Off for the tent-wall portraits, where the converging tent and wall fool the tilt measure.
- **Dehaze 10** on four frames with lamp flare. No B&W and no alt look.
- **Check:** `verify_catalog.py`: 81/81 match, white balance included, and the 5 fireworks files match too.

### 2026-12-31-01 review (2027-01-01)

Read from the catalog with `jobs/2026-12-31-01/review_catalog.py`, after the photographer's export: **4 of 81 JPEGs differ**, the fewest so far. All white balance, tint, Dehaze and Upright settings were kept. **style.json v12** adds a `fireworks` look and notes; no automatic number changed.

- **Exposure from face boxes worked outdoors.** They changed 2 of 81 (9681 +0.85 to +1.19, 9692 0 to -0.06). On the 2026-12-31-01 frames with faces I was 0.006 EV from their finals and the rule 0.095. They started from my values, which flatters mine. As a formula on every frame it back-tests worse on 2026-12-19-20 (0.15 against 0.02), the only other job whose originals are still on disk, so `tools/facelum.py` is a check for outdoor sets and not a new rule.
- **The late wall portraits (9681-9692) hold every change.** The two darkest got Shadows +20 to +40 and Highlights +5 to about -23. Three crops were tightened to trim dark sky, cables and furniture. Ten earlier frames lifted by 0.9 EV or more kept Shadows at 0 or 20, so this is a note.
- **Fireworks: my edit was too flat.** They pushed the ends apart: Blacks to -44 and -72, Whites to +22 and +40. On the long exposure they added a gradient that darkens and desaturates the crowd. 9534 was kept as it was.
- **The composite** was taken much further: Whites +82, Blacks -65, Texture +30, Dehaze +13, warm and magenta, and three gradients, one of them nearly removing the colour.
