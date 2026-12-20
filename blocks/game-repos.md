# Game repos

## What it is

Every game has a repo of its own, which calls Ludwright's game workflow at a pinned Ludwright
commit. `ludwright.json`, at its root, says where the game, its tests and its itch.io page are
(`tools/game.py`). The demo, https://github.com/hprewa/ludwright-demo, is the example.

## Why it's there

A game's code, assets and history belong to the game, and Ludwright stays a clean toolkit any
game can use. Pinning means a newer Ludwright never changes a game by surprise: moving the pin is
a step of its own, with its own green CI.

## See it work

Planted bug `missing-test` (`plant.py missing-test`): ludwright.json names a test file that isn't
there. [Open its run in the evaluator](https://hprewa.github.io/ludwright-demo/evaluator/#run=50618622230). You'll see FAIL, "the tests job failure
before any test ran": the config check stopped the run with "in 'tests', tests/missing_test.gd is
not found" in the CI log, rather than passing with a test missing.

## Your part

Create the game's repo when asked (agents can't), turn its Pages on, and add its itch.io key as a
secret.

## How to check it

`python3 .ludwright/tools/game.py check` in a game repo, and `python3 -m unittest
tests.test_game_config tests.test_no_game` here: no game lands in Ludwright's own repo.
