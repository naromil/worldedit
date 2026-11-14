---
name: qc-build-film
description: Use when rendering a QC building in Blender, as a beauty shot or as a film of its construction one QC unit at a time.
---

# QC build film (Blender)

`blender/qcfilm.py` turns a QC build into `hero.png`, `contact.png` and `build.mp4`, one QC unit
per step. Use it for pictures people will look at. `vision/` remains the tool for checking a
build; this one is not a validator, and the in-game paste is still the only proof.

```sh
python3 blender/qcfilm.py <name|.schem|.nbt|build.py> --dry-run       # the split and cost, no render
python3 blender/qcfilm.py <name> --quality draft --only-steps every:10   # review before paying
python3 blender/qcfilm.py <name> --quality good --step-frames 3 --turntable 48
python3 blender/qcfilm.py <name> --quality final --time dusk
(cd blender && python3 -m unittest discover -s tests)                 # tests
```

Output goes to `out/qcfilm/<name>/`. Finished frames are reused, and any look setting renders into
a new `frames/<hash>/`, so old looks pile up: trash them when done.

Cost on the RTX 2060, 28k faces: draft about 1.2 s/frame, good about 7 s/frame. Frames =
steps x `--step-frames` + 1 + `--turntable`. Always read the frame count from `--dry-run` first.

## Shorts (`qcshorts.py`)

A portrait 1080x1920 cut for YouTube Shorts, with its own soundtrack. Output: `out/shorts/<name>/<name>.mp4`.

```sh
python3 blender/qcshorts.py <name> --title "Market Row" --ground grass --dry-run
python3 blender/qcshorts.py <name> --title "Market Row" --ground grass --preview 6    # sheet, about a minute
python3 blender/qcshorts.py <name> --title "Market Row" --ground grass                # 5-6 s/frame on the 2060
```

- Cheap review clip: `--clip A:B` renders only those seconds at `--scale 0.4` with overlay and
  sound into `clip_A-B.mp4` (half-res). With `--samples 8` it is about 0.55 s a frame, about 10 min
  for a whole 44 s short. Use `--out out/shorts/_loop/<name>` so the published folder's bundle and
  plan are not overwritten.
- Opening (user-confirmed 2026-11-14, from Shorts analytics: viewers left during a small
  building then seconds of bare road): the title stays `--title-hold 2` s into the build and
  crossfades to the counter, so the first build seconds never read "0 blocks".
- Camera stays the fixed orbit. A follow camera (close hook pulling back, framing the active area,
  easing out, pushing back in for the loop) was tried 2026-11-14 and **rejected**: "too much
  unpredictable movement and there are more time where I can't see the placement site". Any new
  camera idea must keep the placement site in view the whole time and move predictably.
- One full turn over the video, light fixed to the camera, so the last frame runs into the first
  and the short loops. Opens on the finished building, dissolves to the empty plot, then builds.
- Every frame is a unique render (no holds), so a short costs its full length: about 2.6 s a frame at
  the default 24 samples (64 looked the same at 4.5 s). 26 s of video is about 30 min,
  42 s about 45 min, 2-3 GB of frames each. Overlay and sound are applied after rendering: re-running
  with the same look reuses the frames and re-cuts in a minute or two.
- The only number on screen is blocks placed, with a bar. `--title` is what the audience reads; never
  a file name. Text and building keep out of the zones Shorts covers (`SAFE_BUILD`).
- Pitch: 16 for one building (horizon behind the text); 24-28 for a wide quarter.
- Sound is one soft wooden tok per landing piece (no sea, birds or pad, as the user asked). Every
  tok is the same; the pitch only climbs evenly, a fifth over the whole build. 0.3 s after the last
  piece lands, the same tok plays a quick C-E-G-C arpeggio (`qcaudio.CHIME`), the last note ringing:
  the user asked for one simple rewarding sound at completion, nothing more elaborate. Same level in every video, no loudness normalising. `qcaudio.py` synthesizes it, no samples:
  Minecraft's sounds are Mojang's and can draw a claim. `--sound-only` re-makes just the soundtrack of
  a finished video in seconds (the picture is copied). Check sound by numbers; a person must listen.
- Portrait needs `sensor_fit = HORIZONTAL`: on AUTO, Blender puts the 36 mm on the longer side.

## How a build becomes steps (`qcsplit.py`)

A `.schem` has no unit boundaries, so they are recovered: lattice residue per axis, then a cell is
**enclosed** when its floor and ceiling planes each hold >= 40 of 81 blocks **and >= 5 of the
central 3x3**. Without the centre test the one-cell gap between two buildings reads as rooms,
because cornices growing in from both sides make 40 blocks on their own. Then **road** (a floor no
enclosed cell owns), **shell** (decoration within 2 blocks joins its unit) and **misc** (roof
cells, yards, one step per lattice cell, under 12 blocks merges into the nearest unit).

Order (`qcshorts` default `--order weave`, user-confirmed 2026-11-14): each building bottom-up,
far row first so a later unit is never hidden by an earlier one, and each road cell goes down just
before the first unit it touches in plan (the nearest if none), so a room rises within the first
steps instead of after every road. `--order building` lays every road first (batches 1-2 and
`qcfilm.py`'s default; pass it to `--sound-only` on those old videos or the toks mistime).
`--order storey` builds the whole site storey by storey. Each road cell is its own step, at the
user's request: do not group roads.

A build that mixes grids (merged Cape Haven quarters, terraced towns) or is not QC at all gets the
under-a-third-rooms warning: its steps are a coarse cut into 8-block chunks. Expect that, say so.

## What the meshes do (`qcmesh.py`)

- Quads are baked from raw model elements, not `assets.Cuboid`, which drops element rotation and
  the turn a variant's x/y gives a texture. A horizontal log's grain and a rotated stair's top
  depend on this.
- Culling depends on the step: a neighbour hides a face only if it is already placed.
- Drawn specially, not by their missing models: water, lava, chests (from the entity texture),
  `fusion:connecting` textures (tile from same-block neighbours; inner-corner tiles are not used),
  amendments wall lanterns (bracket + hanging lantern).
- Stand-ins print on every run and land in `report.json`: beds (wool boxes), run-time generated
  `everycomp` bookshelves (vanilla bookshelf), cauldrons, and a grey box for anything unreadable.
  Declare them in a handover.

## Pitfalls

- **Never filter air with `'air' in name`: it matches `stairs`.** That hid the gap-cell bug behind
  a "correct" unit count. Compare the block name against the air ids.
- **`vision`'s yaw views are mirror images.** `raster._basis` uses a left-handed frame
  (`SE` has screen-right `(-x,+z)`; a camera at SE looking NW has `(+x,-z)`). Blocks and materials
  compare fine, but the two pictures are mirrored, and this pipeline's is the correct handedness.
- Sky and sun must share an azimuth. `bl_render.set_world` measures like the camera (from +x toward
  -y); the sky node measures clockwise from +y. Sun behind the building reads as a dull render, not
  as a bug.
- Sky Texture types were renamed in Blender 5 (`MULTIPLE_SCATTERING`); `Nishita` no longer exists.
- Emission colour is the texture squared, or lamps clip to white under AgX.
