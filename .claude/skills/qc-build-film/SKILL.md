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
a new `frames/<hash>/`, so old looks pile up: delete them when done (frames are deleted, not trashed; see below).

Cost on the RTX 2060, 28k faces: draft about 1.2 s/frame, good about 7 s/frame. Frames =
steps x `--step-frames` + 1 + `--turntable`. Always read the frame count from `--dry-run` first.

## Shorts (`qcshorts.py`)

A portrait 1080x1920 cut for YouTube Shorts, with its own soundtrack. Output: `out/shorts/<name>/<name>.mp4`.

```sh
python3 blender/qcshorts.py <name> --title "Market Row" --ground grass --dry-run
python3 blender/qcshorts.py <name> --title "Market Row" --ground grass --preview 6    # sheet, about a minute
python3 blender/qcshorts.py <name> --title "Market Row" --ground grass                # ~2.4 s/frame on the 2060
```

`<name>` can also be a `.qcplan.json` (#162): a lot the user designed in QCCore and saved with
*Export plan file*, or any build's plan file from `out/qcplan/`. The dry run prints what the
file could not carry (`qcplan: not in the file ...`); semantic owners come from the plan itself.

- **Cover: the whole building** (user, 2026-12-20: "since my QC Shorts building have now become
  more unconventional, consider preparing the view of the whole building as the video cover to
  attract more viewers."; replaces 2026-11-20's "no need to design cover"). Every render also
  renders four stills of the finished build alone, as large as it fits, one from each corner
  (`cover_candidates/whole_{SE,SW,NW,NE}.png`, a few seconds in the same Blender session);
  `--covers-only` renders just those, before or without the video (no town, about 3-8 min of
  baking per build). Then `python3 blender/qccover.py <name> [--pick whole_NW]` writes
  `cover.png` and the sheet `covers.png`: pick the corner that shows the build's shape best (the
  default is the corner the video opens on). Upload `cover.png` as the Short's thumbnail; where
  only a frame can be picked, use `open` (0:00, the finished build under its title). Note the
  pick in the batch's `UPLOAD.md` section and HANDOFF.
- **After every batch render, write its upload text into `out/shorts/UPLOAD.md`** (user,
  2026-11-29: "yes always update UPLOAD.md"): a "Batch N" section, then each Short's title,
  description (with the vote line from `blender/votes.json`) and tags. Take the block counts from
  each `report.json`, and use a different title pattern for every Short in the batch. Don't ask first.
- **After a new batch renders, archive the older batches** (user, 2026-11-29: "after a new batch
  is rendered, archive the old batch videos. always delete their frames, and delete frames for
  those inside `_loop` as well."): move the older batch's folder `out/shorts/batchN/` (videos,
  HANDOFF.md, review sheet) to `out/shorts/archive/batchN/` (user, 2026-11-30: "that can be the
  exact thing archived when we have the next batch"), and each of its Shorts' folders from
  `out/shorts/<name>/` into it as `out/shorts/archive/batchN/<name>/`, `rm -rf` its `frames/` and `bundle/`
  (user, 2026-12-07: "archiving qc shorts should delete bundle as well."; keep the mp4, plan, audio
  and reports), and `rm -rf` every `frames/` dir under `out/shorts/_loop/`. Only the newest
  batch keeps its frames (they're reused if a render resumes). Don't ask first.
  Frames are the one exception to "trash, don't rm" (user, 2026-11-29: "do not trash frames.
  delete them to save space."): trashing them on `/ntfs` frees nothing.
- **After every batch render, build its upload folder** (user, 2026-11-30: "each time after
  rendering, you can put all the videos into a same folder and also add a handoff file that I
  will directly give claude for chrome for the instructions."): once UPLOAD.md has the batch's
  text, run `python3 blender/qchandoff.py <N>`. It hard-links the batch's mp4s into
  `out/shorts/batch<N>/` with `HANDOFF.md`, and moves the all-building review sheet
  `out/shorts/review/batch<N>.png` in (user, 2026-11-30: "just name it batch6 or batch[n]. ...
  you can put the all building view "batch[n]" from `review` into that folder as well."). The user drags all the videos into TikTok
  Studio and YouTube Studio and saves them as drafts, then gives HANDOFF.md to Claude in Chrome,
  which captions and schedules them: one a day at 5:00 PM, starting the day after the last
  post already scheduled in TikTok Studio. Don't ask first. (Scripted uploading was tried
  and dropped: Claude in Chrome attaches files only up to 10 MB, and TikTok rate-limits logins
  from browsers driven by Playwright.)

- **Battery guard (user, 2026-12-07, #118: "yes"; the rule "do not rerun when I am on battery").**
  `qcshorts.py` will not start a render on battery power, and if the charger is pulled mid-render
  it stops Blender between frames (checked about every 30 s by `qcpower.Watch`, which drops
  `STOP_ON_BATTERY` beside `plan.json`; `bl_render.py` looks for it before each frame). Finished
  frames are kept, so the same command rerun on AC resumes. `--on-battery` overrides both. Power is
  read from `/sys/class/power_supply/*/{type,online,status}`; no power-supply info (desktops,
  containers) counts as AC, and device batteries (`scope` Device: a wireless mouse) are ignored.
  Dry runs, `--audio-only` and `--sound-only` are never blocked. Tests: `tests/test_qcpower.py`
  (a faked power_supply dir and a fake `blender`). A batch script stops at the first Short that
  refuses, so the rest of the batch waits for AC too.

- Render speed (2026-11-16, asked for by the user 2026-11-15): Shorts render at `--scale 0.75` (810x1440),
  Lanczos-upscaled to 1080x1920 under the full-size overlay, with `--transparent-bounces 12
  --diffuse-bounces 3` (were 48 / 4). On the cathedral that went from 3.7 to 2.4 s/frame, and the
  frames compare within ~1/255 mean (leaves, grass and glass checked on the cathedral and alpine
  village). For the batch 1-3 look, use `--scale 1 --transparent-bounces 48 --diffuse-bounces 4`:
  that reproduces the old frame hashes, so finished frames get reused.

- Cheap review clip: `--clip A:B` renders only those seconds at `--scale 0.4` with overlay and
  sound into `clip_A-B.mp4` (half-res). With `--samples 8` it is about 0.55 s a frame, about 10 min
  for a whole 44 s short. Use `--out out/shorts/_loop/<name>` so the published folder's bundle and
  plan are not overwritten.
- Opening (user-confirmed 2026-11-14, from Shorts analytics: viewers left during a small
  building then seconds of bare road): the title stays `--title-hold 2` s into the build and
  crossfades to the counter, so the first build seconds never read "0 blocks".
- **Round 3 (asked for 2026-11-16, for the batch after batch 3; not yet confirmed from a
  render):** analytics again pointed at seconds 2-3, an almost empty field with one tile. The
  user: "maybe show randomly half of the roads first, so the following building process connects
  the road and builds buildings on the road." `--prelay 0.5` (default) lays a random half of the
  ground-level road cells before the build: they are on the plot from the dissolve on, are not
  steps (no fall, no sound, the counter starts at their blocks), and the other half still weaves
  in. The pick is seeded by the build's name. `--prelay 0` is the empty plot of batches 1-3.
- **Round 3, framing (asked for 2026-11-16, same status):** in batches 1-3 the finished build
  filled about 60% of the width and 40% of the height of the opening and the ending.
  `--framing tight` (default) fits the whole-build view with `frame_fit`: the look point moves
  up or down until roofs and near ground corner bind together, only the azimuths the wide view is
  held at count (not a full turn), and the build may run down to 0.84 of the frame's height
  (`SAFE_WIDE`). Batch 3 measured 1.07x (the round arena, width-bound) to 1.26x (copper helix)
  the loose size; `--dry-run` prints it. The site camera between is untouched. The safe zone is
  the limit: a build cannot get bigger than this without going under the counter or the caption.
  `--framing loose` is batches 1-3.
- **Round 3, terrain (asked for 2026-11-16, same status):** "we can have some terrains
  surrounding the building site, but the building site should stay completely flat for now."
  `--terrain auto` (default) puts `qcterrain.py`'s block-stepped land round the plot: hills
  on `--ground grass` and `paving` (a paved plot becomes a paved patch in green country), dunes
  on `sand`; `--terrain none` is the endless plain of batches 1-3. The shape's promises, all
  tested: 0 on the footprint and 12 blocks round it; never above 0.18 x the distance from that
  edge (and under the sun's slope), so no hill hides the plot or shades it; back on the plain
  before the mesh ends. Seeded by the build's name. `--dry-run` prints the check against the
  camera plan (least camera height over the land, sight lines cut: must be 0). 400-700k quads,
  no measurable cost per frame. Raise `qcterrain.VERSION` when the shape changes. First renders
  had brown far hills (step walls in dirt, seen side on): the walls are turf-coloured now.
- **Round 4, placement (asked for 2026-11-17, user-confirmed the same day from the review clips):** "improve placement
  effects (such as particle effects) so the placement looks relaxing." `--placement settle`
  (default; `qcfx.py`) lowers each unit 3 blocks (`SETTLE_DROP`, was 9) on a smoothstep over
  `--fall` 10 frames, and at the landing: a puff of dust cubes in the colour of the unit's
  main solid material (rolling out from its foot with drag, sinking, shrinking out in ~1 s),
  3-6 warm motes of light drifting up off it (none for roads), and a warm outline of its cell
  that rises while it comes down and fades **to clear** over 0.3 s after (a pure emission fades
  to black lines: the material mixes toward transparent). All seeded per unit, so frames are
  reproducible. Dust under 0.25 blocks did not read at the site camera's distance (tried).
  Raise `qcfx.VERSION` when an effect's look changes. `--placement drop` is batches 1-3
  (9-block cubic drop in a constant blue frame; same frame hashes).
- **Round 5, SHORTS_IDEAS #1, #10, #12 (accepted 2026-11-18 from the toy demos, confirmed the
  same day for batch 4: "the new features look good and clean"). Defaults since 2026-12-06, like
  every other confirmed look: `--open rewind`, `--town` = `blender/town.json`, `--votes` =
  `blender/votes.json` (a build it doesn't list gets no vote and a note; a file named with
  `--votes` must list it). The batches 1-3 look: `--open hero --town none --votes none`.**
  - `--open rewind` (#1): no hero hold and no dissolve. From frame 0 the finished build takes
    itself apart in `--rewind` 1.2 s, last piece first, each piece rising `REWIND_LIFT` 10 blocks
    on an accelerating curve over `REWIND_PIECE` 0.35 s and then gone (no per-object fade in
    Blender: pieces pop out at the top of the lift). The rewind's last frame is the prelaid
    plot the build starts from. Sound: the climb played backwards, `qcaudio.REWIND_NOTES` 9 soft
    toks, one at a time. The title shows through it as before.
  - `--town blender/town.json` (#10): `qctown.py` lays out lots in publishing order, each at the
    free spot nearest the town's middle `gap` blocks clear of the others, so a lot never moves
    when lots are added (`python3 blender/qctown.py blender/town.json` prints the map). The
    earlier lots are baked into the bundle as one static unit each (about 640k blocks and 1.9M faces
    for lot 16, about 18 s to bake per run), hidden until the finale. After the build the camera
    eases to the whole build, pulls out over `PULL` 1.4 s to a `TOWN_PITCH` 52 view of the town while
    the neighbours rise out of the ground nearest first, captions "<town> / building N of the
    town", and pushes back in over `PUSH` 1.0 s as they sink, so the last frame is the first and
    the short still loops. The whole town stands on the flat (qcterrain's plot grows to it; the
    land's scale stays the build's, or the dunes grew too).
  - `--vote A B` (#12, with or without `--town`): the card "What goes next door? / A: .. B: .. /
    comment A or B" over the town view, and two ghosts (pale-blue cell cages and a faint fill,
    the fade-to-clear emission) on the free spots *next to this lot*, lit in turn every 0.9 s,
    with big A/B letters projected over them. Massing `--vote-shapes`, default 5x5x8 cells for
    a tower-like name, else 10x8x3 (QC cells were far too small next to real lots: tried). The
    finale grows to fit (`finale_need`: 7.3 s with the vote).
  - First review render: hanging gardens, `out/shorts/_loop/ideas/`.
- **Batches are 7 Shorts from batch 5 on (user, 2026-11-22).** With five voted lots per batch, fill
  the rest from earlier rounds' other options that are already built. Batch 5: `out/shorts/render_batch5.sh`
  (round-4 winners all A, plus tram depot and stone bridge; the covered market waits), town lots 17-23.
  Batch 6: `out/shorts/render_batch6.sh` (the 7 round-5 winners at district scale), town lots 24-30,
  round-6 vote candidates in `votes.json`.
  Batch 7: `out/shorts/render_batch7.sh` (the 7 round-6 winners with hollow halls and floorless
  units; shapes order, no `--order semantic`), town lots 31-37, round-7 vote candidates in `votes.json`.
  Batch 8: `out/shorts/render_batch8.sh` (the 7 round-7 winners), town lots 38-44.
  Batch 9: `out/shorts/render_batch9.sh` (the round-8 winners; rope walk = the audience's first
  answered vote, B on the dry dock), town lots 45-51, round-9 vote candidates in `votes.json`.
  Its first two Shorts (department store, locomotive works) were rendered 2026-12-21 with the old
  order; the script now holds the other five. Finished Shorts are never re-rendered.
- **Shapes that stand apart, and at most one minute (user, 2026-12-21; from batch 9's third Short):**
  "the shapes need to be more independent. viewers have to see existing shapes and distinguish them
  clearly from the unfinished parts. currently, for example, the department store's shapes are
  largely sequential (i.e. similar to just building sequentially) and the viewers can easily predict
  what will happen later, thus losing interest." / "the length of one short should not exceed one
  minute." All three are defaults:
  - `--shape-order spread` (`qcshapes.SPREAD`): the next shape is one that can stand now, leans least
    on what is up, does not touch the shape just finished, and only then is far from the camera. Shapes
    rise as islands, the later ones lock in between. Copies of a repeat cut are placed one by one and
    are as tall as the cut allows (no tiers laid like storeys); no boundary jitter, swaps only inside
    a shape. `SPREAD_SEEDS` 32 orders are ranked by `qcshapes.apart_score`, and the camera pass
    (`--shapes-tries` 8) sees only the best. The dry run's `spread:` line gives the numbers; the
    department store as rendered had sweep 1.00 and 2 of 10 shapes clear at half, the new order 0.14
    and 9 of 9. Costs some visibility on dense builds (herbarium: 72 of 374 steps mostly hidden, was 49
    of 400). `--shape-order far` is batch 7 to batch 9's locomotive works.
  - `--max-seconds 59`: neighbouring units of one shape land together (`qcshapes.pair_steps`, one cage
    round both) until every step can keep its 3 frames; only past that do steps get 2. The run stops
    with an error if a build still does not fit. `0` is no limit.
  - `--beat 0.25`: the film rests on each finished shape (at most `BEATS_MOST` 4 s in all).
  - `--repeat-camera high` with spread holds the high view for the whole build when at least half
    the building steps are copies, else not at all, so the camera does not bob between shapes.
- **Unconventional massing from batch 9 (user, 2026-12-20):** "try to make the overall shape of the
  building complex less predictable this time, likely use more unconventional shapes and
  constructs, to attract more viewers. conventional buildings I think may be less attractive,
  since the building process is all my shorts are about." So a batch build is not a set of
  rectangular blocks on a street grid: give each its own whole-complex shape (spiral, cross,
  diamond band, tree, inverted ziggurat) and constructs qckit already has, above all `span`
  (cantilevers and halls over road cells, bridges, hanging rooms), `hollow`/`floorless`, empty
  map cells (" " or ".") for non-rectangular sites, and per-cell storeys for ramps and steps.
  The QC units themselves stay as they are. Batch 9's seven are the worked examples
  (`builds/qc_rope_walk.py` generates its map from a spiral; `qc_department_store.py`,
  `qc_herbarium.py` and `qc_royal_mint.py` compute theirs from distance to the centre).
- **Batch builds must be big, complicated and creative (user, 2026-11-22):** batch 5 was mostly lone
  landmarks (11k-32k blocks) and fell short of batches 2-3 (37k-83k). The bar and how to scale a
  single-object vote option up (a district around it, or the object itself as a mega-building): `quarterchunk-buildings` → "Scale bar for QC Shorts builds".
- **EEVEE is the default from batch 5 (2026-11-20, user: "it saves a lot of my power and the render
  quality isn't my channel's niche").** Full quality on Hanging Gardens: 1.83 s/frame (31 min) against
  Cycles' 3.32 (57 min). Three EEVEE-only fixes (`0b7ee50`): the ground is a 32x32 tile grid inside the
  clip range (one huge quad was dropped for ~1 frame in 16, showing the sky under the build: the
  "glitch" of the first trial); step walls lean their shading normals up (`WALL_LIFT`, else dark dashes
  on the dunes); the emission pass is bloomed and added back (`GLOW`, the lanterns' halo). Batch 4 and
  older stay Cycles: `render_batch4.sh` passes `--engine cycles` so the saved frames are reused (the
  batch 1-3 `resume_batch*.sh` predate the flag: add it before rerunning one). The frames folder is
  keyed on `EEVEE_VERSION` (qcshorts.py): raise it whenever bl_render's EEVEE look changes, or the
  old frames are reused. Changes to the baked meshes (qcmesh models, culling, textures, vision
  assets) need no bump: each frames folder holds a `mesh.key`, and qcshorts deletes that folder's
  frames and renders them again when the bake no longer matches (`9406f57`).
- **EEVEE first trial (`--engine eevee`, asked for 2026-11-18):** Blender 5.2's EEVEE on the
  2060 (qcshorts points GLVND at NVIDIA's EGL; without it headless EEVEE takes the Intel iGPU).
  About 1.4 s against 2.5 s a frame for Cycles on the same frames, plus ~4 s start-up. Looks close: a
  little harder shadows, less bounce light under eaves. Two things broke it at first, both fixed:
  the camera's 1:1e5 clip range z-fought the ground into grey-blue patches (EEVEE now clips at
  1 .. 60x the camera radius), and with persistent data on, hidden objects stayed as they were in
  the last frame (it is off for EEVEE, with a view-layer update before each render).
- A follow camera (close hook pulling back, framing the active area, easing out, pushing back in
  for the loop) was tried 2026-11-14 and **rejected**: "too much unpredictable movement and there
  are more time where I can't see the placement site". Any camera idea must keep the placement
  site in view the whole time and move predictably.
- **Round 2 (user-confirmed 2026-11-14; `--camera orbit --order weave --sound tok
  --no-labels` is round 1):** `--camera site` keeps the orbit's constant turn but glides its
  centre to each placement (Gaussian over past and coming sites, `--follow 0.5` s), holds at
  `--zoom 0.6` of the whole-build distance, holds the camera's height and tilts down to
  `--site-pitch 50` (lower, front buildings hid the work), widens only to keep the falling piece
  in frame, and eases back to the whole build for the finale so the loop closes. `--dry-run`
  prints the check: share of steps in frame throughout, and steps mostly hidden at landing
  (ray-marched past earlier units). Batch 2: 100% in frame everywhere; mostly hidden fell from
  33/28/24/56/47 (canal/cherry/civic/bazaar/foundry) to 6/0/22/32/26. A small label under the
  counter names what is going up ("Casting hall · floor 2"), held >= 0.9 s, roads shown as
  part of what they serve.
- One full turn over the video, light fixed to the camera, so the last frame runs into the first
  and the short loops. Opens on the finished building, dissolves to the empty plot, then builds.
- Every frame is a unique render (no holds), so a short costs its full length: about 2.6 s a frame at
  the default 24 samples (64 looked the same at 4.5 s). 26 s of video is about 30 min,
  42 s about 45 min, 2-3 GB of frames each. Overlay and sound are applied after rendering: re-running
  with the same look reuses the frames and re-cuts in a minute or two.
- The only number on screen is blocks placed, with a bar. `--title` is what the audience reads; never
  a file name. Text and building keep out of the zones Shorts covers (`SAFE_BUILD`).
- Pitch: 16 for one building (horizon behind the text); 24-28 for a wide quarter.
- Sound is one soft note per landing piece (no sea, birds or pad, as the user asked). Batches 1-2
  (`--sound tok`): every note the same wooden tok on an even microtonal climb. Default
  `--sound materials`: the voice is the piece's material from the `qcsfx.py` library (wood,
  stone, brick, glass, metal, plant, water, earth, cloth, light; `classify()` sorts block ids).
  User, 2026-11-14: "every sound currently in sfx works. this style of sound effects is good. but
  don't mix two sound effect together. make sure it is orderly, clean but not repetitive or
  dull." Then: "I only mean repetitive in terms of the same tone color. the pitch now is varying
  too much" (a phrased pentatonic melody was tried and rejected). So: **one voice per piece,
  never layered**; **one note at a time** (a note fades out over 60 ms as the next lands);
  **variety in tone colour only**: `qcsfx.pick` scores share x `SALIENCE` x prominence (the
  unit's share over the whole build's), so in a deepslate quarter the timbered bays knock like
  wood, copper roofs chime, glazed gantries tink; **pitch stays the even climb**, a fifth over
  the build. Roads play an octave down and softer.
  `--melody regions` (proposal, not a default; journal 2026-12-08, review #138): each shape (else
  building) plays its own short pentatonic phrase that closes on its home note as the shape
  completes; the homes still climb a fifth over the build, a repeated shape answers a step
  higher, a `--tint regions` region a step lower (`qcaudio.phrases`). It is the user's own
  request ("lyrical resonance", per *The Narrative of Building Order*), so the 2026-11-14 "pitch
  varying too much" ruling above holds only for `--melody climb` (batches 1-7). Batch 8 review clips have a `_regions` copy of each look. The user's answer (#138,
  2026-12-08): "better than previously. but currently it doesn't show strong regionality …
  each shape has its own sound traits (like higher pitch for some region, lower pitch for
  others, and can be given semantically too) combined with its own random texture" (T76).
  `--melody traits` (**the default from batch 8**: the user listened to the Town Hall A/B wavs
  and answered #148, 2026-12-09: "Yes, the shapes sound distinct"; T76,
  `qcaudio.region_traits` + `trait_phrases`; batches 1-7 render scripts pin `--melody climb`): each shape
  (a repeat cut's copies share one set, each copy a step higher) gets a register by its height
  on the build, ranked so a third of the shapes sit a fourth to a fifth low, a third in the
  middle, a third high (`BANDS`), a `--tint` region a band lower again (`DARK_BAND`); a seeded
  contour (rising, falling, arch, valley, rocking) and loudness (`GAINS`), its first note
  accented so each shape is heard to begin. The woven streets and yards have no register: each
  of their notes is a quiet step beside the shape's (`FOLLOW_GAIN`). Inside a shape the notes
  walk (two degrees, three where a run restarts); no jump is wider than `LEAP` (4 degrees):
  a new shape's first note and a swapped-in unit of another shape are pulled toward the note
  before. Town Hall: notes over 2-3 octaves (regions: about 1.5), widest jump 10 semitones
  (regions: 12). `climb` and `regions` are byte-identical to before.
  **`--sound varied` (default since 2026-11-16; the user listened the same day and put it on the cathedral):** the user, of the
  cathedral (470 of 538 notes the same stone clack, runs of 205): "its sound is too repetitive
  (since there are a lot of similar qc units) ... don't allocate sounds by how differently the
  units are in terms of block types. if similar types take over the majority, try to still
  divide them into more types, such as ones that have window and ones that don't, or simply
  divide spacially ... different sounds for each building in a complex." `qcsfx.allocate` starts
  from the material pick, then divides any tone colour on more than `CAP` (15%) of the notes, or
  `RUN` (4%, at least 12) in a row: by feature (windows, lamps, metal trim, planting), building,
  level, how glazed, storey, wing. Each family has further voices for this (`qcsfx.VARIANTS`:
  stone, pebble, slab, marble, flint; wood, block, log, bamboo; ...); the 10 confirmed voices are
  unchanged and stay each family's first. Windowed pieces tink like glass only where they are
  the fewer of their class: otherwise a build of glazed rooms turned 60% glass (tried). Only a
  feature changes a piece's family, so a timber village stays wooden. `--dry-run` prints the
  check (most-used voice's share, longest run, share of notes that change voice): the cathedral
  went 87% / 205 / 15% to 14% / 13 / 48%. `--sound materials` is batch 3.
  Check sound with `--audio-only --out
  out/shorts/_loop/sound/<name>` (audio.wav, seconds, no render): the user does not need a
  re-rendered video for sound changes. `python3 blender/qcsfx.py --audition
  out/sfx/library.wav` plays every voice family by family, then a short build in a stone quarter. `qcaudio.DONE_DELAY` (0.8 s;
  0.3 s until the user asked for it "delayed shortly after the last placement sound", 2026-11-14)
  after the last piece lands, the wooden tok plays a quick C-E-G-C arpeggio (`qcaudio.CHIME`), the last note ringing:
  the user asked for one simple rewarding sound at completion, nothing more elaborate. Same level in every video, no loudness normalising. `qcaudio.py` synthesizes it, no samples:
  Minecraft's sounds are Mojang's and can draw a claim. `--sound-only` re-makes just the soundtrack of
  a finished video in seconds (the picture is copied). Check sound by numbers; a person must listen.
- Portrait needs `sensor_fit = HORIZONTAL`: on AUTO, Blender puts the 36 mm on the longer side.

## How a build becomes steps (`qcsplit.py`)

A `.schem` has no unit boundaries, so they are recovered: lattice residue per axis, then a cell is
**enclosed** when its QC framework stands: >= 97% of the 92 blocks on its 12 edges (4 posts, 8
beams) are built (user, 2026-11-28: "identify a building unit by the framework blocks"; rooms measure
1.0, streets beside buildings at most ~0.9). Not by floors: a stairwell (qckit T35 stairs) leaves 3
of the floor's central 9 blocks, and a unit may have no floor at all. On all 33 QC schematics it
matches the old floor test except the cathedral close's nave roof space (beams, no posts) and two
canal-basin cells of the canal harbour, which are no longer rooms. A road is still found by its
floor: >= 40 of 81 blocks **and >= 5 of the central 3x3** (the centre test keeps the cornices in a
one-cell gap between two buildings from reading as a floor). Then **road** (a floor no
enclosed cell owns), **shell** (decoration within 2 blocks joins its unit) and **misc** (roof
cells, yards, one step per lattice cell, under 12 blocks merges into the nearest unit).

Meaning and order (`qcsemantic.py`, `--order semantic`, round 2, user-confirmed 2026-11-14): each unit is
tagged with its structure, role and material. The structure comes from the build script's qckit
`Plan` (`builds/<stem>.py`, its block owners aligned onto the schematic by the min corner; a
script's `NAMES = {"F": "Casting hall", "#": "Works street"}` names them, else the template
does); a bare `.schem` falls back to connected rooms, unnamed and unlabelled. One structure at a
time, bottom-up, each storey one continuous walk (far row first from where the camera will be,
entered from the end nearest the last piece); next structure = the nearest one on the far side;
spans (gantries, gatehouses, sky bridges: rooms over cells that are not their building's, plus
what stands on them) wait until what they stand on and land on is built; road, canal and garden
cells still weave in just before the unit they touch. `qcsplit.split(order=callable)` takes it.
When the order *is* the story, a script's `BUILD_ORDER = ["P", "A", "B", ...]` (map characters)
raises those structures first, in that order; the rest follow the builder's order
(`qc_copper_helix`: pavilion, then the towers lowest to tallest — it also took the dry-run from
44 mostly-hidden steps to 0, since the far side no longer goes up behind the near towers).

Puzzle order (`qcshapes.py`, `--order shapes`, **the default from batch 7**, user-confirmed
2026-11-28 from Town Hall clips in `out/shorts/_loop/shapes/`; source: the vault essay "The
Narrative of Building Order"): each structure is cut into shapes, at least 16 in all (essay rewrite 2026-12-06: "more than 15"),
none over 20% of the units (jitter included), by templates over its own plan box (stripes, grid, toothed stripes = lock and key, L-shells
from a corner, core + rings, diagonal bands; a slim tower is cut by height). Shapes go up farthest
from the camera first, each in its own process, never the same twice running (storeys, columns,
spiral, rising wave, centre out, edges in). ~8% of boundary units go to the neighbouring shape;
swaps of up to 5 steps (only when the one going later is no farther from the camera and no lower).
A last pass holds back any unit that touches nothing built, or whose cell below isn't built yet.
`--shapes-tries 8` tries seeds of the build's name and keeps the fewest hidden placements. Cost:
a puzzle leaves some shapes to fill in behind finished ones, so batch 6 measured 180 mostly-hidden
steps over 7 builds against semantic's 97 (dry-run `camera site` line). A script's `BUILD_ORDER`
is not used by shapes (user, 2026-11-28: "shapes can ignore"). Batch 4-6 scripts pass
`--order semantic`; pass it to re-render any of them. Batch 6 was rendered semantic (2026-11-29) and stays so. **Every Short
in batch 7 and later uses shapes** (user, 2026-11-29: "use shapes for all in the next batches").
A new `render_batch<N>.sh` must not pin `--order semantic`, and before a batch render, check its
script's flags against the current defaults.

**Batch 8 order changes (asked for 2026-12-07, #122-#125, from the essay's rewrite of 2026-12-06;
built on main behind flags, default off).** Confirmed from the Town Hall clips (user, 2026-12-08,
#132): "the 8 ones are all acceptable, and can be used alternated to enhance variation". So batch 8
**rotates the looks across its Shorts**, chosen per Short in the batch script, weighted: `all`,
`tetris` and `tint` most ("the best orderly sense … a feeling of solving a puzzle"), then `real`
and `chess`, then `boxes` and `chess_high`, `swaps` least ("leaves the main building empty too
long"); the high camera is "generally good". The flags stay off by default, so `render_batch7.sh`
and older film as before. With **any** of them on (`qcshorts.batch8_flags`), the boundary jitter
never splits a shape in two (`jitter(whole=True)`, T72): one shape, one clear part.
- `--swaps capped` (#122: "yes"): swaps reach 4 steps (was 5), chance 0.3 (was 0.6), and at most 2
  swaps trade units between any one pair of shapes (`swap_near(shape_of=, pair_cap=)`; swaps inside
  one shape are free). The physics pass and the camera rule for swaps are unchanged. Dry-run prints
  swaps between shapes and the most per pair. Batch 7 measured up to 3 per pair with `wide`.

- `--cuts nine` (#123: "a tetris, b chessboard, c boxes"): three more templates, each cutting a
  structure into copies of one shape (`qcshapes.REPEATS`, `_repeat_cut`): **tetris** tiles the
  plan with 2-3 tetromino kinds (always L, which tiles any 2x4, plus 1-2 of I/O/S/T; short
  randomized searches, a leftover square joins the tile it touches) scaled 1-3 cells a square;
  **chessboard** cuts equal squares, dark squares of a tier first, then the light ones;
  **boxes** cuts equal boxes that stack into the structure's box, a layer at a time in rows like
  crates. Tall structures are cut in tiers, lower tiers first. The copy size is searched: at least
  the structure's quota (so 16+ shapes hold), copies whole, none over the cap, not long and thin.
  A structure that takes no copy size falls back to one of the six (dry-run: "(no fit: ...)").
  The copies of one cut are one item of the order: they go up back to back, all in one process
  (one local way, so the repeat shows), not jittered, and the next copy is the farthest from
  where the camera is *now* (ordering a whole suite at its start, when it was 3/4 of Town Hall,
  hid 68-71 steps as the orbit turned). `--cuts tetris|chessboard|boxes` forces one cut wherever
  it fits, for review clips. Town Hall dry runs (hidden steps of 312, batch 7's six cuts: 28):
  tetris 8, chessboard 13, boxes 34, nine 16; 18-21 shapes, largest 9%. With `nine` the pick
  keeps only seeds that got a repeat cut (T72; dry run marks the others `*`), trying up to 4x
  `--shapes-tries` seeds until one has; if none does it says so and keeps the least hidden. On
  some builds that costs visibility (Museum: the one seed with a cut hides 61 steps, the best
  without 26), the price of the look.

- `--repeat-camera high` (camera **proposal** for the repeat cuts; the user asked "can you also
  propose camera changes to make them see from above, so they become clear?" and will judge it
  from a clip, since the essay calls camera variety risky): the site camera, unchanged in target,
  distance and turn, cranes up to `--repeat-pitch` 65 over about a second (`REPEAT_EASE`) while a
  repeat cut's copies go up, holds there, and comes back down the same way. One rise per repeat
  cut (dry-run prints the count), never during the open, finale or town. It is only a pitch:
  the site stays the look point, so it stays in frame (tested). Seeds are tried with it on, so
  the pick counts its hidden steps. Town Hall, hidden steps of 312 without / with:
  tetris 8 / 3, chessboard 13 / 1, boxes 34 / 7 (100% in frame in both).

- `--stages real` (#124: "3 of 7"; batch 8 will use it for 3 Shorts and puzzle for 4, chosen
  per Short in the batch script): the shapes go up in three stages, each still shape by shape and
  farthest first: (1) the ground storey and foundations of every structure (the lowest storey of
  each, plus the roads woven in), (2) the frameworks of every unit above (`qcshapes.on_frame`: a
  unit's blocks on its cell's 12 edges, the posts and beams the split recognises a unit by), one
  step per shape, placed where its last member may stand, (3) the rest of those units (walls,
  floors, ceilings, decoration) and the roofs and yards, then the floors and ceilings of hollows
  beside the walls round them. `qcshapes.restage()` turns the split into these steps (a unit
  above the ground becomes a frame part and a fill part; every block still once). Town Hall: 328
  steps, 49.7 s (puzzle 312 steps, 47.7 s; one framework step per shape kept it from 67 s). The
  dry-run's hidden count treats frames as cover, which once every frame stands is most sight
  lines: 74 of 328 hidden, but 5 if the frames' thin posts and beams are not counted (the dry
  run prints both). Seeds are picked on the second (T72), since a step seen through a frame is
  seen: Town Hall seed 3, 2 hidden past the frames.

- `--tint regions` (#125: "b"; `qctint.py`): about a third of the shape groups (a shape, or a
  chessboard colour or tetromino kind of a repeat cut) swap their main fill families (each at
  least 25% of the group's tintable blocks) for a near colour: stone bricks to polished andesite,
  tuff, mossy bricks or andesite; oak to spruce, birch or jungle; a terracotta or concrete to the
  next shade; copper to the next weathering (`qctint.NEAR`). Never changed: a unit's framework
  (its cell's 12 edges), glass and anything outside `qctint.FAMILIES` (logs, lanterns, modded
  blocks, chiselled trim). The block state is kept (stairs, slabs, walls, fences keep their shape)
  and a variant must have every form the group uses (tuff has no stairs in 1.20.1, polished
  andesite no wall). Seeded by the build's name. The Short films the tinted blocks (a new frames
  folder, the digest holds the blocks) and every non-dry run writes `<name>_tinted.schem` beside
  the original `.schem` (the source, or the one the script wrote in the game's schematics
  folder; missing: it says so and only films): same size and offset, checked block by block
  against the film first; the original is only read. Handover: `//schem load <name>_tinted`.
  The town finale (T72): a lot listed in `town.json`'s `"tinted"` is shown as its twin
  (`qctown.source`), so the town matches what was posted. A twin alone does not count (the
  review clips wrote `qc_town_hall_tinted.schem` for a lot published plain): **once a tinted
  Short is posted, add its name to `"tinted"`** (a tinted render prints this reminder).
  Town Hall: 5 of 16 groups, 11,262 of 67,471 blocks (bricks to granite / polished granite,
  spruce to dark oak / oak).

Round 1 order (`--order weave`, user-confirmed 2026-11-14): each building bottom-up,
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
- `create:framed_glass` draws from Create's connected sheet (`framed_glass_connected`, 8x8,
  CTType OMNIDIRECTIONAL), as in the game: a wall of it is one window framed round the outside,
  not a grid of little frames (user, 2026-11-17: "can we make the glass connected so it looks
  better in the video?"). Create's mapping is in its code, so `qcmesh.CREATE_CT` lists sheets by
  texture and `create_ct_index` ports `AllCTTypes.OMNIDIRECTIONAL`; a neighbour connects when it
  is the same block and the block in front of it is not. It ignores build order (glass of one
  window lands in one step). `vision/` previews still draw the plain tile (no CTM).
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
