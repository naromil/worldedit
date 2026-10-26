# Block-state fidelity: multipart, rotations, and auditing a whole build

Depth for the parent skill. A renderer is only as good as its block-state resolver, and every
defect in this class arrives as "the build is wrong": a missing face, a face on the wrong side, a
mirrored staircase, an arm the game never draws. Each one is decided by the blockstate JSON, so
read it before touching the build.

Assert these at the resolver (resolve a state, check coordinates and texture names) and back them
with a picture whose camera can actually see the difference.

## Which files decide what

- `assets/<namespace>/blockstates/<block>.json` — state string to model, plus `x`/`y` rotation and
  `uvlock`. Either `variants` (one model per full state) or `multipart`.
- `assets/<namespace>/models/block/<model>.json` — `parent` (walk it), `textures`, and `elements`
  with `from`/`to` in 0..16 units and per-face `cullface`.
- Read them from the client jar **and** from the instance's resource packs and mod jars in the
  instance's own order. A pack overrides the vanilla model, so a vanilla-only resolver disagrees
  with the game on exactly the blocks the build is made of.

## multipart conditions

A part applies when its `when` matches the state's properties:

```json
{"when": {"facing": "east"}, "apply": {"model": "minecraft:block/chiseled_bookshelf", "y": 90}}
{"when": {"AND": [{"facing": "east"}, {"slot_2_occupied": "true"}]},
 "apply": {"model": "minecraft:block/chiseled_bookshelf_occupied_slot_top_right"}}
{"when": [{"east": "true"}, {"west": "true"}]}   // a list is an OR
{"when": {"north": ""}}                           // "" is the wildcard: any value
{"when": {"up": true}}                             // a bare true is the literal value true
```

- **Evaluate `AND`.** A dict keyed `AND` holds sub-conditions; a loader that reads the key as a
  property name never matches, so those parts never load. Every chiseled-bookshelf slot part is an
  `AND` of `facing` and `slot_N_occupied` — an `AND`-blind loader draws a five-face shelf with a
  hole where the books are, and then explains the hole as faithful.
- **`true` is a value, not a wildcard, and it must not short-circuit the rest of the dict:**
  `{"up": true, "facing": "east"}` means both. Treating a bare `true` as "any" adds parts the
  game never draws — a pane with `west=false` grows a west arm.
- **`""` is the wildcard.** Only that.
- **`variants` and `multipart` are exclusive**: a multipart blockstate has no `variants` key, so a
  resolver that reads only `variants` finds no model for the whole block (fences, walls, panes,
  gates, redstone dust, the chiseled bookshelf).

Gate-shaped assertion for the class: the state must resolve to *more than the base model* (cuboid
count plus texture-name set), occupied and unoccupied variants must differ, and an all-unoccupied
state must not carry the occupied texture. That fails for a skipped `AND` and for a
`true`-wildcard alike.

## Rotation senses

`x` and `y` are applied about the block centre, `x` first, then `y`. A sign error is a silent
mirror: the faces keep the names that were asked for, the geometry lands a quarter turn away, and
every check using 0° or 180° still passes — both are their own inverse.

Derive the sense from the game's own files (a base model's element coordinates plus the angle the
blockstate asks for the same property), never from a renderer's output:

| state | blockstate | what the model itself says | so the sense must be |
|---|---|---|---|
| `oak_stairs[facing=east]` | no rotation | tall half (`y 8..16`) sits at `x 8..16` | east is the base orientation |
| `oak_stairs[facing=south]` | `y: 90` | base has the tall half at `+x` | `y: 90` carries east→south (clockwise from above) |
| `end_rod[facing=north]` | `x: 90` | 4x4x1 plate at `y 0..1` is the mount, shaft `y 1..16` | plate lands at `z 15..16`: the rod points north, away from its mount |
| `lightning_rod[facing=north]` | `x: 90` | 4x4x4 cap at `y 12..16` is the tip, shaft below | cap lands at `z 0..4`: the tip is on the side it points to |
| `chain[axis=z]` | `x: 90`, `y: 90` | plus-section rod, uniform along its length | nothing visible — symmetric under the flip, so it cannot prove a sense |
| `oak_stairs[half=top]` | `x: 180` | — | nothing: 180° is its own inverse |

Anchor vocabulary: for a rod, `facing` is the direction it **points**, so its mount is at the
opposite end. `end_rod`'s 4x4 element is the mount and `lightning_rod`'s is the tip — the same
shape lands at opposite ends in the two models, so assert per model instead of "the 4x4 element is
the base". A resolver can find it as the cuboid whose two largest dimensions are both ≈4 (the rod
section is 2x2), which stays valid after any rotation; its coordinate along the rod's axis then
names the direction.

## Auditing a whole build: the corpus digest diff

"No state in the build moved" and "nine of twenty-three moved" are both answers worth having. Get
them by diffing the resolver over every state that actually occurs, before and after the change:

1. `git worktree add --detach <scratch>/before <base-commit>`, one per version to compare.
2. Run one probe in each tree (pointed at that tree by an env var) that collects the distinct
   states from the design plus a world box and prints a stable per-state digest: sorted cuboid
   `from`/`to` at 2 decimals with the face names, tab-separated, with a cell count.
3. `diff` the digests. Same state, different digest = it moved. That is the blast radius per
   state, measured instead of guessed from a picture.

Keep the probe in a scratch directory, never the repo; the states come from the build's own data,
so the answer is about this build rather than about the class.

## Measurement rules for this domain

- **A camera that cannot see the surface cannot measure it.** A shelf's slots sit on its front and
  a north-east camera sees a block's east and north faces, so comparing occupied against empty
  from behind is *correctly* identical. Name the facing the camera needs rather than loosening the
  threshold.
- **Adding geometry can only add pixels.** Any measurement that *shrinks* when a benign neighbour
  is added proves something was culled or dropped — the delta test for culling defects.
- **Prefer an odd quarter turn** for orientation checks, and a neighbour whose occlusion shape is
  not full (glass, a pane, a potted plant, a banner) for culling checks.
