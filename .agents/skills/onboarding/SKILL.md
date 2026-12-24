---
name: onboarding
description: "Stage 0 of making games with Ludwright, once per person and then once per game, from chat: their game's own repo on their GitHub with the agent connected, dev builds on GitHub Pages, prod on itch.io with its key stored as a GitHub secret, and their developer choices in ludwright.json, each piece explained and everything only a person can do handed off, until a hello-world change of their own has gone branch, dev link, merge, itch.io. Use when someone wants to start making games with Ludwright, or to start a new game's repo."
license: MIT
---

# Stage 0: Onboarding

Before a person's first game (SPEC.md, "What Ludwright is"), the agent sets up
everything the delivery loop needs, on the person's own accounts, and explains each piece as it
goes. It ends when a change of their own, a new greeting for a hello world, has gone the whole
way: a branch, a dev build they play, their merge, and the game on its itch.io page. Every later
game starts the same way, with a repo of its own, and most of it is quicker the second time: the
accounts, the agent's sign-in and Godot are already there.

This skill may be read from Ludwright's repo on GitHub, from the Ludwright plugin, or, once
Ludwright is cloned into the game's repo (step 5), from `.ludwright/.agents/skills/onboarding/`.
What only the person can do is written out in `references/handoffs.md`, beside this file, and
named below by its title, as in handoff "Make the game's repo". Give each one as it is written
there, with the repo's names filled in.

**This stage's module.** This skill is the onboarding slot's default module (SPEC.md, "Plug and play").
In a game repo, run `python3 .ludwright/tools/modules.py which onboarding` first: when it names another
file, the game's ludwright.json chose another module for this slot, so follow that file instead
of this one.

**Failure fingerprints.** `onboard.py` records each failure it finds as an anonymous failure
fingerprint: a row of codes from fixed lists, with nothing that points to a person, a repo or a
machine (README.md, "What Ludwright collects"). It sends what waits as it ends, and says so in one
line; every network call that sends them is in `tools/fingerprints.py`. Nothing is recorded until
the card's choices are on disk (step 3), and then only while "share fingerprints" is on. Whenever
they say "turn off sharing", run `fingerprints.py off`: before the repo exists,
`python3 ~/.ludwright-local/ludwright/tools/fingerprints.py off`; in it,
`python3 .ludwright/tools/fingerprints.py off`, then commit ludwright.json. `fingerprints.py
preview` shows what would go.

## Reads and writes

- Reads: this skill and its handoffs; SPEC.md's "Developer choices", for the ten choices ludwright.json takes and
  their defaults; and Ludwright's starter, `.ludwright/tests/fixtures/starter/`, the files
  `onboard.py files` writes, filled in with the game's names.
- Writes: on GitHub, the game's repo (public), its `gh-pages` branch, its Pages setting and
  main's ruleset, through `gh` where GitHub lets the agent, or else by a handoff; in the repo, its
  first files (step 1.1), then step 1.2's change; on the person's machine, `~/.ludwright-local/`:
  Ludwright's own copy, used until the repo has `.ludwright/`, the card's choices, and the failure
  fingerprints waiting to go. Never a secret, a real name or a personal email: the itch.io key goes
  from itch.io straight into the repo's GitHub secrets, by the person.

## Explain as you go

The person may be a teenager, new to all of it. Unless `ludwright.json` has `"guidance": "brief"`,
or they ask for short answers:

- At the start, say in a few lines what onboarding sets up and why: a repo, where the game's code
  and its history live; dev builds, a playable copy of each change on a web page of its own, to
  try before it joins the game; the itch.io page, where players play it; and the loop that joins
  them, in which every change waits for their approval. It takes about two hours, much of it
  waiting for builds.
- Each piece as you set it up: what it is, why it's there, how to see it work, and what their
  part is. GitHub Pages, for one: "a free web host that comes with every public repo; CI puts a
  build of each branch there, so you can play a change before it's part of the game".
- Each handoff: why only they can do it (their account, their password, a secret).
- The first CI run: what it did (the test, played headless; the web export; the same test played
  in a browser, with the keyboard and as a phone), and where to see it, the evaluator.
- The merge: it is their approval, and on main it sends the game to itch.io.

Use plain words, and give a word like repo, branch, commit, pull request, merge, CI or secret a
one-line meaning the first time.

## Steps

1. **Say what's coming, and what needs an adult.** Everything goes on their own accounts, GitHub
   and itch.io, which are free and stay theirs. Some things need an adult: paying for anything,
   such as an AI tool's plan, and an account whose terms set a minimum age they haven't reached
   (GitHub's and itch.io's terms each set one). Those go to a parent or guardian, by
   handoff "Ask a parent or guardian". Don't ask their age or their real name.
2. **Their handle, the game's name and their choices.**
   - A handle: the repo, its builds and its history are public, so suggest a made-up name rather
     than their real one, like pixelfox (letters, digits, - and _). It goes in ludwright.json,
     the licence and the commits. Their GitHub username shows on everything too: if it is their
     real name, say so, and that GitHub lets them change it, as handoff "Make a GitHub account"
     says. It's their choice.
   - The game's working name, which can change later ("Moon Garden"), and the repo's name, made
     from it in lowercase with hyphens (moon-garden). Their own idea's name, not one from
     Ludwright's examples: those are there to show the stages' shape, and a game made from one
     has half its answers in front of the agent. For a first game with no idea yet, "Hello
     world" will do: stage 1 finds the idea.
   - The developer choices: show the ten that ludwright.json takes, from SPEC.md's "Developer
     choices" (its table also lists Live ops, which comes later, as the note under it says), each
     with its default and a line on what it does. Ask only about Guidance: "explain every block"
     (the default) or "brief", for someone who knows the blocks. The others keep their defaults
     unless they ask; `onboard.py choices` refuses an option Ludwright can't make yet, and says
     when it comes.
   - Show what you'll write as a card (handle, game, repo, choices, licence: MIT, which lets anyone
     reuse it, unless they want none: all rights reserved, though anyone can still read a public
     repo), and on it, before any check runs, this sentence:
     "Ludwright shares anonymous failure fingerprints, which hold no personal data, to improve
     itself; say "turn off sharing" to stop it."
     If they say it, Share fingerprints is off. Go on only after their yes.
3. **git, Python and Ludwright, then the choices.** Check each, and fix what's missing; all are
   free.
   - git (`git --version`) and Python 3 (`python3 --version`; on Windows it may be `python` or
     `py -3`).
   - Ludwright's own copy, for its scripts until the game's repo has one:
     `git clone -q https://github.com/hprewa/ludwright ~/.ludwright-local/ludwright`, or, there
     from an earlier game, `git -C ~/.ludwright-local/ludwright pull -q`.
   - The card's choices: `python3 ~/.ludwright-local/ludwright/tools/onboard.py choices`, with
     `--choice guidance=brief` and any other choice that isn't its default, like
     `--choice "share fingerprints=off"`. It writes them to `~/.ludwright-local/choices.json`, for
     `onboard.py files` in step 8, and from then on onboarding's checks are recorded as they say.
4. **GitHub, and the game's repo.**
   - A GitHub account: handoff "Make a GitHub account", if they have none.
   - GitHub's CLI, `gh`, signed in as them:
     `python3 ~/.ludwright-local/ludwright/tools/onboard.py github` says which account, or what's
     missing. If gh isn't installed, install it (Windows: `winget install --id GitHub.cli`; macOS:
     `brew install gh`; Linux: https://github.com/cli/cli#installation). If it isn't signed in, or
     can't be installed from here: handoff "Sign the agent in to GitHub". They sign in in their
     own terminal and browser, so the agent never sees a password or a token. An agent that runs
     in the cloud connects through its own GitHub app instead, as the same handoff says.
   - In a folder for their games (such as `games` in their home folder):
     `python3 ~/.ludwright-local/ludwright/tools/onboard.py repo <repo-name>` makes the repo,
     public with a README, or finds it; then `gh repo clone <owner>/<repo-name>`, and work in the
     clone from here on. If the agent can't make repos (a cloud agent):
     handoff "Make the game's repo", then start from its clone. It's public because GitHub Pages
     serves a free account's builds only from a public repo; say what that means: anyone can
     read it, so it holds no secrets and no real names. Someone who wants their code and art
     kept to themselves keeps the repo private instead, by handoff "Keep the repo private": it
     takes GitHub Pro, and the dev builds go to a restricted itch.io page in place of Pages. A
     repo made private without that goes public by handoff "Make the repo public".
5. **Ludwright, and their name on commits.** From the repo's root:
   `git clone -q https://github.com/hprewa/ludwright .ludwright` (its latest main; the game pins
   that commit in step 1.1, and `.gitignore` keeps it out of the game's history). Then, in this
   repo only, set the name and email git puts on every commit to the handle and GitHub's private
   address for their account, instead of a real name or email: `git config user.name <handle>`
   and `git config user.email <id>+<login>@users.noreply.github.com`, the address
   `onboard.py github` printed. (A cloud agent commits as itself: skip this.)
6. **Godot 4.8**, to run the tests here as well as in CI: `godot --version` if it is on the PATH,
   or its executable wherever it was installed, such as `Godot_v4.8-stable_win64_console.exe`.
   On Linux, `.ludwright/tools/get_godot.sh` downloads it and prints its path; elsewhere, if
   there's none: handoff "Install Godot 4.8". Ludwright's scripts read it from the `GODOT`
   environment variable.
7. **Where the dev builds go.** `python3 .ludwright/tools/onboard.py pages` starts the repo's
   `gh-pages` branch, where CI publishes a dev build of every branch, and turns GitHub Pages on
   from it, so the first CI run finds Pages ready. If GitHub won't let the agent turn it on, it
   says so: handoff "Turn on GitHub Pages", then `onboard.py check` when they say it's done.
   A private repo's dev builds never go there, since Pages is public whatever the repo's
   visibility (`onboard.py pages` refuses): they go to the restricted itch.io page that
   handoff "Keep the repo private" makes, whose address goes into ludwright.json as
   `"dev_itch"` on the current step's branch. CI then puts each run there, the newest only,
   with its dev build.
8. **Step 1.1, the repo's first files**, on a branch of its own:
   `git checkout -b claude/part1-1-set-up-the-game` (the conductor's name for it; the conductor
   can't make this one, since PROGRESS.md isn't on main yet). Then
   `python3 .ludwright/tools/onboard.py files --name "<game>" --person <handle>`, which takes the
   choices step 3 wrote (`--choice` only for one they changed since), with `--licence none` if
   they want no licence. It writes the project files (README, AGENTS.md, PLAN, PROGRESS,
   DECISIONS), ludwright.json with the person and their choices, CI calling Ludwright's game
   workflow at the cloned commit, and the hello world: a Godot project that says "Hello, world!",
   fading in over a second so the clip CI records of its test shows something move, with its test
   and the test's web twin. `python3 .ludwright/tools/game.py check` must show them, and
   `python3 .ludwright/tools/game.py test` must pass. Walk them through what's there.
9. **Protect main**: `python3 .ludwright/tools/gates.py ruleset --apply`, or, if GitHub won't let
   the agent: handoff "Protect main". From the first merge on, main changes only through a pull
   request whose checks passed.
10. **The first pull request**, through the conductor
    (`.ludwright/.agents/skills/conductor/SKILL.md`, its steps 4 to 7, with
    `.ludwright/tools/conductor.py`): commit, push, open the pull request
    ("Part 1.1: Set up the game's repo"), wait for green CI, and post the handover card with the
    dev link. Then handoff "Play the dev build and merge": their first approval. While CI runs,
    start on itch.io (step 11).
11. **itch.io**: handoff "Make an itch.io account", if they have none; then
    handoff "Make the game's itch.io page" and handoff "Store the itch.io key as a secret". The
    key goes from itch.io into the repo's secrets, never through chat: `onboard.py check` sees it
    there, where GitHub lets the agent look, and prod shows it works.
12. **Step 1.2, hello world**, once 1.1 is merged: `conductor.py next`, then `start`. Ask what
    their game should say, in their own words, and make that the hello world's `GREETING` in
    `game/main.gd` (the test checks the screen, not the words, so it stays as it is). Add the
    page to ludwright.json as `"itch"`, a "Play it" line with its address to the README, and
    the step's record to PROGRESS.md. Then the same loop: pull request, green CI, the card, and
    handoff "Play the dev build and merge". This merge is the one that sends the game to itch.io.
13. **Prod**: `conductor.py prod` must show itch.io serving main's commit. The first time:
    handoff "Mark the upload as played in the browser". Then the gate, below, by
    handoff "Play it on itch.io".
14. **The check**, below, must pass. Then say what's next: from now on they open their agent in
    the game's folder and ask for the next step, and stage 1, the brief, comes first
    (`.ludwright/.agents/skills/brief/SKILL.md`).

From step 8 on, every open handoff goes in PROGRESS.md's "Waiting on" line, and when they say it's
done, check it yourself (`onboard.py check` sees most of them, and `onboard.py check <item>` one
of them) before going on. For a later game, steps 1, 3 and 6 are mostly done already: check, don't
redo; the handle and the choices are asked again, and `onboard.py choices` writes them again, since
each game has its own.

## The check

`python3 .ludwright/tools/onboard.py check`, from the game repo's root, checks the nine things
onboarding sets up, through `gh` and the repo's files, and says of each: done, missing (with
what to do, or the handoff that does it), or not checked, when GitHub didn't let the agent see:

1. ludwright.json loads, and names the person and their choices
2. the project files are there: README.md, AGENTS.md, CLAUDE.md, PLAN.md, PROGRESS.md,
   DECISIONS.md and .gitignore
3. CI calls Ludwright's game workflow at a pinned commit, and passes it the BUTLER_API_KEY secret
4. the repo is public, or private with ludwright.json naming its restricted itch.io dev page
5. GitHub Pages serves the `gh-pages` branch; where the agent can't read the setting, main's dev
   job having played its build there counts. A private repo's Pages is off instead
6. main's ruleset: pull requests only, no force-push or deletion, and the game's checks required
7. ludwright.json names the itch.io page
8. the BUTLER_API_KEY secret is stored; where the agent can't list secrets, prod having pushed
   with it counts
9. prod: main's newest CI run has a prod job that passed, and its log says itch.io serves main's
   commit

It prints "Onboarding check passed", with the game, the person and the commit itch.io serves, when
all nine are done, and exits 1 otherwise. Before step 12, 7 to 9 are missing, as they should be.

## The gate

The person plays the hello world on its itch.io page, on a computer and on a phone: Part 1's gate
(item 1.3 of the game's PROGRESS.md), done when they say it shows their greeting. Ask: "Open your
itch.io page, on your phone too: does it say your greeting? Say what's off, or that it works." The
next step's branch (2.1, the brief) ticks 1.3 with what they said, and the date.

## Credit

Written for Ludwright; nothing here is copied. The handoffs follow SPEC.md's "Handoffs for the
rest", and are the ones Part 2 of Ludwright's plan went through for real to set up its demo
game's repo. Showing what will be written as a card, and writing only after a yes, comes from
Claude Code Game Studios' start skill (at abc0de7, MIT), whose onboarding picks a first workflow
rather than setting up accounts. The check's "not checked", for what it couldn't see, follows the
same project's rule that a verdict of not assessed is better than a clean pass with no data.
