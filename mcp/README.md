# mcp/

Local patches for the Lightroom Classic MCP connector
([Automaat/lightroom-mcp](https://github.com/Automaat/lightroom-mcp)).

## JPEG white balance (`patch_lightroom_mcp.py`)

Lightroom keeps white balance for JPEG and other non-raw files in
`IncrementalTemperature` and `IncrementalTint` (-100 to 100). The connector only
allowlists `Temperature` and `Tint`. On a JPEG, Lightroom saves those values but
ignores them when it renders the photo, so the connector can't change a JPEG's
white balance.

The script adds the two incremental keys to the connector's allowlists:

| Where | File | Change |
|---|---|---|
| MCP server (Claude extension) | `server/dist/tool-contracts.js` | the keys become valid for `set_develop_settings`, `copy_develop_settings` and `create_develop_preset` |
| Lightroom plug-in | `HandlerDevelop.lua` | allowlist, range -100 to 100, and `match_photo_style` keeps skipping white balance |
| Lightroom plug-in | `HandlerMetadata.lua` | `get_photo_metadata` reads back `incrementalTemperature` and `incrementalTint` |

It patches the plug-in in Lightroom's `Modules` folder and the copy bundled
inside the extension.

```bash
python3 mcp/patch_lightroom_mcp.py --check   # report only
python3 mcp/patch_lightroom_mcp.py           # apply
```

Each file reports one of these statuses:

- `patched`: the script just changed it.
- `already`: it was patched before.
- `upstream`: the connector now supports the keys itself, so it needs no patch.
- `FAILED`: the connector's code changed and the script needs new anchors. A failed copy is left unchanged.

After patching, turn the connector off and on in Claude's Extensions settings
(or restart Claude), then restart Lightroom Classic.

### After a connector update

1. Install the new `.mcpb` in Claude.
2. Replace `Modules/LightroomMCP.lrplugin` with the plug-in from the new
   release. The extension only installs its plug-in when none is present, so it
   never updates an old one. Keep the backup outside `Modules`, or Lightroom
   loads both copies.
3. Run `python3 mcp/patch_lightroom_mcp.py`, then restart the connector and
   Lightroom.

### Writing white balance

Send `WhiteBalance: "Custom"` in the same `set_develop_settings` call as the
incremental keys, for example
`{"WhiteBalance": "Custom", "IncrementalTemperature": 8, "IncrementalTint": 0}`.
On a photo that is still As Shot, a call with only `IncrementalTemperature`
reports success, but the value often isn't saved. To undo, send
`WhiteBalance: "As Shot"` with both keys at 0.

