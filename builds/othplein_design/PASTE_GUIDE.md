# Othplein fit-out — how to paste it

1,501 furniture blocks in 8 buildings. Every block was drawn into a cell that was empty, so nothing existing is overwritten. Files are in `config/worldedit/schematics/` (`.schem`, WorldEdit) and `schematics/` (`.nbt`, Create cannon / Litematica).

Anchors were checked against the frozen snapshot (game running); collisions with existing world blocks: 0.

## The one-line recipe

In the world **Above and Beyond**, with cheats on (Esc → Open to LAN → Allow Cheats):

```
/tp @s <anchor x> <anchor y> <anchor z>      # the row of your building below
//schem load othplein_<building>
//paste -a
```

`-a` is not optional: the file's box contains street, sky and neighbouring rooms, and a plain `//paste` would clear all of it. With `-a` only the furniture is placed.

One anchor = one exact fit. Every block lands on its designed world coordinate — no nudging.

## Per building

| building | file | blocks | anchor: stand with your feet here | box (x, y, z) | size |
| --- | --- | --- | --- | --- | --- |
| State building (stone_crushed) | `othplein_state` | 261 | `/tp @s -117 79 291` | -119..-98, 79..121, 289..302 | 22×43×14 |
| Tech building (white concrete) | `othplein_tech` | 141 | `/tp @s -125 63 267` | -125..-106, 63..119, 265..278 | 20×57×14 |
| Military / army block (deepslate) | `othplein_army` | 210 | `/tp @s -189 63 347` | -191..-153, 63..125, 328..367 | 39×63×40 |
| Prismarine Station | `othplein_station` | 308 | `/tp @s -149 71 323` | -152..-130, 71..125, 313..358 | 23×55×46 |
| Garden block (granite/diorite) | `othplein_garden` | 319 | `/tp @s -125 63 323` | -128..-98, 63..111, 312..358 | 31×49×47 |
| Warehouse (spruce/deepslate) | `othplein_store` | 132 | `/tp @s -189 63 299` | -191..-161, 63..125, 289..310 | 31×63×22 |
| Academy (sandstone) | `othplein_academy` | 81 | `/tp @s -125 111 363` | -127..-89, 111..117, 345..365 | 39×7×21 |
| Under the academy (walk 103) — the one below ground | `othplein_under` | 49 | `/tp @s -117 103 323` | -119..-98, 103..109, 320..350 | 22×7×31 |
| the whole fit-out, all buildings in one file | `othplein_fitout` | 1501 | `/tp @s -189 63 299` | -191..-89, 63..125, 265..367 | 103×63×103 |

## Survival / Create

The `.nbt` files in `minecraft/schematics/` carry the same blocks, sparse (no air) — that is what Create's schematicannon places on top of what is already there, and what Litematica loads as a ghost. A `.nbt` has **no offset field**, so it is anchored by its region corner: the box's minimum corner above is where position (0,0,0) of that file sits. The schematicannon is happier with the per-building files than with `othplein_fitout`.

## What a paste does not carry

Chests, barrels, beds, signs and bookshelves paste as **empty** containers — inventories and sign text are block-entity data the format does not hold. WorldEdit may print `Unknown block <id>` in chat for anything the pack cannot resolve; that is the one line worth reporting back.

## Re-generating

```sh
cd ~/Tools/worldedit
python3 builds/othplein_schematics.py --guide
```
