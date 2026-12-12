#!/usr/bin/env python3
"""Patch the installed Lightroom Classic MCP connector so it can set white
balance on JPEG (and other non-raw) photos.

Lightroom stores white balance for non-raw files as IncrementalTemperature and
IncrementalTint (-100..100). The connector only allowlists Temperature and Tint,
which Lightroom saves but ignores when rendering a JPEG. This script adds the
two incremental keys to the connector's allowlists:

  * the MCP server (Claude extension):  server/dist/tool-contracts.js
  * the Lightroom plug-in (Lua):         HandlerDevelop.lua, HandlerMetadata.lua

Re-run it after every connector update. It is idempotent, it skips any copy
that already supports the keys upstream, and it refuses to touch a file whose
code no longer matches what it expects.

    python3 mcp/patch_lightroom_mcp.py           # apply
    python3 mcp/patch_lightroom_mcp.py --check   # report only

After patching, restart the connector (toggle it off and on in Claude's
Extensions settings, or restart Claude) and restart Lightroom Classic.
"""
import argparse
import sys
from pathlib import Path

MARK = "local patch: jpeg-white-balance"
HOME = Path.home()
EXT_ROOT = HOME / "Library/Application Support/Claude/Claude Extensions"
MODULES = HOME / "Library/Application Support/Adobe/Lightroom/Modules"


def extension_dirs():
    if not EXT_ROOT.is_dir():
        return []
    return sorted(p for p in EXT_ROOT.iterdir() if "lightroom-mcp" in p.name)


def plugin_dirs():
    dirs = [MODULES / "LightroomMCP.lrplugin"]
    dirs += [e / "LightroomMCP.lrplugin" for e in extension_dirs()]
    return [d for d in dirs if d.is_dir()]


# Each edit: (file, anchor, replacement). The anchor must occur exactly once.
SERVER_EDITS = [
    (
        "server/dist/tool-contracts.js",
        '    "Tint",\n    "Exposure2012",',
        '    "Tint",\n'
        f'    // {MARK}\n'
        '    "IncrementalTemperature",\n'
        '    "IncrementalTint",\n'
        '    "Exposure2012",',
    ),
]

PLUGIN_EDITS = [
    (
        "HandlerDevelop.lua",
        '    "Tint",\n    "Exposure2012",',
        '    "Tint",\n'
        f'    -- {MARK}\n'
        '    "IncrementalTemperature",\n'
        '    "IncrementalTint",\n'
        '    "Exposure2012",',
    ),
    (
        "HandlerDevelop.lua",
        'addRange(-150, 150, "Tint")\n',
        'addRange(-150, 150, "Tint")\n'
        f'-- {MARK}\n'
        'addRange(-100, 100, "IncrementalTemperature IncrementalTint")\n',
    ),
    (
        # match_photo_style must keep skipping white balance, as it does for
        # Temperature and Tint.
        "HandlerDevelop.lua",
        "and key ~= 'WhiteBalance' and key ~= 'Temperature' and key ~= 'Tint'\n",
        "and key ~= 'WhiteBalance' and key ~= 'Temperature' and key ~= 'Tint'\n"
        f"        -- {MARK}\n"
        "        and key ~= 'IncrementalTemperature' and key ~= 'IncrementalTint'\n",
    ),
    (
        # get_photo_metadata reads the values back.
        "HandlerMetadata.lua",
        "            tint = developSettings.Tint,\n",
        "            tint = developSettings.Tint,\n"
        f"            -- {MARK}\n"
        "            incrementalTemperature = developSettings.IncrementalTemperature,\n"
        "            incrementalTint = developSettings.IncrementalTint,\n",
    ),
]


def patch_tree(root, edits, check):
    """Return 'patched', 'already', 'upstream' or raise on a mismatch."""
    texts = {}
    for rel, _, _ in edits:
        path = root / rel
        if rel not in texts:
            if not path.is_file():
                raise RuntimeError(f"missing {path}")
            texts[rel] = path.read_text(encoding="utf-8")

    if any(MARK in t for t in texts.values()):
        return "already"
    first = texts[edits[0][0]]
    if '"IncrementalTemperature"' in first:
        return "upstream"

    new = dict(texts)
    for rel, anchor, repl in edits:
        count = new[rel].count(anchor)
        if count != 1:
            raise RuntimeError(
                f"{root / rel}: expected the anchor once, found {count}. "
                "The connector's code changed; update this script.")
        new[rel] = new[rel].replace(anchor, repl)

    if not check:
        for rel, text in new.items():
            if text != texts[rel]:
                (root / rel).write_text(text, encoding="utf-8")
    return "would patch" if check else "patched"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="report only")
    args = ap.parse_args()

    targets = [(e, SERVER_EDITS, "server") for e in extension_dirs()]
    targets += [(p, PLUGIN_EDITS, "plugin") for p in plugin_dirs()]
    if not targets:
        print("No Lightroom MCP extension or plug-in found.")
        return 1

    failed = False
    changed = False
    for root, edits, kind in targets:
        try:
            status = patch_tree(root, edits, args.check)
        except RuntimeError as err:
            status = f"FAILED: {err}"
            failed = True
        changed |= status == "patched"
        print(f"{kind:6}  {status:12}  {root}")

    if changed:
        print("\nRestart the connector in Claude and restart Lightroom Classic.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
