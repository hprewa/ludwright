---
name: style-guide
description: "Stage 1 of making a game with Ludwright, after the brief: the game's style guide, style-guide.md, with one look, a palette file, the character's height in pixels, outline rules and 5 to 10 references, each a link or an image the repo may publish, shown as a mood board on the evaluator. Every later image is checked against it. Asks one round of questions at most, explains each part to a beginner, and runs the style guide check until it passes. Use after a game's brief is approved, or when someone wants to set or change a game's look, palette or references."
license: "MIT. Parts are adapted from Claude Code Game Studios, also MIT; CREDITS.md has its notice"
---

# Stage 1: Style guide

The second half of stage 1 (SPEC.md, "Art pipeline"): once the brief is approved, the game's
look is written down before anything is drawn, in `style-guide.md`. Every image made later, by an
AI tool, a pack or an artist, is checked against it: its colours against the palette, its size
against the character's height, its edges against the outline rules. Without one, each image
drifts a little from the last, and a game made of them looks like several games.

In a game repo, Ludwright sits in `.ludwright/` at the commit the game pins, so this skill's
files are under `.ludwright/.agents/skills/style-guide/`.

**This stage's module.** This skill is the style-guide slot's default module (SPEC.md, "Plug and
play"). In a game repo, run `python3 .ludwright/tools/modules.py which style-guide` first: when it
names another file, the game's ludwright.json chose another module for this slot, so follow that
file instead of this one.

**Failure fingerprints.** This stage's check (`stages.py style-guide`) records each problem it
finds as an anonymous failure fingerprint: a row of codes from fixed lists, with nothing about the
game or the person (README.md, "What Ludwright collects"). It sends what waits as it ends, while
the game's "share fingerprints" choice is on, and says so in one line; every network call that
sends them is in `tools/fingerprints.py`. There is nothing to run for it. If the person says "turn
off sharing", run `python3 .ludwright/tools/fingerprints.py off` and commit ludwright.json.

## Reads and writes

- Reads: design.md, the approved brief, for the game's world and its player's size; the person's
  words about the look, and any images of their own they bring; `references/style-guide-template.md`,
  the style guide's shape; and `references/example/`, a finished one with its palette file.
- Writes, in the game repo: `style-guide.md` at its root; `style/palette.gpl`, the palette; and
  `style/references/`, the references the repo may publish. `style/` is outside the Godot project,
  so the game never imports its files. No art for the game itself: that comes after the fun gate.

## Explain as you go

The person may be a teenager making a first game. Unless `ludwright.json` has
`"guidance": "brief"`, or they ask for short answers:

- Before the questions, say in two or three sentences what a style guide is and why it comes
  now: the look is decided once, before any art, so every picture made later fits with the rest,
  and a check can tell when one doesn't.
- The palette: a fixed set of colours, and every image uses only those. It's what makes pieces
  made on different days look like one game.
- The character's height: the hero's size on screen, in pixels. The grey box the game is built
  and tested with has the same size, so when the art replaces it, what looks like a hit is still
  a hit. When the world holds real things, such as pots, doors and trees, it also says how tall
  the hero really is, so everything else can be drawn to the right size beside him.
- References: pictures that show what they mean, each with the one thing to take from it. The
  repo is public, so a picture goes in it only when they made it or its licence lets anyone share
  it; anything else stays a link, which copies nothing.
- When you show the mood board, say where each part came from: their words, their picks, or a
  guess.

Use plain words, and give an art word, such as palette or outline, a one-line meaning the first
time. Never ask for a real name, a school or anything else personal: the repo and its builds are
public.

## Steps

1. **What to build from.** design.md, the approved brief: its pitch, its world and the player's
   size in it. Then the person's own words about how the game should look, and any images they
   bring. A style-guide.md that is already there is the source of truth: change it only when they
   ask, and only what they ask.
2. **One round of questions, only about what's still open.** At most about six, all in one
   message, numbered, in plain words, each with its usual answer marked "(usual)". Open with: "A
   few questions so the game looks the way you want. Answer any, skip any, or say 'you pick' and
   I'll take the usual." Ask about whichever of these is open:
   1. The look: pixel art (at what size), flat shapes, or hand-drawn; shaded or flat.
   2. Games, films or pictures whose look they like, and what about each.
   3. The colours: the mood, the time of day, or a palette they like on Lospec
      (https://lospec.com/palette-list).
   4. The hero's height on screen, and how tall he is in real life when the world holds real
      things: the usual is the player's size in design.md's world, and a real height that fits
      who the hero is.
   5. Outlines: a dark outline, a coloured one, or none.
   6. Pictures of their own to use, drawn or made with an AI tool.

   Ask none when design.md and their words cover them all. There is never a second round: what's
   still open, skipped or "you pick" takes the usual answer, marked *(guessed)* in the guide.
   **Nobody to ask** (a run with no person watching): ask nothing, and take the usual answers.
3. **Write the palette file**, `style/palette.gpl`, a GIMP palette, which Aseprite, Krita, GIMP
   and Lospec all read and write: a first line `GIMP Palette`, then `Name:` and `Columns:` lines,
   a `#` line, and one colour a line, three numbers from 0 to 255 and its role:
   `242 140  40	box`. Usually 8 to 24 colours, at most 256; a dark one for outlines, and
   enough shades of each main colour to shade with. Never #FF00FF, magenta: the asset factory
   generates every image on it and takes it out, so a magenta in the art would be cut away.
4. **Write style-guide.md** from the template, every section, in this game's words. The example
   shows a finished one.
   - **Look:** one look in a line or two, which settles any question about how something should
     look: the kind of art, how it's shaded, and what it never has ("no gradients, no texture").
   - **Palette:** each colour's role, by its hex code, and where the palette came from, with
     its author when it's someone else's. Every hex code in the guide must be in the palette file.
   - **Character height:** the hero standing, in the game's pixels, like "170 px": the player's
     size in design.md's world. Other characters are given against it, such as "the boss is 2.5
     times the hero's height". When design.md's player is another size, say so: one of them
     changes, the brief in a step of its own. When the world holds real things, add the hero's
     real height, like "about 110 cm, a five-year-old": the scenery skill sizes every prop and
     layer against it.
   - **Outline:** its width in pixels, its colour from the palette, and what has none, such as
     effects and far backgrounds.
   - **References:** 5 to 10 rows: the reference; where it is, a file in `style/references/` in
     backticks or a link; the one thing to take from it, such as "the outline weight" or "the
     night sky's blues", never "the look"; and its licence. A file goes in `style/references/`
     only when it's the person's own work, drawn or made with an AI tool (say which: "own work,
     made with <model>"), or under CC0, CC BY or CC BY-SA (with its author and source) or in the
     public domain. Anything else, such as a screenshot of a game or an artist's picture, stays a
     link, with the licence "link only". Never download someone's picture into the repo.
   - **Marks:** a line the person didn't give ends with *(guessed)*.
5. **Run the check** (below) and fix the files until it passes.
6. **Show the mood board** (the gate, below). In a game repo the evaluator shows it on every run,
   under "Style guide": the palette as swatches, the look, height and outline, and each reference,
   a picture or a link, with what to take from it. Give the run's link, name each guessed part,
   then ask: "Is this the look? Say what to change, or approve it." A change is their words: make
   it, run the check, and show it again.

## The check

`python3 .ludwright/tools/stages.py style-guide` reads style-guide.md and the files in `style/`, and
prints "Style guide check passed", or one line per problem. It fails when:

- style-guide.md isn't at the game repo's root, or a section (Look, Palette, Character height,
  Outline, References) is missing, empty or there twice
- `style/palette.gpl` is missing, isn't a GIMP palette, has a line that isn't a colour, has a
  colour twice, has fewer than 2 colours or more than 256, or has #FF00FF, the key colour
- Character height gives no height in pixels, or one under 8 px
- the guide names a hex colour the palette doesn't have (References aside)
- References has no table, or fewer than 5 rows or more than 10; or a row has no name, no file or
  link, nothing to take from it, or no licence
- a reference's file isn't in `style/references/`, isn't there, or isn't a PNG, JPEG, WebP or GIF
  image; or its licence isn't own work, CC0, CC BY, CC BY-SA or public domain
- a file in `style/references/` isn't one of the references

A game repo's CI runs the same check on every push once style-guide.md is there (Ludwright's game
workflow), so a broken style guide can't be merged, whichever agent wrote it. In Ludwright's own
repo, the command is `python3 tools/stages.py style-guide <path to the game repo>`.

## The gate

The person approves the look on the mood board: chronology step 3's human check. In a game repo
the style guide is a step like any other, run by the conductor
(`.ludwright/.agents/skills/conductor/SKILL.md`): its branch, the pull request, green CI and the
handover card, which links the step's run in the evaluator, where the mood board is, and lists each
guessed line for them to confirm. Their merge is the approval. Stage 2 never starts before it.

## Credit

Steps 2 and 4 adapt Claude Code Game Studios' art bible skill, MIT-licensed: its visual identity
statement, a one-line rule that settles any question of look, became Look; its colour system, each
colour with its role, became Palette; its character direction gave Character height and Outline;
and its reference direction, a specific thing to take from each source, became References.
CREDITS.md says what came from where, and has the licence notice. Ludwright's changes: five
sections instead of nine, each one a check can hold; the palette in a file every art tool reads;
each reference licensed for a public repo or kept as a link; and one round of questions, with no
agents spawned.
