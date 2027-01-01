# lightroom-cull-edit

An AI-assisted culling and editing pipeline for **Adobe Lightroom Classic** event shoots, driven by Claude through a Lightroom Classic MCP connector.

Claude culls a shoot to star ratings, edits the selects in the photographer's style, and then **learns from the photographer's corrections** after every job. The scripts here do the measuring, grouping, scoring and diffing; Claude makes the by-eye calls from contact sheets and writes settings back to the catalog.

## What's inside

| Folder | What it does |
|---|---|
| [`cull/`](cull/README.md) | Rates every frame 0 / 1 / 2 stars: burst grouping, sharpness and exposure, face quality and blink detection (macOS Vision), a per-set winner score, and a review loop that compares Claude's ratings with the photographer's. |
| [`edit/`](edit/README.md) | Proposes Develop settings per photo from a learned style (`style.json`): a base preset per client, skin-brightness exposure targets, scene-consistent syncing, 3:2 crops from people detection, Upright flags, an alternate matte look and a B&W rescue recipe. A review loop diffs the photographer's final edits against Claude's. |
| [`mcp/`](mcp/README.md) | Local patch for the Lightroom Classic MCP connector so it can set white balance on JPEGs (`IncrementalTemperature` / `IncrementalTint`). Re-run after every connector update. |
| [`photoshop/`](photoshop/README.md) | Scripted Photoshop retouching for single photos: covers a paper roll, cleans white walls and floors, and makes small subject adjustments on the real backdrop, with per-photo settings files. |

Each folder's README documents the pipeline step by step and keeps a running log of what each review taught. The numbers in those logs come from real shoots and show how the rules were tuned.

## Requirements

- macOS (the face and people detectors use the Vision framework through `swift`)
- Python 3.10+ with `numpy` and `Pillow` (`pip install -r requirements.txt`)
- Adobe Lightroom Classic, plus a Lightroom Classic MCP connector so Claude can read photo metadata and previews and write Develop settings and ratings
- Claude (for example Claude Code) to run the steps that need judgement

## How a job runs

1. **Cull.** Export the folder's photo list, run `cull/tools/analyze.py`, `group.py` and `sheets.py`, label the sets from the contact sheets, run `faces.swift` and `facesharp.py`, then `resolve_v2.py <job>` to rate every frame. Write the ratings to Lightroom.
2. **Review the cull.** After the photographer adjusts the ratings, export them and run `cull/compare.py` and the `eval_*` scripts. Update the rules.
3. **Edit.** Run `edit/tools/measure.py` and `propose.py --preset NAME` on the selects, check each scene by eye, write overrides, then `finalize.py` and apply the settings.
4. **Review the edit.** After export, run `extract_xmp.py` and `review.py`, then update `style.json` and back-test with `backtest.py`.

Per-shoot data lives in `cull/jobs/<job>/` and `edit/jobs/<job>/`. Those folders hold client photos, face data and catalog exports, so they are git-ignored and never published.

## Adapting it to your own style

`edit/style.json` ships with two example presets, `Ceremony` and `Club`, learned from one photographer's work. Replace the preset values with your own base presets, run a few jobs, and let the review loop retune the rules. The cull's selection rules in `cull/README.md` are written for weddings, family events and club nights; edit them for your genre.

## License

[MIT](LICENSE)
