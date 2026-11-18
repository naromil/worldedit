# Resolving a block state to the geometry the game draws

A resolver is trustworthy only where it agrees with `assets/minecraft/blockstates/*.json` plus
`assets/minecraft/models/block/*.json`. These are the places where a hand-rolled resolver quietly
disagrees, each with the vanilla anchor that settles it.

## 1. `multipart` block states are a different shape from `variants`

`variants` is a map of state string → `{model, x, y, uvlock}`. A `multipart` block state has
**no `variants` key at all**: it is a list of `{when, apply}` parts, and *every* part whose
`when` matches contributes geometry. Two failure modes:

- A resolver that only understands `variants` finds nothing and reports the block unresolved.
- A resolver that handles simple property maps but not the boolean operators silently **drops the
parts it cannot evaluate** — which looks exactly like "this model has no geometry there". The
render is plausible and wrong, and no pixel-counting or cull-count check can see it.

Anchor: `blockstates/chiseled_bookshelf.json`, 52 parts. Per facing, one
`{"when": {"facing": "east"}, "apply": {"model": "block/chiseled_bookshelf", "y": 0}}` plus
six occupied and six empty slot parts shaped

```json
{"when": {"AND": [{"facing": "east"}, {"slot_0_occupied": "true"}]},
 "apply": {"model": "block/chiseled_bookshelf_occupied_slot_top_left", "y": 90}}
```

where the occupied models carry texture `chiseled_bookshelf_occupied` and the empty twins
`chiseled_bookshelf_empty`. Drop the `AND` parts and the shelf resolves to a single five-face box
bearing only `chiseled_bookshelf_side`/`_top`: the front — the books and the empty slots —
vanishes. Measured on one such resolver: 1 cuboid before the fix, 7 after (one base + six slot
parts), and an occupied shelf differs from an all-empty one by 46 px of drawn front from a camera
that can see the front (0 px from one that cannot, correctly).

## 2. Condition semantics

- `{"prop": "value"}` — the property must equal the value.
- `{"prop": ""}` — **wildcard**, any value.
- `{"prop": true}` — a JSON literal `true` is *not* a wildcard: it means the property is
  `"true"` (likewise `false`). Reading it as a wildcard applies parts the game does not draw,
  which shows up as *extra* geometry rather than missing geometry.
- A condition dict is a conjunction: **all** of its entries must hold. Implement `AND` and `OR` as
  lists of conditions, and a bare list as a disjunction of alternatives.
- Watch for an early `return True` inside the property loop instead of continuing: it waves
  through every later key in the same dict.

Non-regression set for a fix here — the simple-condition families that were already correct and
must not move: `oak_fence[east=true,north=true,south=false,waterlogged=false,west=false]` 5
cuboids, `glass_pane[north=true,east=false,south=false,west=false]` 5,
`stone_brick_wall[north=none,east=none,south=none,up=true,west=none]` 1,
`oak_fence_gate[facing=north,open=false,powered=false,in_wall=false]` 8.

## 3. Rotation senses — `x` first, then `y`, both one sign from mirrored

Minecraft applies the block state's `x` rotation first, then `y`, both about the block centre. A
mirrored rotation is not visually obvious — stairs still read as stairs — it just puts geometry on
the wrong side of the cell, and it moves every rotated model in the build at once.

- `models/block/stairs.json` is `[0,0,0]-[16,8,16]` + `[8,8,0]-[16,16,16]`, so at `y:0` — which
  `blockstates/oak_stairs.json` assigns to `facing=east` — the **tall half is the +x half**. The
  same file gives `facing=south → y:90`, `facing=west → y:180`, `facing=north → y:270`.
  Therefore **`y:90` carries east→south (equivalently north→east) — clockwise seen from above.**
  Check a fix by resolving all four facings and asserting the tall half lands at `x 8..16` (east),
  `z 8..16` (south), `x 0..8` (west), `z 0..8` (north).
- `models/block/end_rod.json` is a 4x4x1 plate at the bottom (`y 0..1`) plus a 2x2 rod up to
  `y 16`; `lightning_rod` is a 2x2 shaft with a 4x4x4 tip on top (`y 12..16`). For both, `facing`
  is **the direction the rod points**, and every horizontal facing asks for `x:90`. So `x:90` must
  tip the model's `+y` end toward **−z (north)**: `end_rod[facing=north]` puts its 4x4 plate at
  `z 15..16` (the mount sits at the end the rod points away from), and
  `lightning_rod[facing=north,powered=false]` puts its 4x4 tip at `z 0..4`. Inverted, all six
  horizontal rod states resolve to the opposite end — a rod that faces north drawn pointing south.
- `chain` cannot settle this: its model is symmetric about both cross axes, so `axis=x`/`axis=z`
  look identical under either sense. Use rods, not chains.
- Some blocks need a *complete* state string to resolve (`lightning_rod` needs `powered` as well as
  `facing`); a partial one comes back unresolved, which is a resolver API artefact, not a model
  fact.

## 4. Recipe — pin a rotation with a probe, never with intuition

```python
st = assets.Stack.from_instance(instance_dir)
r  = st.resolve("minecraft:end_rod[facing=north]")
for c in r.cuboids:          # pick the element the game's model makes asymmetric
    print(c.from_, c.to, list(c.faces))
```

- Compare against the element list in the jar's own model file — the game's numbers, not a
  convention recalled from memory.
- Vary the state across **all four** horizontal facings. A 0°/180° pair is symmetric under an
  inverted sense and passes while every odd quarter turn is mirrored.
- Select the discriminating element by an invariant, not by fixed axes: `end_rod`'s 4x4 element is
  the one whose **two largest dimensions** are both about 4 (after rotation it is a vertical
  plate, so a predicate reading the two *horizontal* axes matches nothing and the check reports
  "not found" for a block that is right there).
- Assert the texture set where the state selects a texture — an occupied versus empty shelf slot
  is a texture swap — because that catches a resolver applying *both* branches.
- Pin it in a gate that reads the resolved geometry, so the next edit to the matrices has
  something to fail against.

## 5. Block-entity *data* is what a paste cannot carry — not geometry

Block states are geometry: `slot_N_occupied` selects models, so a renderer reading states alone
can draw a shelf's front. Block **entities** hold what the state does not — a shelf's inventory, a
chest's contents, sign text. A schematic writer that emits no block-entity NBT is (a) why the
world's shelves read all-empty and (b) no excuse for a missing face. Keep the claims apart: the
limitation belongs to the writer, and a caption must never say "in game a block entity draws it".

## Top and bottom textures under a variant's `y` (fixed 2026-11-17)

Without `uvlock`, a variant's rotation carries the uvs with the vertices (FaceBakery), so
the `up` face's texture turns clockwise (seen from above) by `y` and the `down` face's the
other way; with `uvlock` it stays fixed to the world. `vision` used to rename the side faces
and leave tops alone, and its raster ignored face `rotation` entirely, so every y-turned
asymmetric top was drawn as the unturned model. Anchors:
- `rail[shape=east_west]` is the flat rail at y=90: unturned, its rails lie *across* the
  track (the user caught it on the batch-4 rail terminus preview: "the rails seemed in the
  wrong direction"); Blender's `qcmesh` was right all along.
- `magenta_glazed_terracotta`: the top arrow points away from `facing` (the state faces the
  placer); all four facings, so the turn's sense is pinned, not just its axis.
- Stairs carry `uvlock` on their turned variants: their tops must stay unturned.
Tests: `vision/tests/test_face_rotation.py`.
