# Reading block data out of the game and the pack jars

The two questions you have to answer before placing a modded block: **is this state
legal in this pack**, and **how big does it render**.

## Legal states — build the registry table once

A pack's block palette is whatever mods are installed, so a block remembered from another
pack may simply not exist here. Enumerate once, before drawing:

- the vanilla jar under the PrismLauncher libraries tree,
  `libraries/com/mojang/minecraft/<version>/minecraft-<version>-client.jar`;
- plus every `mods/*.jar` in the instance.

For each jar, read `assets/<namespace>/blockstates/*.json` and record the block id together
with the set of variant keys it accepts (for multipart files, the `when` conditions). An
empty variant key means a block with no properties at all — the safest kind to place.

Then check every id in your palette against that table and write the emitted state string
from it. A state derived from memory produces a file the game rejects, and the failure only
surfaces at paste time.

A pack-shipped item/block dump (an EMI or JEI export) is a second, independent source for
*which ids exist*; use it to confirm a block is in the pack, and the blockstates JSON to
confirm the state is legal.

## The absence test — an id with no blockstate is not a placeable block

`assets/<namespace>/blockstates/<id>.json` is the test, and its *absence* is the finding: an
id the pack's lang advertises but whose jar ships no blockstate is not a block at all, so no
`.schem`, `.nbt` or schematicannon can carry it — the placement fails as nothing, an air cell
at paste time. Cross-check by counting the lang keys: `"block.<ns>.<id>"` is a placed block,
`"item.<ns>.<id>"` is an item. A light family that is nearly all `item.` keys will silently
swallow every fixture the player asked you to place — ProjectRed Illumination's `*_lantern`
and `*_fixture` are multipart parts attached to a block face and drawn by a custom item
renderer, and only its `<colour>_illumar_lamp` blocks carry blockstates.

When the player names a block id, use it — but after this check. If it is item-only, place
the nearest real block in the same family (same colour, same semantics) and say plainly in
the handover what you substituted and why, plus the alternative you would trade it for.

Where the *visible* state matters, write the property that forces it even when the default
would usually do. An "inverted" light is lit with no redstone signal by design, but read its
blockstate and emit `lit=true` anyway, so the pasted block is visibly on rather than resting
on a default the next pack update can change.

## Runtime-generated ids — verify by scheme, and emit them property-less

Some mods generate their blocks at load (EveryCompat / Wood Good), so the jar ships no
blockstates and no models for those ids and the legal states cannot be read at all. Two
independent checks pin the id anyway:

- the shipped assets show the naming scheme: `assets/everycomp/{models,textures}/block/
  <module>/<woodmod>/<wood>_<type>.png` means `everycomp:<module>/<woodmod>/<wood>_<type>`,
  so a bookshelf confirmed for one wood confirms the shape of the id for every wood;
- the mod's own config lists what is enabled: `config/everycomp-entries.toml` carries
  `[types.wood_type.<woodmod>] <wood> = true` and `[entries.wood_type.<module>] <type> = true`.

Then emit the id with **no property block at all**: an omitted state is the block's default
and therefore always legal, where a remembered property name is a guess that only fails at
paste time.

## Render bounds — flat, full, or overhanging

The blockstates file gives states, not size. For decor that must lie on a floor or stand on
a tabletop, read the model:

1. from the blockstates variant, take `model` (`assets/<ns>/models/block/...`);
2. follow `parent` up the chain — the same namespace unless the value is qualified;
3. union the `elements[].from` / `elements[].to` arrays. These are in sixteenths of a block,
   0…16.

What the bounds tell you:

- max y around 1 — a flat mat: a doormat, a cutting board. Safe on a floor and on a
  tabletop.
- a full 0…16 cube — a solid block. On the floor it is an obstacle the player walks
  around, so do not put one dead centre of a small room unless you intend to split it.
- bounds running **outside** 0…16 in x or z — the model is built to tile with its
  neighbours (a rug model spanning −8…24). A single one overhangs its block and clips
  whatever is behind it; lay the whole 2x2 patch or use something else.
- `potted_*` is the whole pot **and** plant. A bare `minecraft:flower_pot` is an empty pot
  and reads as a bug.

## Orientation — blockstate or block entity

If a block's blockstates JSON exposes no `facing`, `axis` or `rotation` variant, assume its
orientation lives in a block **entity**, which the schematic formats drop. It will paste
pointing the model's default way and there is no state you can write to correct it. Prefer
the sibling that carries direction in the state: a swept `sconce` is state-only `lit`,
while `candle_holder[facing=…,face=…,candles=…,lit=…]` is fully expressible.

## The three commands that answer all of it

```
for j in <instance>/mods/*.jar; do unzip -l "$j" | grep -i <block-fragment>; done
unzip -p <jar> assets/<ns>/blockstates/<id>.json      # the legal states, or nothing
unzip -p <jar> assets/<ns>/lang/en_us.json | grep -E '"(block|item)\.<ns>\.'
```

A grep that finds only an `item/` model, a recipe and no blockstate has answered the
question: the id is an item, and something else has to stand in for it.

## Assembly blocks — the state you write is the state that pastes

A block whose model depends on its neighbours (a table that drops the legs where another
table abuts, a sofa/chest/bed of `type=single|left|right`) does **not** recompute that state
when a schematic is pasted: `//paste` and the schematicannon set the block straight from the
file, so whatever you wrote is what renders. Writing the default state gives a legless run
of tabletops, or a chest insisting it has a neighbour it does not have.

Derive it instead. For Another Furniture's table the model marks `leg_N` only where that
corner of the top has no table beside it, and the corners are fixed to the block's own axes —
**leg_1 = north-east, leg_2 = south-east, leg_3 = south-west, leg_4 = north-west** (read off a
world-built run to confirm the sign, not from the model's rotation maths). So on a 1-wide
run along z: keep `leg_1` and `leg_4` at the north end, `leg_2` and `leg_3` at the south end,
none in the middle. AF's tabletop renders only at y 13…16, with the legs 0…13 below, so the
table is a tabletop at the walking level and anything on it goes at walking+1.

The property sets, confirmed against states the world already contained (Create: Above &
Beyond 1.20.1 — re-verify per pack):

| id | properties |
| --- | --- |
| `everycomp:af/<woodmod>/<wood>_table` | `facing`, `leg_1`…`leg_4`, `update`, `waterlogged` |
| `everycomp:af/…_chair` | `facing`, `tucked`, `variant`, `waterlogged` |
| `everycomp:af/…_drawer` | `facing`, `open` |
| `everycomp:fd/…_cabinet` | `facing`, `open` |
| `everycomp:q/…_chest` | `facing`, `type`, `waterlogged` |
| `everycomp:q/…_bookshelf` | none |
| `another_furniture:white_sofa` | `facing`, `type`, `waterlogged` |
| `another_furniture:white_stool` | `low` |
| `another_furniture:white_curtain` | `facing`, `horizontal`, `open`, `vertical`, `waterlogged` |
| `another_furniture:white_lamp` | `facing`, `base`, `lit` |

Omit a property and only its default is used, which is how a sofa pastes as a stray single
seat; write the ones that carry the visible state.

**A block the world never placed can still be legal.** `another_furniture:white_stool`
appears nowhere in the palace, yet the jar ships `blockstates/white_stool.json` and a
`block.another_furniture.white_stool` lang key, so it is a real block. Check the jar for a
blockstate and the lang for a `block.` key — a world census only proves what has been used
so far, not what may be placed. Conversely, the strongest check on a state string you are
about to emit is to **read the distinct states of that same id out of the region file** and
copy a property set the game itself wrote.

## Settling a state the world has never held

A state whose id the pack jars ship but which no region file in the world contains (beds,
and a mod's door, in a palace that had never had either) has no in-world instance to copy.
Settle it by *class*, not by id:

- **any `*_door` is one vanilla `DoorBlock`**, so the property set of one wood's door is
every wood's: `facing`, `half`, `hinge`, `open`, `powered`. Read a door the world already
has, or the mod's own `assets/<ns>/blockstates/<id>_door.json`, which lists the properties
its models branch on (`powered` is often absent there — the JSON omits a property whose value
does not change the model, and the block still accepts it).
- **a bed's state set is `facing`, `occupied`, `part`** (`part=head|foot`), and the head sits
in the `facing` direction from the foot, so `facing=north` puts the head to the north. Both
halves must be written, and the bed block id carries the colour (`minecraft:white_bed`), so a
pasted bed keeps its colour with no block entity data.
- to find an instance of anything, scan the *other* saves the pack has, not just the build's
own region: `saves/*/region/*.mca` via `worldscan.chunk_nbt`, testing
`entry["Name"].endswith("_bed")` and printing `Properties`. One hit settles the state for
the whole data version.

**WorldEdit's CLI validates ids, not states.** Point it at a probe `.schem` and it logs
`Invalid BlockState in palette: <id>. Block will be replaced with air.` for an id its registry
does not know — but it silently accepts a property that does not exist (`white_bed[half=head]`)
and a door missing `powered`. Use it to prove an id loads, never to prove a state is legal.

When diffing a decoded file against the design, compare `(id, sorted properties)`, not the
raw string: WorldEdit writes properties in any order (`part=head,facing=north,occupied=false`
and `facing=north,occupied=false,part=head` are the same state), so a string compare reports
false differences.

## Reading a design back

Print text floor plans per level, with the world coordinate labelled on each axis and a
category legend, and read the geometry off those: they carry exact coordinates, they can be
diffed between runs, and they are cheaper to iterate on than a rendered image.
