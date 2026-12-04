# 20 changes to make the QC Shorts more popular

Proposals, not decisions: only the three accepted below (1, 10, 12) are in `qcshorts.py`. Each has a demo
clip (a toy isometric building drawn with PIL, with sound), made by
`python3 blender/qcshorts_ideas.py` and saved to `out/shorts_ideas/NN_slug.mp4`. All 20 play
back to back in `out/shorts_ideas/reel.mp4` (2 min 48 s). Most clips play **NOW** (today's look),
then **PROPOSED**.

They are written to keep what was already settled in `.claude/skills/qc-build-film/SKILL.md`:
the placement site stays in view, the camera moves predictably, one sound per piece at an even
pitch climb, and the short still loops. Where one bends a rule (for example, text other than
the block counter), it says so.

Shorts are ranked mostly on two numbers: how many viewers **stay rather than swipe away** in
the first seconds, and **how much of the video they watch, rewatches included**. Changes 1-9
target those two. 10-13 give people a reason to comment, follow and come back. 14-17 cover
packaging and reach. 18-19 make each Short look different from the last. 20 is how to tell
which changes worked.

**Accepted (user, 2026-11-18): 1, 10, 12** — marked ✅ below. Built behind flags the same day
(`qcshorts.py --open rewind --town blender/town.json --vote A B`; see the `qc-build-film` skill,
round 5); confirmed from the review render on 2026-11-18 and passed by every batch script since
batch 4.

## Hold the first 3 seconds

| # | Change | Why | How, in this pipeline | Demo |
|---|---|---|---|---|
| 1 | ✅ **Rewind cold open.** Replace hero 1.6 s → dissolve → bare plot with the finished building *un-building itself* in about 1 s, pieces lifting off in reverse order, then the build starts. | The analytics drop is at seconds 2-3, on the bare plot. A rewind moves from frame 1, shows the end result, and turns the dissolve into a promise. | `--open rewind`: reverse the step list over `--hook` seconds, using the settle curve in reverse (lift and fade). Same camera, so the loop still closes on the hero. | `01_rewind_open.mp4` |
| 2 | **Ghost of the finished build.** Draw unplaced units as a faint glass outline the whole time. | Viewers can see how far there is to go, and each piece fills a visible gap. It also fixes the "one tile on an empty field" look. | `--ghost 0.12`: an extra pass of all unplaced unit meshes with a transparent emission material (as with the cage in `qcfx`). Raise `qcfx.VERSION`. | `02_ghost_outline.mp4` |
| 3 | **A hook line in second 0.** "37 rooms. One at a time." in large type, with the name smaller under it. | The name ("Market Row") does not say what is about to happen. A ≤6-word promise does, before the thumb moves. Bends the "one number on screen" rule for 2 s only. | `--hook-line "..."` or generated from the plan (`N rooms`, `N buildings`), drawn in `_title`. | `03_hook_line.mp4` |
| 4 | **Speed ramp, shorter cut.** Ease in, rush the middle, slow down for the last landmark pieces; aim at 25-30 s instead of 40-45 s. | A share watched (and loops) counts for more than length. The middle of a build is the dullest part, and the topping-out deserves time. | Weight `step_frames` by a curve over build progress (`--ramp 0.7`) on top of the road/misc weights. Every frame is still a unique render, so this also cuts render time. | `04_speed_ramp.mp4` |
| 5 | **Land on a beat.** Snap each landing to a steady grid (for example 150 bpm eighth notes). | The `varied` sounds already sound good. Evenly timed, they make a rhythm, and rhythm is what holds ASMR/satisfying viewers. Pitch rules unchanged. | Quantise each unit's landing frame to `round(fps*60/bpm/2)` in `step_frames`; `qcaudio` already places notes at landings. | `05_beat_grid.mp4` (listen) |

## Reward watching to the end

| # | Change | Why | How | Demo |
|---|---|---|---|---|
| 6 | **Dusk falls, lights come on.** The sun sets during the build; at the last piece the windows and lamps light up in a wave, with the chime. | Today the last frame looks like the first. A visible payoff at the end gives a reason to stay, and the lit night shot makes a strong cover. | Animate `bl_render.set_world` from `golden` to `dusk` over the build; lamp/glass emission keyframed per unit by distance. Ease back to golden in the last 0.5 s so it loops. | `06_lights_on.mp4` |
| 7 | **The finished build comes alive.** In the finale, windmill sails turn, chimneys smoke, water moves, a cart rolls down the road. | 6 s of a still model is when people swipe. Motion makes it read as a place. | Per-template hooks: sails from `qc_windmill_farm`, smoke particles (`qcfx` puff, looped), water UV scroll. Finale only, so the build is unchanged. | `07_alive_finale.mp4` |
| 8 | **Show the scale.** A tiny generic figure (not Steve) on the road, ringed once: "each piece = a 9×9×9 room". | People in the feed can't tell this is huge. Size is what impresses. | One small mesh at the plaza in the finale + a one-off label. | `08_scale_figure.mp4` |
| 9 | **Before/after wipe.** In the last 2 s, a wipe across the frame between the bare plot and the finished build, then the loop. | Before/after is the frame people screenshot and share, and it sums up the video in one image. | Composite: the first build frame vs the hero frame, both already rendered. No extra render. | `09_before_after.mp4` |

## Make people follow and come back

| # | Change | Why | How | Demo |
|---|---|---|---|---|
| 10 | ✅ **One growing town.** Every Short is a new lot in one shared map (Cape Haven already exists). End by pulling back to the whole town with "building 12 of the town". | A serial with an end state gives a reason to subscribe. One-offs don't. | A town plan of lots; the finale's pull-back renders the previous builds as low-sample static meshes (rendered once per episode). | `10_growing_town.mp4` |
| 11 | **Series branding.** The same badge, colour, numbering ("QC TOWN #12") and title spot on every Short and its cover. | Shorts shows a channel's videos next to each other. Recognisable episodes get binged. | A fixed badge in the overlay layer; the number comes from the town plan. | `11_series_badge.mp4` |
| 12 | ✅ **Vote on the next build.** The last 2 s: "What goes next door? A: clock tower  B: market hall — comment A or B." The next Short builds the winner. | Comments help ranking, and a one-letter answer is easy to type. Voters come back to see what won. | Ghost silhouettes of two candidates on the neighbouring lots (as in 2), one text card. | `12_next_vote.mp4` |
| 13 | **Hidden gold block.** Frame 1: "One gold block is hidden in this build. Spot it?" Ring it in the very last frames. | Rewatches count as views, and people post where they found it. | Swap one unit's accent block for `minecraft:gold_block` in the *render only* (behind an env flag, as with stand-ins); remember its cell for the ring. | `13_gold_block.mp4` |

## Packaging and reach

| # | Change | Why | How | Demo |
|---|---|---|---|---|
| 14 | **Grade for phone screens.** A final pass with more contrast and colour, light unsharp mask and a soft vignette. | Golden-hour haze looks grey at feed and thumbnail size. Videos that stand out in the feed get tapped. | One `ffmpeg` `eq`/`unsharp`/`vignette` filter at the cut, or a PIL pass before the overlay. Seconds of cost, no re-render. | `14_phone_grade.mp4` |
| 15 | **A designed cover frame.** `qcshorts` also writes `cover.png`: the finished build (or the lit night shot from 6), tight, with 2-4 big words. Set it on upload. | The shelf, search results and channel page all show the cover. Left to chance, it is often a bare early frame. | Reuse the hero frame + the overlay fonts. | `15_cover_frame.mp4` |
| 16 | **Searchable title and hashtags.** "This Minecraft town builds itself, one room at a time"; the name and stats go in the description; 3-5 hashtags. | Nobody searches "Market Row". People do search "minecraft build timelapse / satisfying / builds itself". | `qcshorts` writes `upload.txt` from the plan (rooms, buildings, blocks, title template). | `16_search_title.mp4` |
| 17 | **One render, three platforms.** Re-cut the same frames for TikTok and Instagram Reels, whose buttons cover different strips, plus 30 s and 15 s cuts. | Three times the audience for no extra render. The short cuts also act as a length A/B test. | `--platform tiktok/reels` sets the safe zones (`SAFE_BUILD`) for the overlay; `--clip`-style re-cuts with the speed ramp. | `17_three_platforms.mp4` |

## Make each Short different

| # | Change | Why | How | Demo |
|---|---|---|---|---|
| 18 | **Weather in the finale.** Matched to the build: snow on the alpine village, petals in the cherry gardens, rain on the canal. | Five builds in one light start to look alike in a feed. A mood per Short makes each one recognisable. | A particle layer in the finale + a snow material mix on top faces. Finale only; the build seconds are unchanged. | `18_weather.mp4` |
| 19 | **Cutaway.** For 2 s before the loop, slice the front half away to show the furnished rooms. | "What does it look like inside?" is the question every build Short gets. | A boolean/clip plane sweeping in the finale; needs builds with interiors (`minecraft-interior-design`). | `19_cutaway.mp4` |

## Keep what works

| # | Change | Why | How | Demo |
|---|---|---|---|---|
| 20 | **Measure, change one thing per batch.** Log every Short's settings beside YouTube's *viewed vs swiped away*, kept-at-3 s and average % viewed; change one setting per batch and keep the winner. | That is how the opening fixes were found (rounds 1-3). Doing it every batch tells you which of 1-19 actually help. | `report.json` already records the settings; add a `shorts_log.csv` with one row per published Short and the analytics pasted in. | `20_measure.mp4` (numbers are illustrative) |

## Suggested order

Cheapest first, and the ones aimed at the measured drop at seconds 2-3:
**1, 2, 3, 15, 16** (no new rendering, or very little), then **4, 6, 14**, then the series
work (**10, 11, 12**). Test one per batch (20).
