# Lessons: animating a 2D character from AI key poses and video in-betweens

Read this before animating a character. It holds what the tests found, as plain advice: what to
do, why, and where it was learned. When a check fails in a way not listed here, or the person's
feedback changes how something should be made, add a lesson in the same pull request. Keep each
lesson general ("the hero", "a stop"); notes that belong to one game (its hero's view, a retake
still to make) go in that game's repo, beside its specs and prompts. A lesson a script can check
should become a check, with a planted case that fails it.

Learned on Kris, on 22 and 23 December 2026, with Gemini's image model (Nano Banana) for poses
and Gemini Omni Flash 1.2 in Google Flow for clips. The 22 December numbers are in README.md, the
23 December run test's scripts in `movetest/`.

## Key poses (the image model)

- **One pose per image**, with the reference sheet attached. A sheet of 8 poses came back with 4
  frames repeated. (22 Dec)
- **Choose the view once, for every move.** Asked for side-on, the image model drew a
  three-quarter run; the start, stop and turn then have to match it, and the standing pose comes
  from the sheet's view of the same angle. A move in another view can't join the rest without a
  jump, so a standing clip made side-on was thrown away. Name the view in every pose and clip
  prompt. (23 Dec)
- **Check the arm and leg on each side.** The image model often swings the arm and the leg on the
  same side forward together, which no runner does. Fix it with one edit that names one change
  ("swap his arms so they swing opposite to his legs, like a real runner; keep everything else
  exactly the same"); it came back with only the arms changed. (23 Dec)
- **Name every limb, prop and loose part.** Say where each arm, leg, the hair and any feather or
  cloth goes, and where the prop is. Say "hands empty", not "hands open", when the point is that
  no prop is held: a running hero makes loose fists. (22 and 23 Dec)
- **Edit one view at a time.** An edit asked of a whole reference sheet came back unchanged. (22 Dec)

## Key frames (a script)

- **One scale, set from the head**, by matching the face at several sizes. A running pose is
  shorter than a standing one, so heights can't set the scale; the run pose's head came out 3%
  bigger than the sheet's. (23 Dec)
- **Anchor the hips, not the feet, across poses.** Hips on one spot and the lowest point on one
  ground line, so the hero runs on the spot and starts, stops and turns don't shift his body. (23 Dec)
- **A pose the video model invents can be a key frame.** The other foot's landing came from the
  run loop's clip, halfway through its cycle, put back on the key frames' canvas at their scale
  from the face. It then started the second stop and turn. (23 Dec)

## Clips (the video model)

- **Clips are 8 seconds, and the model fills them.** A loop made with the same first and last
  frame gave about 8 cycles to choose from; the cycle length wandered (21 to 31 frames) and one
  stumbled. Cut the cleanest cycle from the middle, not the clip's ends. (23 Dec)
- **The first half-second is often a hold** while the model eases in; skip it. (23 Dec)
- **"Running on the spot, like on a treadmill"** keeps the body still in the frame; the ground
  speed then comes from the planted foot, measured. (22 and 23 Dec)
- **It adds what the prompt forbade**: a shadow under him in every take, a zoom of 1 to 1.5
  times in most, and dust in two. The cut handles all three (below). (23 Dec)
- **It acts.** Asked for a skid stop, it threw his arms forward and held the brace for a
  second, over 2 to 4 seconds in all; a turn became a long skid and a pose facing the camera.
  Once, that's charming; on every stop and turn it breaks the flow (the person's verdict). Ask
  for quick moves: "comes to a quick, natural stop: one short last step, his arms swing down to
  his sides ... no reaching forward, no skid, no dust", and "turns round quickly ... pivots on the
  spot ... arms close to his body". Both came back short and natural. Keep big moves as
  variants for special moments. (23 Dec)
- **Turns of half a circle often fail.** Of the turn takes, one faced the camera and ran on
  the same way, and two turned round, then later turned back by themselves. Say where he ends:
  "He ends facing left and keeps running to the left until the end." Use the clip only up to
  its first good frame facing the new way; a face match on each frame, with the face and its
  mirror image, tells which way he faces. (23 Dec)
- **A take can redraw the body.** One quick-stop take drew him slimmer than the reference
  sheet. Compare each take's proportions with the sheet, and flag a drift for a retake; until
  then, the cross-fade into standing hides most of it. (23 Dec)

## Cutting (a script)

- **Key each frame from its own border colour** (the shade drifts). Then treat any pixel that
  lies on the line from the background colour to black as background seen through the
  outline's soft edge: its alpha is how much background is left in it. The same pixels in a
  large blob are the model's shadow: alpha 0. (23 Dec)
- **Clean the magenta out twice.** Video compression smears the background into the outline,
  which leaves a 1 to 2 pixel pink fringe on a dark background. Take the magenta out of a
  3-pixel band along the edge, and out of anything plainly magenta or purple when the character
  has none of those colours. A half-faded arm behind his back came out purple; cleaned, it
  turned grey-blue and vanished at game size. (23 Dec)
- **Dust comes out pink** against magenta. Recolour it to a dust colour, or drop it. (23 Dec)

## Joins (a script)

- **Put every clip on one canvas first.** Every take is zoomed and placed differently, so map
  each clip onto the key frames' canvas from the face, matched at several sizes in a frame
  whose key frame is known (the first). Then frames from different clips compare directly. (23 Dec)
- **Find each hand-over; don't assume it.** For a move that leaves the run, search the pairs
  (loop frame, move frame) for the smallest change, among the move's last running frames
  before it slows, so it starts as soon as it can. Judge a join against the loop's own
  frame-to-frame changes: a join no bigger than the loop's largest step doesn't read as a pop.
  All ten joins of the run test passed that bar. (23 Dec)
- **Nudge, then spread the nudge.** Align each move with the loop where it enters and where it
  leaves, and spread the difference over the move with an ease, so neither end jumps. The
  nudges were up to 11 pixels at 300 px tall. (23 Dec)
- **Cross-fade still poses from different takes.** Standing from one take differs in detail
  from standing in another. A quarter-second cross-fade while he stands still reads as him
  settling, and a tenth of a second out of standing into the start is enough. (23 Dec)
- **Squeeze out holds inside moves.** Drop frames that change less than about a third of a
  normal step from the last one kept; a stop lost a one-second freeze this way, with no jump.
  Keep breathing loops whole: their steps are tiny by nature. (23 Dec)
- **Breathing loops are found like run cycles**: the pair of frames, 1 to 5 seconds apart, most
  alike compared with the steps between them. A 2.3-second loop with a smile and a blink came
  out of 8 seconds of standing. (23 Dec)

## Moves are data

- **A character's moves are a graph.** Standing (a loop) → start → run (a loop) → stop →
  standing; run → turn → run the other way. Each move is its frames, where it enters (after loop
  frame p, at its frame k), where it leaves (a loop frame, the mirrored loop, or a cross-fade
  into standing) and its speed on each frame, as a share of the run's speed. A new move is new
  data, not new code. (23 Dec)
- **Running the other way is the frames mirrored.** The prop changes hips; accepted. (23 Dec)
- **A stop or turn starts within one step of the press.** While it waits for its hand-over, the
  run plays 2.5 times faster; stops and turns then started 0.05 to 0.4 s after the press. (23 Dec)

## Timing and feel

- **24 frames a second, every frame a new pose.** Against the same frames at 12 a second, the
  person picked 24 at once. (23 Dec)
- **The run's speed is its planted foot's speed**, measured from the frames: about 16 pixels a
  frame at 300 px tall. Pace scales the frame rate and the speed together, so feet stay
  planted. (23 Dec)
- **Moves play faster than the model made them.** The person settled on pace 1.35, the start at
  2.4 times and the stop at 2.6 times. Give these sliders; save what the person picks in the
  game's repo. (23 Dec)
- **Detailed hair can stay.** At game size (about 133 px tall) the curls changed less from
  frame to frame than the face, so they didn't shimmer. Measure before simplifying. (23 Dec)

## The person's loop

- **Build the move lab before polishing.** A page with the scene, the moves wired to the
  controls, sliders for pace and each move's speed, and a switch to a stand-in got the deciding
  feedback in minutes ("24 fps is good"; "his hand forward on every stop kills the flow").
  Each retake then slotted in within a turn. (23 Dec)
- **Every take gets a look before it's used.** Of the 12 files sent on 23 December, one was a
  duplicate, one was in the wrong view, one turn failed, one lunged, and one drew him
  slimmer. A contact sheet of every fourth frame, and which way he faces in each frame, found
  all five in minutes. (23 Dec)
