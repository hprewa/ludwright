# Prod

## What it is

When a pull request is merged into main and its dev build passes, the `prod` job pushes the same
build to the game's itch.io page with butler (`tools/push_itch.sh`), and waits until itch.io
serves that commit. The butler key is the game repo's GitHub secret `BUTLER_API_KEY`, never in
code or chat. A page left in Draft takes the build too, and only its owner can open it.

Every run also exports the game for Windows and Linux (the `desktop` job, `tools/export_desktop.sh`)
and boots the Linux build headless, so a game that stops building for desktop fails its run. Main's
builds are kept for 30 days as the run's `desktop` artifact; nothing publishes them yet. Steam's
upload comes with the game's Steam app.

## Why it's there

Players should only ever get a build you approved. Your merge is that approval, and the same
build you played as a dev build is what ships, rebuilt by nothing in between.

## See it work

There is no planted run: a planted bug can't reach prod, because it is never merged and the ruleset
lets main take green merges only. Every run on a branch shows `game / prod` skipped. To see prod
work, open main's run after a merge:
[the demo's step 1.3](https://github.com/hprewa/ludwright-demo/actions/runs/50615195568), whose prod
job reports "https://hprewa.itch.io/ludwright-demo serves 7f88b9e", the merge's commit.

## Your part

Merge when you've played the dev build. Keep the itch.io page's settings yours, and the butler
key only in the repo's secrets.

## How to check it

`python3 .ludwright/tools/conductor.py prod` from the game repo: main's run, its jobs, and the
commit itch.io serves. It fails if that isn't main's commit.
