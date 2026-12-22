# Modules

## What it is

Ludwright's process is made of slots, one for each stage so far (onboarding, brief, style guide,
tests first, walking skeleton, feature loop), and each slot is filled by one module. A module is a folder with
its instructions, its evals and a manifest, `module.json`: which slot it fills, its version, what
kind it is (Ludwright's own, adapted from another project, copied in, a package or a paid
service), each outside source with its pinned commit and licence, what it needs, and what it costs.
Ludwright's own stage skills are the default modules. `tools/modules.py` checks them.

## Why it's there

Better tools keep appearing. With slots, one can come in for one part of the process without
changing the rest, and a game can pick it by changing its config alone. Each module must pass its
slot's contract, the slot's own stage check on fixtures, including a planted bug the check must
catch. A module that copies work under a licence Ludwright can't copy from is refused. So a module
at the commit your game pins has always passed.

## See it work

There is no planted run: modules live in Ludwright's repo, not in a game's, so the demo's
evaluator has no run of them. Ludwright's own CI runs `python3 tools/modules.py check`, which prints
each module and its evals, then "Module check passed". Its tests plant a module that breaks its
slot's contract, one with no planted bug, and one adapted from GPL work, and each fails.

## Your part

Nothing, unless you want another module for a slot: then add it to `modules` in your game's
`ludwright.json`, like `"modules": {"brief": "brief-standin"}`. Your agent follows that module's
instructions for that stage from then on.

## How to check it

`python3 .ludwright/tools/game.py check` in a game repo lists your modules, and refuses one that
isn't in the Ludwright your game pins or fills another slot. `python3 .ludwright/tools/modules.py
which brief` names the instructions your agent follows for the brief. Here, `python3
tools/modules.py check` and `python3 -m unittest tests.test_modules`.
