---
name: conductor
description: "Run the next PROGRESS.md step of Ludwright, or of a game repo made with it, through the delivery loop, from chat: fresh branch, the change and its test, pull request, green CI, dev link with a handover card, the person's approval (their merge), then a check that prod on itch.io serves the merge. Use when the person asks for the next step, to start or continue a step, for a step's status or dev link, or to check prod after they merge."
---

# Conductor

One step from PROGRESS.md at a time, the same way every time. `tools/conductor.py` does the
mechanical parts; this skill says the order and the rules. SPEC.md ("Delivery workflow") is
the source of the loop; the repo's AGENTS.md rules still hold.

The person is who approves each step by merging it: in a game repo, the handle its
`ludwright.json` names (`"person"`, which onboarding writes); in Ludwright's own repo, and in a
game repo made before onboarding, Harsh. `conductor.py next` names them in its "Waiting on" lines.

It works in Ludwright's own repo and in a game repo. Run the helper from the repo's root: in
Ludwright, `python3 tools/conductor.py`; in a game repo, `python3 .ludwright/tools/conductor.py`,
from Ludwright at the commit the game pins (its README says how). Below, `conductor.py` means
that path. In a game repo, every step has a dev build, and a merge publishes prod; in Ludwright,
neither: main's run is the check.

**Failure fingerprints.** In a game repo, `conductor.py` records what stops it, and a dev build the
person turns down, as anonymous failure fingerprints: rows of codes from fixed lists, with nothing
about the game or the person (README.md, "What Ludwright collects"). It sends what waits as it
ends, while the game's "share fingerprints" choice is on, and says so in one line; every network
call that sends them is in `tools/fingerprints.py`. If the person says "turn off sharing", run
`python3 .ludwright/tools/fingerprints.py off` and commit ludwright.json.

## Rules

- **One step per branch, and only the step `next` names.** Never jump ahead. Items that name
  the person are theirs: report them, never do or tick them.
- **Never merge.** The person's merge is their approval and the only way prod changes.
- **The person never sees a red build.** If CI fails, fix it on the same branch before the
  handover.
- **Tests first** (SPEC rules 1, 4, 6): the step's test exists, is shown failing on the missing
  or broken feature, then passes, and every earlier test still passes.
- **State lives in files.** The branch records its own step in PROGRESS.md (tick, evidence
  line, Now) and logs non-obvious choices in DECISIONS.md, so the merge that approves the step
  also records it.
- **Hand off what you can't do from chat** (AGENTS.md, "Chat first, then handoffs"), and check
  the result yourself before going on.
- **Don't start the next step until the person asks.**

## The loop

1. **Find the step.** Read PROGRESS.md's Now, then run `python3 conductor.py next`. Say
   which step it is, and what waits on the person. If it prints no step, stop and say so.
2. **Branch.** `python3 conductor.py start` makes `claude/part<id>-<words>` from
   `origin/main`. (Needs a clean tree.)
3. **Build it.** The smallest change for this step, with its test. Show the test failing first,
   then passing. Run everything: in Ludwright, `GODOT=$(tools/get_godot.sh) tools/ci.sh`; in a
   game repo, `python3 .ludwright/tools/game.py test`. Update PROGRESS.md
   (AGENTS.md, "Keep the record up to date"): tick the step, add its evidence line, rewrite Now,
   and add the previous step's merge and prod result to its line. Add DECISIONS.md lines for
   anything non-obvious.
4. **Push and open the pull request.** Commit, `git push -u origin <branch>`, then write the
   body to a file and run `python3 conductor.py pr --title "Part <id>: ..." --body-file <file>`.
   It reuses the open pull request if there is one. The body has the headings What it does,
   Checked and Not yet checked, and ends with the attribution lines.
5. **Wait for green.** `python3 conductor.py status` lists the run's jobs: the game workflow's
   game / tests, game / web and game / dev (in Ludwright, after its own job, ludwright). Wait
   until they finish; if one fails, read its log (`gh api repos/<owner>/<repo>/actions/jobs/<id>/logs`),
   fix on the same branch, and go back to 4.
6. **Hand over.** `python3 conductor.py handover --step <id> --line "built: ..." --line "not assessed: ..."`
   prints the card: dev link and the run in the evaluator (in a game repo), pull request, CI,
   one line per check marked built, missing, broken or not assessed, ending with what their merge
   does. In a game repo, the card's first lines are the brief's, marked as the stage check in
   CI's game / tests job marked them; each `--line` comes after. (`--step`, because the branch
   has already ticked its step.) Post it to the person with what to try, and explain
   each new or changed block: what it is, why it's there, how to see it work.
7. **The person decides.** Fixes: back to 3 on the same branch, then a new handover. Approval: they
   merge the pull request. If they turn the dev build down, ask which of the evaluator's reasons
   it is (its run page lists them, each with the word to say: wont-run, not-asked, controls,
   difficulty, looks, regression or other), run `python3 conductor.py reject <reason>`, then back
   to 3 with what they said.
8. **Check prod.** When they say it is merged: `python3 conductor.py prod`. Wait for main's
   run to finish. In a game repo it must show prod serving main's commit on itch.io; in Ludwright,
   main's run must be green. Then `python3 gates.py ruleset` (beside `conductor.py`) must show
   main taking green merges only; if it doesn't, run it with `--apply`, or hand the ruleset off
   (Settings, Rules, Rulesets) when the agent's token can't change settings. If anything failed, say
   what, and fix it on a fresh branch from main (AGENTS.md: start fresh after a merge). The next
   step's branch adds the merge date and what prod serves to this step's evidence line.

## Updating Ludwright (in a game repo)

A game pins one Ludwright commit, in its workflows: `ludwright.yml`, its CI, and
`ludwright-update.yml`, the weekly check. Its `.ludwright/` is the same commit. When Ludwright's
main moves past the pin, the weekly check opens one issue, "Ludwright has updates", saying what
changed. When the person says "update Ludwright":

1. **Update.** On a clean tree, run `python3 .ludwright/tools/conductor.py update`. It checks
   `.ludwright/` out at Ludwright's newest commit on main, then hands over to that commit's
   conductor. That conductor makes `claude/update-ludwright-<commit>` from `origin/main`, moves
   every pin of Ludwright in `.github/workflows/` to the newest commit, and adds any workflow from
   Ludwright's starter that the game lacks. It commits that, then prints what changed in
   Ludwright. If it says the game is up to date, say so and stop. A game that pins a Ludwright
   from before `update` existed gets "invalid choice: 'update'". For that game, first run
   `git -C .ludwright fetch -q origin main && git -C .ludwright checkout -q FETCH_HEAD`, then run
   `update` again.
2. **Read what changed** and tell the person, in plain words, what it means for their game. Say
   which checks are new or stricter, and which skills changed.
3. **Run the tests** with the newer `.ludwright/`: `python3 .ludwright/tools/game.py test`. If a
   check that passed before fails now, report it, and fix the game on the same branch, in its own
   commit, before going on.
4. **Then as for any step,** from step 4 of the loop: push, `pr` (titled "Update Ludwright to
   <commit>"), green CI, and the handover card with the dev build. On the update's branch,
   `handover` (with no `--step`) heads the card "Update Ludwright to <commit>". The person's merge
   approves the update. If anything goes wrong after it, reverting that merge rolls the game back
   to the old pin.

The update isn't a PROGRESS.md step. Don't tick anything for it; its pull request is its record.
