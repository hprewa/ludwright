---
name: brief
description: "Stage 1 of making a game with Ludwright: turn an idea in plain words into design.md, the game's one-page brief, with its core loop, the world in grey boxes and its camera, controls, win and lose, the values the game publishes for tests, every mechanic with a check a test can see and a milestone it's built in, and Keep, Avoid and Out-of-scope lines. Asks one round of questions at most, explains each part to a beginner, and runs the brief check until it passes. Use when someone wants to start a new game, describes a game idea, or asks to write or fix a game's design.md."
license: "MIT. Parts are adapted from Claude Code Game Studios, also MIT; CREDITS.md has its notice"
---

# Stage 1: Brief

The first stage of every game (SPEC.md, "The process, end to end"): an idea in plain words
becomes `design.md`, the game's one-page brief. Every later stage reads it. Stage 2 writes a test
for each mechanic from its checks, stage 3 builds a skeleton that publishes its state, and stage
4 builds the mechanics in its order. A good brief is what makes the rest work: built from a vague
one, a game comes out thin, however well it's built.

In a game repo, Ludwright sits in `.ludwright/` at the commit the game pins (the game's README
says how to set it up), so this skill's files are under `.ludwright/.agents/skills/brief/`.

**This stage's module.** This skill is the brief slot's default module (SPEC.md, "Plug and play").
In a game repo, run `python3 .ludwright/tools/modules.py which brief` first: when it names another
file, the game's ludwright.json chose another module for this slot, so follow that file instead
of this one.

**Failure fingerprints.** This stage's check (`stages.py brief`) and `game.py test` record each
problem they find as an anonymous failure fingerprint: a row of codes from fixed lists, with
nothing about the game or the person (README.md, "What Ludwright collects"). They send what waits
as they end, while the game's "share fingerprints" choice is on, and say so in one line; every
network call that sends them is in `tools/fingerprints.py`. There is nothing to run for it. If the
person says "turn off sharing", run `python3 .ludwright/tools/fingerprints.py off` and commit
ludwright.json.

## Reads and writes

- Reads: the person's idea, word for word, and their answers; `references/design-template.md`,
  the brief's shape; `references/example-design.md`, a finished one; and the state contract,
  `.ludwright/contract/CONTRACT.md`, for what a game publishes for its tests.
- Writes: `design.md`, at the game repo's root, and nothing else. No code and no tests: those
  are stages 2 to 4.

## Explain as you go

The person may be a teenager making a first game. Unless `ludwright.json` has
`"guidance": "brief"`, or they ask for short answers:

- Before the questions, say in two or three sentences what the brief is and why it comes first:
  the game is written down before it's built, so every test and every later step checks against
  the same page.
- Explain the world with theirs: games are laid out in plain grey boxes first, so the space can be
  tried and changed before anyone draws it; the art comes later and covers the same boxes.
- Explain milestones: rather than checking every small piece, they play the game each time
  something new is playable, and say what's off.
- When you show the brief, explain each section in one line: what it's for, and who reads it
  (them, the tests or the later stages).
- Explain a check with one of theirs: a test can't see the screen, so the game tells it numbers,
  such as how many lives are left, and the test watches them change.

Use plain words, and give any game-making word a one-line meaning the first time. Never ask for a
real name, a school, an address or anything else personal: the repo and its builds are public.

## Steps

1. **What to build from.** The person's words, exactly as they typed them: what they wrote when
   they asked for a game, or the idea they gave earlier. A design.md that is already there is the
   source of truth: change it only when they ask, and only what they ask.
2. **One round of questions, only about what their words leave open.** At most about eight, all
   in one message, numbered, in plain words, each with its usual answer marked "(usual)". Open
   with: "A few questions so the game comes out the way you want. Answer any, skip any, or say
   'you pick' and I'll take the usual." Ask about whichever of these their words leave open:
   1. The goal: how a game is won.
   2. How it's lost, and what a loss costs.
   3. The controls: keys on a computer, and touches on a phone.
   4. The first minute: what the player sees and does first.
   5. When the first real trouble comes.
   6. What to keep simple, or leave out.

   Ask none when their words cover them all. There is never a second round: whatever is still
   open, skipped or "you pick" takes the usual answer, marked *(guessed)* in the brief.
   - **A vague idea** (a kind of game, or a game named, and little more) gets two or three
     one-line pitches first, numbered: what you do, how you lose, and how it feels. The first
     takes the usual choices. Picking one answers what it covers. **No idea at all** ("make me a
     game") gets three pitches from three different kinds of game.
   - **A named game to copy** ("make Flappy Bird"): ask first, "An original game in its spirit,
     or that game with your own twist?" Build what they pick, and Avoid gets "its name, art,
     characters and levels". A game named only as a reference ("a platformer like Celeste")
     needs no question.
   - **Online or multiplayer** in their words: say in one line that Ludwright makes
     single-player games, and what this one does instead. It goes on Out of scope.
   - **Nobody to ask** (a run with no person watching): ask nothing. Their words are the whole
     idea, every number in them goes on a Keep line, and every gap takes the usual answer, marked
     *(guessed)*.
3. **Write design.md** from the template, every section, in this game's own words. The example
   shows a finished one.
   - **In your words:** their words exactly, in quotes, then each answer after its question's
     number and a short name. Never rewritten or summed up.
   - **Avoid:** every "no ..." in their words is an Avoid line, and every guess respects it.
     When things disagree, Avoid wins, then their words, then the usual answers.
   - **The world:** the space the player moves in, in grey boxes, the way games are laid out
     before any art: the ground, walls, edges, hurdles and hazards, each with its shape, size and
     place, and a "- Camera:" line, "fixed" when everything fits on the screen, or what the view
     follows and how far ahead it looks. A mechanic needs its space: a jump needs ground, a
     dodge needs something coming. Sizes here are the ones the game uses for touching: what
     looks like a hit is a hit. When the world holds real things, such as people, animals,
     pots or doors, size each against the hero by its real height (SPEC.md, "Sizes follow the
     real world"): beside a five-year-old hero, another child that age is about as tall, a
     clay pot about a third as tall and a door 1.6 times as tall. Guess the hero's real height
     from the idea when it doesn't say; the style guide writes it down next and checks every
     size against it.
   - **Published state:** a `screen` row with every screen, and a `progress.` value for
     everything a test must see change or must know to play: positions, scores, lives, where
     the next thing will land. Give each its unit and where it starts.
   - **Mechanics and their checks:** one row per mechanic, in the order a game reaches them,
     which is the order stage 4 builds them: START, READY, one PROGRESS row per mechanic with
     the core fun first, then a COMPLETION row for winning and one for losing. Each check says
     what a test sees in the published state, with the values in backticks:
     "`progress.misses` goes up by 1". Each control is named in some row. Keep a first version
     small, about 7 PROGRESS rows at most; the rest goes on Out of scope.
   - **Milestones:** each row's last cell. START and READY are "skeleton", the walking
     skeleton's; then the rows fall into milestones 1, 2, 3, in order: a few mechanics (two to
     four) that together make something new to play, such as "steering" or "the first hazard".
     Stage 4 builds a milestone on one branch, a commit and a passing test per mechanic, and the
     person plays it once, at its gate, rather than after every mechanic. Winning and losing go
     in the last milestone.
   - **Marks:** a line the person didn't say ends with *(guessed)*.
4. **Run the check** (below) and fix design.md until it passes.
5. **Show the brief** (the gate, below): the whole of design.md, then one line naming each
   guessed part, then ask: "Is this your game? Say what to change, or approve it." A change is
   their words: make it, run the check, and show the brief again.

## The check

`python3 .ludwright/tools/stages.py brief` reads design.md and prints "Brief check passed", or
one line per problem. It fails when:

- a section is missing, or empty (Keep and Avoid may be empty until the game is played)
- The world has no "- Camera:" line, or no table of pieces, or a piece without its shape or place
- a control has no ID in backticks, no key, or no touch or mouse way to play
- Win and lose has no "- Win:" line or no "- Lose:" line
- Published state has no `screen` row, or no `progress.` value
- a mechanic has no check, or a check names no state value in backticks, or names a `progress.`
  value that Published state doesn't list
- a checkpoint isn't START, READY, PROGRESS or COMPLETION, one of them has no row, or the rows
  aren't in the order a game reaches them
- a control is in no row, so no test would press it
- a row's milestone isn't "skeleton" or a number; START or READY isn't "skeleton", or a COMPLETION
  row is; or the milestones skip a number or go backwards

A game repo's CI runs the same check on every push once design.md is there (Ludwright's game
workflow), so a broken brief can't be merged, whichever agent wrote it. In Ludwright's own repo,
the command is `python3 tools/stages.py brief <path to design.md>`.

## The gate

The person approves the design: stage 1's human check. In a game repo the brief is a step like
any other, run by the conductor (`.ludwright/.agents/skills/conductor/SKILL.md`): its branch, the
pull request, green CI and the handover card, which lists each guessed line for them to confirm.
Their merge is the approval. The style guide comes next, the rest of stage 1
(`.ludwright/.agents/skills/style-guide/SKILL.md`), and stage 2 never starts before both.

## Credit

Steps 2 and 3 adapt the questions and the brief of Claude Code Game Studios' prototype skill, and
the template adapts its one-page game brief. Both are MIT-licensed; CREDITS.md says what came
from where, and has the licence notice. Ludwright's changes: the brief is design.md, in
Ludwright's sections, and each mechanic gets a check in the published state at one of the four
checkpoints. The genre sheets, the look and the browser build are left out: a game's look is its
style guide, the next step's, and Ludwright builds in Godot, in stages 2 to 4.
