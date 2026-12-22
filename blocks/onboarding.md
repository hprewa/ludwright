# Onboarding

## What it is

Stage 0, once per person and then once per game. The onboarding skill (`.agents/skills/onboarding/`)
sets up everything the delivery loop needs, on the person's own accounts, from chat: a repo of the
game's own on their GitHub, with the agent connected to it; dev builds on GitHub Pages; prod on
itch.io, with its upload key stored as a GitHub secret; and their developer choices, in
ludwright.json. `tools/onboard.py` does the mechanical parts. Before the repo exists, from
Ludwright's own copy in `~/.ludwright-local/ludwright`: `choices` writes the choices from
onboarding's card, `github` says which account `gh` is signed in as, and `repo` makes the game's
repo. Then, in the repo: `files` writes its first files from Ludwright's starter, a hello world
with its test among them; `pages` starts the dev builds' branch and turns Pages on; and `check`
says which of the nine things onboarding sets up are done.

## Why it's there

Every later block needs these in place, and an agent can't do most of them alone: only the person
can make an account, sign in, or store a key. For each of those, a handoff says what to do and
where, what they'll see when it worked, and what to reply, and the agent checks the result before
going on, so nothing is half set up when the first real step starts. A handle keeps a real name
out of a public repo. A hello-world change of their own goes branch, dev link, merge, itch.io, so
the whole loop is proven on their accounts before there's a game to lose.

## See it work

There is no planted run: onboarding sets up accounts and settings, which a branch can't plant.
To watch the check, run it on the demo, which was set up by hand before onboarding existed: from a
clone of `hprewa/ludwright-demo`, with Ludwright's main in `.ludwright/`, run
`python3 .ludwright/tools/onboard.py check`. It says 8 of 9 done, and the one missing:
"ludwright.json names nobody". To see `files`, run it in a clone of a new, empty repo, with
`--name` and `--person`: `game.py test` then plays its hello world. Ludwright's own tests plant
each of the nine missing, with GitHub's answers from a stand-in.

## Your part

Pick a handle and your game's working name, and say whether you want every block explained or
brief, and whether Ludwright may share anonymous failure fingerprints ("Failure fingerprints"). Do the handoffs: make the accounts, sign the agent in, and store the itch.io key, each the
way its handoff says, and reply when it's done, never with a secret. Play the hello world's dev
build, on your phone too, and merge it. Then give it a greeting of your own, and play it on your
itch.io page: that's onboarding's gate.

## How to check it

`python3 -m unittest tests.test_onboarding` (with Godot 4.8 in `GODOT`): `files` writes the
starter into a new repo with every name filled in, and refuses a real name, an option Ludwright
can't make yet, or a file it would write over; the hello world boots clean and passes its test,
and stage 2 starts from it; `pages` pushes `gh-pages` and turns Pages on, or says where to hand it
off; `check` passes a finished onboarding, names each of the nine when it's missing, and checks
only the ones named, when asked; and `choices`, `github` and `repo` write the card's choices on
this machine, name the account, and make or find the repo, each saying what's wrong when they
can't.
