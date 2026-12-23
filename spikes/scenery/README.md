# Scenery spike, 2026-12-22

Can AI make the scenery for a Hollow Knight-style side-scroller, and can a script put it together
so the depth holds up as the camera moves? Tested for Kris on the Yamuna riverbank, then on Gokul
village, a scene nothing was tuned on, with Gemini's image model (Nano Banana) for the painting and
the kit, and Gemini Omni Flash 1.2 in Google Flow for the moving versions. `scenery.py` is the day's
hand work made into one tool; `preview.html` is the playable page it writes.

## Files

- `scenery.py`: the tool (`python3 scenery.py --help`).
- `preview.html`: the page `build` fills in.
- `examples/riverbank/`: the riverbank carved from its painting's clip: the scene file, the cards
  `carve` drafted, and `pieces/pieces.json` (the kit's cuts and names).
- `examples/riverbank_layers/`: the riverbank rebuilt from its five layers, with the same kit.
- `examples/gokul/`: Gokul village, from its layers and its own kit.

The images, clips and the hero's frames (`hero.json`, from the animation spike) are Harsh's and
aren't in the repo, so the examples don't run on their own: they are the record of every choice made
for each scene, and with the images beside them `build` and `check` remake the scenes.

## What was found

| Test | Result |
| --- | --- |
| A target painting of the scene | Right style and mood first time; a strong reference to match against |
| A kit sheet of 8 pieces | Clean, one style, matching the painting; cut by script |
| The video model on the kit sheet | The tree swayed and dropped leaves; rocks, pot and post stayed still: living props |
| The video model on the whole painting | Water, sparkles and leaves moved, camera still (4 px over 8 s): a living backdrop loop. A clip with a camera move zoomed in: an opening shot, not a backdrop |
| Clips at 9:16 | The scene was cropped and reframed; set 16:9 every time |
| Clips as loops | They don't loop by themselves; a 1-second blend hides the seam |
| Props on a backdrop with its ground painted in | The props slid over the grass: the ground moved slower than they did |
| Scrolling the backdrop row by row | Trees sheared: upright things must move as one piece |
| Cards at one distance each, water row by row | No sliding, no shearing, checked with the camera 800 px along |
| Cloud outlines joined to the tree tops | They moved with the far bank and left dotted ghosts in the sky |
| Haze on the kit trees but not the far bank's own trees | Things at one distance looked different: haze must go by distance |
| Kris in front of a dark trunk | He nearly vanished; a soft light rim fixed it; the contrast check flags the spot |
| Pink fringe on kit outlines | The soft outline blends into the key colour; a despill of the outer band fixed it |
| The video drawn straight onto the page | Black flashes whenever the video had no frame ready; frames, not video, fix it |

## The rules

The camera looks sideways. A screen row y between the horizon row H and the ground row G is a
distance, and its scroll speed is s(y) = (y - H) / (G - H): the ground the hero walks on scrolls at
1, the horizon at 0, foreground faster than 1.

1. **A card is at one distance and moves as one piece.** Anything standing up belongs to exactly one
   card. Only a flat card (water, a floor seen at an angle) scrolls row by row, and only if nothing
   upright is painted into it.
2. **A prop takes the speed of what it stands on**, and its size scales with that speed.
3. **Whatever a nearer card hides must exist on a farther card**, or moving the camera opens a hole.
4. **Outlines and reflections belong to their object's card.**
5. **Haze goes by distance**, the same for a card and every prop at that distance. Foreground nearer
   than the play plane is dark and blurred.
6. **Every piece is cleaned of the key colour**, the outer band despilled, not only the see-through
   pixels.
7. **Living scenery is frames, not video**: blended at the seam, or played forward and back. The
   clip is stabilised before the frames are cut, and only the moving part may move: the check
   measures the base (the post, the trunk) across frames.
8. **The play area stays readable**: the hero has a light rim, and nothing dark and busy stands where
   he walks.

## Who does what

| Step | Who |
| --- | --- |
| Cutting kit pieces, cleaning edges, making layers tile, blending loops, carving a painting into cards when only one exists | Script |
| Holes, seams, upright things in a flat card, props floating off their surface or moving at the wrong speed, the hero's contrast, key colour left | Script (`check`) |
| Naming the pieces, reading rows off the grid, placing props, choosing distances, judging the mood against the target painting | The agent, from the contact sheet, the grid and the two-camera shots |
| Haze, fog, rim and light strength | Defaults, then the tweak panel |
| Whether it feels like the place | The person, on the dev build |

## Second test: layers, and a scene nothing was tuned on (same evening)

Harsh made the riverbank's five layers and a Gokul village set (the painting, four layers, a kit
sheet) with the image and video models. The video model came back with most layers as sideways
pans. That turned out to help: a pan of something at one distance lines up into one strip much
wider than a frame (`stitch`), so a layer needs no mirroring and repeats far less, or not at all.

| What | Result |
| --- | --- |
| Riverbank: sky, far bank, water, ground layers | Clean; stitched to 3065, 3663 and 2659 px wide strips; the water's clip was still, so it became a loop |
| Riverbank: hills layer | Came with a grass meadow in front, which the prompt ruled out; cropped above it |
| Gokul: the hut row | Came back as half-timbered European cottages: rejected in review, the hut card carved from the painting instead |
| Gokul: the painting's pan | Has depth inside (the banyan moves faster than the huts): `stitch` flagged it; usable, but its sky came out in blocks |
| Gokul: sky layer | None came; `sky` made one from the painting's own colours, with the sun drawn whole |
| Gokul: distant silhouettes | Drawn purple, a colour nowhere in the painting: the palette check flagged 95%; tinted toward a dusk brown from the painting |
| Gokul: kit | Clean, but drawn in daylight: graded with the scene's dusk light, and so is the hero |
| Both scenes | Build, pass every check but the hero's contrast at one spot each (a dark post, a dark well), which the light rim handles |
| Living props (Gokul's oil lamps, the riverbank's swaying tree) | Harsh saw the lamps wobble; no check had looked at a living prop's frames. The kit clips drift and slowly zoom: the lamp's base slid 44 px and it grew 27% across 16 frames. Frames are now cut from a clip stabilised to its first frame (features matched, a similarity fitted with RANSAC so the moving flame is ignored), and a check measures the base: under a pixel now, and only the flame moves |

**What I still did by hand** (the agent's work in Ludwright, all of it parameters in the scene file,
no pixel editing):

| Riverbank from layers | Gokul |
| --- | --- |
| Named which clip is which layer | The same, and rejected the hut row as off-style |
| Scale per layer: the far bank by its trees (3x the hero, at its distance), the hills smaller than the far bank, the water squashed to 0.23 | Scale and rows read off `grid`: the huts' front edge, the sky's end |
| Cropped the hills above the meadow | Tinted the silhouettes; chose the dusk light colour |
| Placed the props | Placed the props |
| First guessed card offsets: six props floated and the sky showed in two gaps; the checks caught both, and cards are now placed by the line where they meet a neighbour, which the tool measures | - |
| Moved a tree out of where the hero walks (the contrast check) | - |

**What the tool learned from the new scene**: `stitch` and `sky`; placing cards by meeting lines;
a gap check (sky showing below where the farthest card stands); seams checked only on cards that
repeat in the level; the sky picker measuring the sky relative to itself (a dusk sky is far more
saturated) and from the brightest pixels at the top (a canopy can fill the top-left); large
enclosed sky patches; a palette check against the target painting; `tint`; a scene `light`
that grades props and the hero; and, after Harsh caught the lamps wobbling, clip stabilisation
before cutting living pieces and a check that their bases stay put. That check was missing because
nothing had been planted to test it: the scenery skill's evals need a planted wobbly prop. A first new scene finding six or so gaps is expected; the test of
the next scene is whether it finds fewer.

## The prompts (second test)

Harsh ran these through the image model and the video model; the video model gave most layers back as
sideways pans, which `stitch` turned into strips.

**A layer**, with the area's target painting attached, once per layer:

```
Same style, palette and light as the attached painting. Draw ONLY the [LAYER] of this scene, as one
wide strip (21:9 if you can, otherwise 16:9) whose left and right edges match exactly, so it repeats
sideways without a seam. Everything that isn't [LAYER] is flat magenta (#FF00FF). Nothing from nearer
or farther in the scene. No characters, no text.
```

The riverbank's five:

1. sky and clouds. This one fills the whole strip: no magenta, no hills or trees
2. distant hills with the tiny temples on them, along the lower half. The sky is magenta
3. far riverbank: its strip of grass with the kadamba trees, bushes and cows standing on it, its
   front edge running straight across near the bottom. Sky and hills are magenta
4. river surface: flat blue water filling a band across the middle, with horizontal ripples and a
   few sparkles. No reflections, no lotus, no banks
5. grassy bank where the hero walks: a band along the bottom third with a natural grass edge on top.
   Short grass and a few small flowers only: no trees, rocks or objects

Gokul's four:

1. sky. Fills the whole strip: no magenta
2. distant village rooftops and trees as soft silhouettes, along the lower half. The sky is magenta
3. row of huts along the far side of the lane, standing on one line near the bottom. Everything else
   magenta
4. lane where the hero walks: packed earth with a few pebbles and grass at the edges, along the
   bottom third. No objects standing on it

**Gokul's target painting**, with Kris's reference sheet attached for style:

```
Match the art style of the attached image exactly: hand-drawn 2D game art, flat colours with one
shade tone, clean dark outline, no texture. Do NOT draw the boy.
A wide 16:9 side-view game scene: a lane in Gokul village at golden dusk. Mud-walled huts with
thatched roofs and painted doorways, a big banyan tree, a well, clay pots, oil lamps glowing. The
lane runs left to right as flat walkable ground in the lower third. Warm orange sky. No characters,
no text.
```

**Gokul's kit**, with the Gokul painting attached:

```
Same style and palette as the attached scene. A sheet of 8 separate objects on flat magenta
(#FF00FF), evenly spaced, not touching: a banyan tree, a stone well, a stack of clay pots, a
haystack, an oil lamp on a post, a tulsi planter, a wooden cart wheel, a low bush. Side view, light
from the left, no shadows, no text.
```

To try in the skill's templates (not tested yet): name the architecture again in the hut layer
itself ("mud-walled huts with thatched roofs, not timber-framed"), since the painting alone didn't
hold it; say "nothing in front of the hills" outright in the hills layer; and fall back on `sky`
when a sky layer doesn't come.

## Two ways in

**Layers (preferred, tested in the second test):** a target painting, then each layer as its own
wide strip, one distance per layer: sky; distant hills; the far bank or a row of huts; the water;
the ground the hero walks on. The video model usually pans across a layer: `stitch` lines the pan up
into one strip and flags depth inside it. `layer` keys a strip out of magenta, cleans it and checks
its seam. When no sky layer comes, `sky` makes one from the painting's own colours.

**Carving (the fallback, tested):** when only one painting or one clip of it exists, `carve` splits
it into a sky card (the gaps behind the far bank filled row by row), a far card, a flat card, a near
card and a ground card, from rows the agent reads off `grid`. It can't split hills from the trees in
front of them, or continue a cloud the trees hid, without guessing; separate layers can.

## The riverbank, rebuilt with the tool

```
python3 scenery.py grid loop/000.jpg --out grid.png             # read the rows off this
python3 scenery.py carve loop/ --out . --crop 336:856 --mirror --top -174 \
    --far-row 392 --flat-rows 392:500 --near-rows 494:540 --ground-rows 524:594 --every 3
python3 scenery.py pieces kit.mp4 --out pieces --clip kit.mp4 --frames 0:96:6
#   name the pieces in pieces/pieces.json, looking at pieces/pieces_sheet.png
#   write riverbank.scene.json: the cards from cards.draft.json, props, foreground, atmosphere
python3 scenery.py build riverbank.scene.json --out preview
python3 scenery.py check riverbank.scene.json --shots shots
```

`loop/` is the backdrop clip blended into a 4-second loop, the way `scenery.py loop` does it. `check` passed
everything but one flag: the hero's contrast is lowest at world x 180, in front of the dark trunk,
which is the spot found by eye.

The tool's own mistakes, found and fixed while rebuilding: a flood fill for the sky leaked into the
pale hills (now chosen by the sky's own hue and brightness); two pieces merged and one split (now
grouped tighter, with overlapping bits joined); the fringe measure missed dark pink (now measured by
hue in the outline).

## Gokul, built from layers

The same tool on the new scene, in order:

1. `grid` on the painting, to read its rows: the horizon, the ground the hero walks on, the huts'
   front edge.
2. `stitch` on each pan: the lane lined up into a 4149 px strip and the silhouettes into 3953 px;
   the painting's pan was flagged (mismatch 14, over the limit of 12: the banyan moves faster than
   the huts).
3. `layer` keys the silhouettes and the lane out of magenta.
4. `sky` makes the sky card from the painting, since no sky layer came.
5. `carve` cuts the hut card from the painting's stitched pan, after the hut row came back as
   cottages.
6. `pieces` on the kit sheet, with `--clip` so the two oil lamps get stabilised frames; the names go
   in `pieces/pieces.json`.
7. `gokul.scene.json`: each layer's scale, the cards placed where they meet, the silhouettes tinted,
   the dusk light, the props on the lane.
8. `build`, then `check --shots`.

## The scene file

```
{"name", "view": {"width", "height"}, "ground", "horizon", "level_width",
 "hero": {"file", "height", "start"}, "haze": {"colour", "per_depth", "max"}, "base_colour",
 "pieces": "pieces/pieces.json", "scales": {"tree": 3.0, ...},   # heights, times the hero's visible body
 "real": {"hero_cm": the hero's real height, "as": {"tree": "banyan tree"}, "sizes": {...}},
 "cards": [{"id", "image" | "frames", "top" | "solid_top_at" | "solid_bottom_at", "speed" | "stands_at",
            "flat", "feather", "crop_rows", "crop_cols", "key", "scale" (or [across, down]), "tint",
            "tile_blend", "known": {"object": "door", "px": its height in the card's image}}],
 "props": [{"piece", "x", "on": card id, "base": screen row, "flip", "living", "walk_top"}],
 "foreground": [{"piece", "x", "depth": over 1, "flip"}],
 "atmosphere": {"fog": {"y", "alpha", "after"}, "pollen", "shafts", "rim"},
 "light": {"colour", "amount"}, "palette_from": the target painting}
```

## In Godot

- Each card is a Parallax2D: scroll_scale is its speed, repeat_size its tile width.
- Each prop is a child of its card's Parallax2D, so it can't drift off its ground: rule 2 by
  construction.
- A flat card is a shader that scrolls each row at its own speed; the water's ripples and sparkles
  can be the shader too.
- Living props are frame sequences (AnimatedSprite2D), from the video model's clips cut by script.
- Haze, fog and rim are values in the tweak panel. No video in the game: Godot 4 plays only Ogg
  Theora natively, and frames and shaders are lighter.
- Movement stays smooth only if nothing snaps to whole pixels: leave Godot's 2D pixel snapping off
  (Snap 2D Transforms to Pixel, Snap 2D Vertices to Pixel) for painted art, turn physics
  interpolation on, and let the camera ease after the hero with a lookahead that eases too.

## Smooth movement (after looking at Ori and the Blind Forest)

The preview rounded each card's position to whole pixels. Measured in Chrome with the hero running
in Gokul: the sky (speed 0.06) stood still in 73% of frames and then jumped a pixel, the silhouettes
stepped 0 to 2 px, and props shimmered up to half a pixel against the card they stand on. With
fractional positions the sky glides 0.1 to 0.4 px every frame and props hold exactly.

The camera trailed the hero by 45 px, so he ran toward the edge of the view. It now leads where he
runs (51 px of extra view ahead), and the lookahead eases, so a turn glides instead of whipping the
view round; it accelerates no harder than before (99th percentile 19 px/s per frame, was 22). A
spring that matched the hero's speed was tried first and rejected: it copied his quick starts and
stops, and jolted more. Light shafts now sit in the world at a depth instead of on the screen.

## Sizes against the real world (23 December)

Shown Krish at 80 px tall on Gokul's target painting, Harsh saw at once that he looked like a shrunk
child: the painting's clay pots were as tall as him. The pots are 45 to 70 px tall at 1080p, and a
water pot is about a third of a five-year-old's height, so the painting is drawn for a hero about
190 px tall. Nothing checked sizes against the real world; the eye did.

- **Every size goes against the hero's real height,** given in the scene (`"real": {"hero_cm": 110}`
  for Krish, a five-year-old) and taken from the style guide. `sizes.json` holds approximate real
  heights for what scenes have held so far, ranges wide on purpose.
- **A prop's scale is times the hero's visible body, not his frame.** Krish's frames are 133 px tall
  in these scenes and his body 117 px, so every prop drew 14% bigger than its number said. The tool
  now measures the body from his frames.
- **The check** sizes each prop by what it is (its piece name, or what `"as"` says it is) and each
  card by a known object in it (`"known"`: a door, a cow, with its height in the card's image) at
  that card's distance. Inside the range passes; up to a quarter outside is a REVIEW for the agent;
  further out is a FLAG, with the scale that would fit.

| Scene | What the check found |
| --- | --- |
| Gokul | Every prop real-sized (pots 104 cm, lamp post 110, well 116); the cart wheel a little small (82 cm, REVIEW); the hut door 135 cm (REVIEW: low, but a village hut's door can be) |
| Riverbank, from layers | The far bank is half the size its distance needs: its cows come out 64 cm (FLAG, scale the card about 0.55, or stand it nearer the horizon); the swaying tree is 264 cm, a kadamba is 8 to 25 m (FLAG: a real one rises out of the frame, so it becomes a card) |
| Riverbank, carved | The tree 330 cm (FLAG, as above); the clay pot 50 cm (REVIEW: a large pot, or too big) |

What makes a world feel big is real sizes: trees that rise out of the frame and an asura that
towers over the hero, not a hero shrunk next to the pots.

## Not proven yet

1. Placing props automatically from a level's grey-box layout: every prop so far was placed by hand.
2. A third scene with fewer tool fixes than Gokul needed: that is when the tool can be called done.
3. Layer generation that stays on style and on brief: one of nine layers drifted (the cottages), one
   added what it was told not to (the meadow), and a sky layer didn't come. The review and the
   fallbacks covered all three; a retry loop with the reason in the prompt should cover most.
4. The contrast check's threshold, and the palette check's for single pieces (a terracotta pot is
   off the riverbank's palette and fine, so pieces get a review note, not a failure).
