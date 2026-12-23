# The run test, 2026-12-23

Can the 22 December method make a hero move like Ori: a run loop at 24 frames a second, with a
start, a stop and a turn that hand over without a jump, and standing that breathes? Tested on
Kris, with key poses from Nano Banana and clips from Gemini Omni Flash 1.2 in Google Flow,
copied in and out by hand. Scripts did everything else. The lessons are in `../LESSONS.md`.

Kris's images and clips are game assets, so they live in Kris's repo and Drive, not here. These
scripts are the test's working tools, kept so 6.8 and 6.9 can build the factory's cutting and
the animate skill from them. The test's own numbers (clip names, frame ranges, the face box in
Kris's run key frame) are written into them, marked where they are.

## What came out

| Move | Clip frames used | Joins | Notes |
| --- | --- | --- | --- |
| Run loop | 141-161 of the loop take (21 frames, two steps) | seam 31; its steps up to 51 | 192 frames gave about 8 cycles; one stumbled |
| Standing | 67-122 of the standing take (56 frames, 2.3 s) | seam 6.8, steps 4.6 | smiles and blinks; the first take was side-on, unused |
| Start | 11-32 | 48 into the loop | eases in over 20 frames |
| Quick stop | 83-122 | 44 from the loop; a 0.25 s cross-fade into standing | drew him slimmer; flagged for a retake |
| Quick turn | 47-75 | 22 from the loop, 48 into the mirrored loop | a pivot through facing the camera |
| Full stop | 30-128, a 1 s freeze squeezed out | 33 from the loop | arms thrown forward; kept as a variant |
| Full turn | 39-108 | 37 from the loop, 48 into the mirrored loop | long skid with dust; kept as a variant |

Joins are the mean grey change over the character between two frames on one canvas (the same
measure as the loop's own steps). Every join was no bigger than the loop's largest step. Stops
and turns started 0.05 to 0.4 s after the press. The person picked 24 fps over a 12 fps
stand-in, and set pace 1.35, start 2.4 times and stop 2.6 times.

## The scripts, in the order they were used

| Script | What it does |
| --- | --- |
| `make_keys.py STAND.png RUN.png OUT/` | Key frames: one scale from the head (a face match at many sizes), hips on one spot, lowest point on one ground line, plus the run pose mirrored. The face boxes are Kris's sheet's. |
| `facing.py KEY.png CLIP.mp4 ...` | Which way he faces in each frame (the face and its mirror image, matched): finds where a turn turns, and whether it turns back. |
| `analyse_clip.py FRAMES/ OUT.json` | Keys every frame (outline-aware, shadow removed), measures it, and finds where the first frame's pose comes back: the run's cycles. |
| `cut_clip.py FRAMES/ FIRST LAST OUT/ NAME` | Transparent frames, the background keyed from each frame's border, the outline's soft edge and the shadow handled, magenta cleaned out of the edge band and out of purple. |
| `preview_loop.py CUT/ NAME BELT OUT.mp4` | A loop on a ground moving at the planted foot's speed, big and at game size, to check sliding by eye. |
| `make_other_foot.py KEY.png FIRST.png FRAME.png OUT.png CHECK.png` | A frame from a clip put back on the key frames' canvas at their scale, from the face: the other foot's landing became a key frame this way. |
| `which_keys.py CLIP.mp4 ...` | Which key frame each clip starts and ends on, from silhouettes on one canvas. |
| `joins.py` | Shared: each clip mapped onto one canvas from the face, frames keyed onto it small, and the change between two frames. |
| `analysis/` | The test's own analyses: every clip mapped and compared with every loop frame (`map_all.py`, `matrix.py`), the quick clips (`batch3.py`), the standing loop's search (`idle.py`). |
| `sprites.py`, `build_moves.py` | Every move as a sprite sheet with `hero.json`: frames, where each enters and leaves the loop, its speed on each frame, held frames squeezed out, nudges spread over each move. The moves and their clip frames are in `MOVES`. |
| `dustfix.py HERO/ MOVE ...` | Dust that came out pink, recoloured. |
| `move_lab.py SCENE.html OUT/` | The move lab: the moves wired to the controls in a scene built by `../../scenery/preview.html`, sliders for pace and each move's speed, quick or full stops and turns, and a 12 fps stand-in. |

Run from a folder holding `clips/`, `keyframes/` and `joinwork/`, as the test did.
