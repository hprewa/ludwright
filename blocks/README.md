# Block cards

One card per block of Ludwright built so far. Each says what the block is, why it's there, how to
see it work, your part, and how to check it. Read them in this order; each builds on the one before.

| Block | In one line |
| --- | --- |
| [Runner](runner.md) | Plays a game headless with a test, and stops it if it hangs |
| [Verdicts](verdicts.md) | One word per run that says what to do next: PASS, FAIL, BLOCKED or REPLAN |
| [State contract](state-contract.md) | What a game publishes so a test can see it without looking at pixels |
| [CI](ci.md) | Every push checked the same way, with gates no one can skip |
| [Dev builds](dev-builds.md) | Every branch playable in a browser, on a computer and a phone |
| [Prod](prod.md) | A merge to main goes to the game's itch.io page |
| [Conductor](conductor.md) | Runs each step from chat: branch, pull request, handover, prod |
| [Game repos](game-repos.md) | Each game in its own repo, using Ludwright at a pinned version |
| [Evaluator](evaluator.md) | Every CI run on a page, with why it passed or failed |
| [Onboarding](onboarding.md) | Stage 0: your game's own repo, dev builds and itch.io page, set up from chat, with a handoff for each thing only you can do |
| [Brief](brief.md) | Stage 1 of a game: the one-page design every later stage is built and tested from |
| [Style guide](style-guide.md) | Stage 1 of a game, after the brief: its look, palette, character height and references, which every later image is checked against |
| [Tests first](tests-first.md) | Stage 2 of a game: a test for each mechanic, written before it's built, that must fail until it is |
| [Walking skeleton](walking-skeleton.md) | Stage 3 of a game: its first code, booting clean, with the player, one control and every value the tests read |
| [Feature loop](feature-loop.md) | Stage 4 of a game: one mechanic at a time, each the smallest change that passes its test, with every earlier test still passing |
| [Modules](modules.md) | Each stage is a slot, filled by a module a game can swap by config, each checked against its slot's contract |
| [Failure fingerprints](fingerprints.md) | Each failure Ludwright's scripts find, sent to Ludwright as a row of codes with nothing personal in it, to improve its skills |
| [Updates](updates.md) | A weekly issue when Ludwright has moved past your game's pin, and "update Ludwright" to take it on a branch; Ludwright's own sources watched the same way |
| [Scout](scout.md) | Each month and at each part's start, outside work that could fill a slot better, read from its source and reported with a verdict, never installed or run |

"See it work" opens a run of a **planted bug**: a known mistake put in the demo on purpose, on a
branch of its own that is never merged, so you can watch the block catch it. A game repo lists
its plants in `plants.json`; `tools/plant.py` makes each one, and `python3 .ludwright/tools/plant.py
--list` lists them. In a game repo:

```
git checkout -b claude/planted-never-wins
python3 .ludwright/tools/plant.py never-wins
git commit -am "Planted bug: never-wins. Never merge." && git push -u origin claude/planted-never-wins
```

Then open the evaluator, filter by that branch, and open the run.
