# Updates

## What it is

How changes reach your game, and Ludwright, without anyone watching for them. Your game pins one
Ludwright commit, in its workflows and in `.ludwright/`. Each week,
`.github/workflows/ludwright-update.yml` checks whether Ludwright's main has moved past that
commit. If it has, the workflow opens one issue, "Ludwright has updates", listing each change. Say
"update Ludwright" to your agent, and `conductor.py update` moves both pins to Ludwright's newest
commit, on a branch of its own. That branch goes through CI and a dev build like any step.
Ludwright watches its own sources the same way: a weekly watch opens an issue when a module's
outside source changes in the files it draws on, and a blocking issue when that source's licence
changes. Dependabot bumps the actions and Playwright that Ludwright's workflows pin.

## Why it's there

A pinned commit means a change to Ludwright never changes your game's checks behind your back.
But a pin no one moves goes stale. The weekly issue tells you when there's something to take, and
what. Taking it is a change like any other: you play its dev build, and your merge approves it. If
it breaks something you find later, reverting that merge rolls your game back to the old pin. On
Ludwright's side, a module that came from another project stays on the commit it was checked at.
Its source's changes come in only after someone has read them. Nothing more is taken from a source
whose licence changed until Ludwright's maintainer has read the new one.

## See it work

There is no planted run: an update moves a pin, and the demo's evaluator has no run of it. In a
game repo, run the weekly check by hand from the repo's Actions tab: "ludwright update", "Run
workflow". If Ludwright's main is ahead of your pin, the issue appears with each change as a line,
and "update Ludwright" in chat gives you the branch. Ludwright's tests plant each case: a game
behind its pin gets the issue, one up to date has it closed, and `update` moves both pins on a
branch and adds the weekly workflow to a game made before it existed. An upstream change in a file
a module draws on opens that module's issue, and a changed licence blocks its source.

## Your part

When the issue appears, read it. If you want what changed, say "update Ludwright", then play the
dev build and merge as for any step. If you'd rather wait, leave the issue open: the weekly check
updates it as Ludwright keeps moving. If you merge an update and regret it, revert the merge.

## How to check it

`python3 .ludwright/tools/upstream.py behind` in your game repo prints how far Ludwright's main is
ahead of your pin, and each change; it opens nothing. After an update merges, the pins in
`.github/workflows/` name the same commit as `.ludwright/` (`git -C .ludwright rev-parse HEAD`), and
the next weekly check closes the issue. Here, `python3 tools/upstream.py watch` prints what's new
upstream of each module, and `python3 -m unittest tests.test_updates` plants each case.
