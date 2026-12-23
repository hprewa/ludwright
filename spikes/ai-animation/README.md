# AI animation spike, 2026-12-22

Corrected 2026-12-22 (6.5c): the clips came from Gemini Omni Flash 1.2, not Veo.

Can AI alone animate a Hollow Knight-style 2D character and boss? Tested on Kris (the hero) and
Bakasura (a crane demon, the demo's boss), with Gemini's image model (Nano Banana) for key poses
and Gemini Omni Flash 1.2 in Google Flow (Flow's video model on the day) for the in-betweens.
Scripts did everything after generation. The test page was a playable canvas: Kris running,
jumping and attacking, and a Bakasura boss fight.

## What was found

| Test | Result |
| --- | --- |
| Run cycle, one sheet of 8 poses | 4 frames came back duplicated; fixed two frames one image at a time |
| Jump, one pose per image | A coherent set first time; height spread within 6% |
| Combo, 7 images | No back view; a repeated in-between; the flute swapped hands |
| Spin, a turnaround prompt (4 angles, one image) | Back view right first time; heights within 3 px; flute in the right hand throughout |
| Bakasura, reference sheet then 8 poses | Same beak, palette and anklets in all 8; feet planted; the hurt pose came out about 85% size |
| A glowing pose (freed) | The glow blended into the magenta and came out pink until the cut took the magenta out |
| Video model, portrait 9:16 clips | Wing tips and beak cut off at the frame's edge in most moving frames: unusable |
| Video model, 16:9 clips from key frames made by script | Smooth wind-up, lunge, impact and recovery; feet planted within 5 px; colours steady over 192 frames |
| Video model, Kris's spin (start and end pose only) | Turned through his back and round; face held after the turn; the flute stayed in one hand; 14 usable frames |
| Clips from different key frames | Each clip framed the character at its own size (up to 14% apart); matched at the pose they share |
| Background shade | Drifted in every clip and between clips; keyed per frame from the border's own colour |

Peck: 3 drawings became 26 frames. Spin: a snap from side to three-quarter front became a full
turn in 14 frames. A boss with 8 poses took about two rounds of prompts.

## The method

1. **Key poses** from the image model, one pose per image, on flat magenta #FF00FF, with the
   reference sheet attached. Back views and turns from a turnaround prompt. Spell out where each
   limb is; never "halfway between" (it copies a key pose). Name the hand that holds a prop in
   every prompt. Say "wings folded" or the like in the reference prompt, so its views agree.
2. **Key frames** by script: `frames.py keyframes` puts every key pose on a 16:9 magenta canvas at
   one shared scale, feet on one spot, with room around the character.
3. **In-betweens** from the video model, first and last frame, 16:9, with the clip prompt below.
4. **Cut** by script: `frames.py report` to see motion, edges and impacts; `frames.py cut` to key
   each frame out, take the magenta out of edges and glows, scale, anchor at the foot spot and
   write WebP at drawing size; `--match` for a clip that continues another.
5. **Check** by script: `frames.py check` (size spread, feet on the line, no duplicate frames,
   nothing cut off at the edge, no size jump where clips join).
6. **Review** by the agent against the checklist below, then **timing**, then **the person plays it**.

## Prompts

Reference sheet (attach the hero's sheet for style only):

```
Match the art style of the attached image exactly: hand-drawn 2D game art, flat colours with one
shade tone, clean dark outline of even thickness, simple readable shapes, no texture, no
gradients. Do NOT draw the attached character; use it only for style and scale.
Draw <CHARACTER> as a character sheet: side view facing left (main pose), front view, back view,
all on one baseline, all in the same resting pose (<e.g. wings folded>).
Design: <size relative to the hero>; <shapes>; <colours>; <one feature that is the same in every
pose, e.g. gold-ringed ankles>.
Add a row of the 8 colours used, as flat swatches. Flat magenta background (#FF00FF), no
shadows, no text except the swatches.
```

Each pose (attach the reference sheet; one pose per image):

```
Same <CHARACTER> as the attached reference sheet: same size, proportions, colours, outline
thickness and art style. Side view facing <left|right>, full body, both feet planted on the same
ground line as the reference. Flat magenta background (#FF00FF), no shadows, no text, no other
characters.
Pose: <name>. <Where the head, neck, arms or wings, legs and any prop are, one by one.> <Which
hand holds the prop.>
```

Turnaround (attach the pose):

```
Character turnaround of this exact pose, 4 images in a row at the same size: side facing left,
three-quarter front, front, side facing right.
```

Clip (Frames to Video; first and last frame from `frames.py keyframes`; 16:9):

```
2D hand-drawn game animation, flat colours, clean dark outline. Locked static camera, no zoom,
no pan, no camera movement at all. Flat solid magenta background stays exactly the same colour
the whole time. Side view. <CHARACTER>'s feet stay planted on the ground in the same place.
<The motion, in one or two sentences, with its speed: "slowly coils", "a sharp, fast strike".>
<Any prop stays in the same hand the whole time.>
The whole character, including <wing tips, beak, prop>, stays fully inside the frame with empty
space around it. No other characters, no text, no extra effects, no lighting changes.
```

Fix a near miss in the same thread: "Same image, but <one thing>. Match the reference <part>."

## The review checklist (the agent, from the contact sheet)

- The prop is in the same hand in every frame.
- The face is the same after a turn.
- The pose reads as the move it's named for, and the strike frame shows the hit.
- No limb appears, vanishes or doubles between frames.
- Anticipation before a strike; a hold on impact; recovery after.
- Anything a script flagged (cut off, size jump, duplicate) is regenerated, not hidden.

## Timing used

Wind-up even, about 0.07 s a frame. Lunge fast, 0.04 s. Hold the impact frame 0.12 s. Stuck,
0.1 s. Recovery easing out, 0.06 to 0.09 s. Kris's combo at 16 fps. The hit window starts at the
impact frame, not at the move's start.

## Game feel that made the biggest difference

Hit-stop (0.06 s on a hit, 0.1 s on a heavy impact, 0.35 s on the boss's defeat), screen shake,
knockback, dust where feet land and beaks strike, a slash arc on the hero's swing, and a sound
for each. All code, no art.

## The run test (23 December)

The next day the method went from single moves to a hero who moves like Ori: a run loop at 24
frames a second, a start, quick and full stops and turns that hand over without a jump, and
standing that breathes, all from Nano Banana poses and Omni Flash clips, played in a move lab
with sliders. The person picked 24 fps over a 12 fps stand-in, and found that a stop or turn
that throws the arms forward every time breaks the flow, so quick ones became the default.
What it taught is in `LESSONS.md`, written for the agent to read before animating; the test's
scripts and numbers are in `movetest/`.
