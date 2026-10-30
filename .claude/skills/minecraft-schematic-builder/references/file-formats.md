# File formats: Sponge v2 `.schem` and vanilla `.nbt`

Part of the `minecraft-schematic-builder` skill. Read before touching `schemgen.py`, `verify.py` or
`schem2nbt.py`.

## Sponge v2 .schem format facts (verified against WorldEdit 7.2.15 bytecode)

- gzip'd NBT, root compound named `Schematic`.
- `Version` Int 2, `DataVersion` Int (`1.20.1` = 3465, `1.19` = 3105, `1.20.1` target for C&B),
  `Width`/`Height`/`Length` **Short**, `Offset` **IntArray of exactly 3** ints,
  `PaletteMax` Int (must equal palette size), `Palette` compound `state -> index`,
  `BlockData` ByteArray indexed **y → z → x** (y fastest).
- `BlockData` in v2 is a **varint** stream (7-bit groups, LSB first, continuation bit),
  not bit-packed (that is v3). Every cell must be emitted — short data throws.
- `Metadata` is optional but `WEOffsetX/Y/Z` inside it must be **Int** tags if present;
  as strings WorldEdit throws "WEOffsetX tag is not of tag type IntTag" and the paste never happens.
- Include `minecraft:air` in the palette (index 0) so pastes clear the volume; tell the
  player about `//paste -a` when that is not wanted.

## Vanilla structure .nbt facts (verified against the game's own files)

Create's schematicannon reads **`.nbt` only**, and Litematica loads vanilla structure files too
(converting internally), so one `.nbt` covers survival on both. Verified against four files the
game itself wrote (`schematics/ab_library.nbt`, `room.nbt`, `tmp_dinner_room.nbt`, and the vanilla
generated `kubejs/data/cabin/structures/log_cabin.nbt`):

- gzip'd NBT, root tag name `''`, keys `DataVersion`, `size`, `palette`, `blocks`, `entities`.
- `size` is a **List of Int** in x, y, z order — not the Shorts the Sponge format uses.
- `palette` is a List of Compound `{Name: String, Properties: {k: String}}`, and `Properties` is
  **omitted entirely** when the block has no properties. WorldEdit's one-string states
  (`minecraft:oak_stairs[facing=east,half=bottom]`) must be split apart — `schemgen.split_state()`
  does it.
- `blocks` is a List of `{pos: List&lt;Int&gt;[x,y,z], state: Int}`, plus an optional `nbt` compound for
  block-entity data.
- **There is no offset field.** The paste-anchoring model in `SKILL.md` applies to `.schem` only; a `.nbt`
  is a bare region whose (0,0,0) corner is its origin, and Create/Litematica decide placement.
- An empty list must declare element type **0**, not 10 — all four reference files write
  `entities` as elem_type 0, len 0. `schemgen.t_list_compound` handles this.
- **Sparse by default, and that is what the game does**: the game's own saves list only non-air
  blocks (425 of them for the library, zero air entries), so the schematicannon places blocks on
  top of existing terrain instead of clearing the volume. `schem2nbt.py --air` writes the full box
  when the paste *should* clear. `schemgen.save_structure(..., include_air=True)` does the same.
- Block-entity payloads (chest inventories, sign text) are not carried: the `.schem` does not hold
  them and the `Build` model cannot express them. The game fills in defaults on paste, so this is
  only a loss if the build's value was inside a container.

**Ground truth for this converter**: converting `ab_library.schem` reproduces the game's own
`ab_library.nbt` of the same build exactly — all 425 blocks and every block state identical, at a
1-column region offset (the in-game save selection was 21 wide, the schematic region 23). When
changing the exporter, re-run that comparison; a mismatch in *content* means the writer regressed,
while a region-margin difference is the player's selection, not a bug.
