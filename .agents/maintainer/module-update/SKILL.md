---
name: module-update
description: "For Ludwright's maintainer, in Ludwright's own repo: update an adapted or vendored module from the outside source it draws on. Read only the upstream changes in the files it draws on, then say that nothing relevant changed, or propose Ludwright's own edits on a branch with the module's evals before and after. Use when Harsh asks to update a module, or an \"Upstream changes for the <module> module\" issue is open."
---

# Module update

A module adapted or vendored from an outside source (SPEC.md, "Plug and play: slots and
modules") pins that source at a commit, in its `module.json`, with the files it draws on and the
licence it came under. Each week, `.github/workflows/upstream.yml` runs
`python3 tools/upstream.py watch --issues`: a module whose files changed upstream gets an issue,
"Upstream changes for the <module> module", and a source whose licence changed gets a blocking
issue. This skill takes the changes, or says why not, from chat. It works only in Ludwright's own
repo, and only when Harsh asks: "update the brief module". The steps go through a pull request,
like any change to Ludwright, and Harsh's merge approves it.

## Rules

- **Only the files drawn on.** Read the changes `upstream.py changes` prints, and nothing else
  of the source. A relevant change in a file the module doesn't draw on yet means taking more:
  add the file to the source's `files`, and say so in the pull request.
- **Nothing from a source whose licence changed**, until Harsh settles its blocking issue.
  `upstream.py changes` refuses until then. Never settle it yourself: closing the issue is his.
- **No raw skills, and licences as SPEC.md says.** Never load or copy an outside SKILL.md as it
  is. Rewrite its ideas in Ludwright's words, with credit. Copy scripts only into a vendored
  module, at the new commit, and only from MIT, Apache-2.0 or BSD sources.
  `python3 tools/modules.py check` refuses any other licence.
- **Read before running.** Read every changed line before anything runs. Never run anything from
  upstream except a vendored module's new scripts, and run those first in a scratch folder with
  no secrets set.
- **The evals decide.** A module update passes the slot's contract and the module's evals before
  and after (`python3 tools/modules.py check --only <module>`); none may get worse.

## Steps

1. **Read the changes.** `python3 tools/upstream.py changes <module>` prints, for each source:
   the commits since the pin in the files drawn on, the diff of those files and nothing else,
   and the commit and licence hash to record when taking them.
   - **Nothing new:** say so, and stop.
   - **Refused for a licence change:** stop. Give Harsh the blocking issue it names and the new
     licence's link. Nothing more is taken from the source until he settles it there. He closes it
     as completed if the new licence still allows adapting with credit (MIT, Apache-2.0 or BSD),
     or as not planned if it doesn't, and the modules stay at their pins.
   - **Refused for a source that can't be read:** tell Harsh what it says; nothing can be taken.
2. **Decide what's relevant.** The source's `took` in `module.json`, and the module's CREDITS.md
   (what came from where, and what was left out), say what this module takes. A change to that
   is relevant; anything else isn't, like other parts of the files, wording Ludwright already
   rewrote, or what CREDITS.md says was left out. Say which is which, a line per change.
3. **Nothing relevant:** propose moving the pin and nothing else, so the watch stops raising
   these changes. On a branch `claude/module-<module>-<first 7 of the new commit>` from
   `origin/main`, set the source's `commit` and `licence_sha256` as step 1 printed them. Leave the
   version as it is, since nothing Ludwright does changes. Then go to step 5.
4. **Something relevant:** on that branch:
   1. Run `python3 tools/modules.py check --only <module>`, and keep what it prints: the evals
      before.
   2. Edit the module's own text and scripts: Ludwright's words, its frame and rules kept. Then
      update CREDITS.md: its commit line, and its table of what came from where.
   3. In `module.json`: set the source's `commit` and `licence_sha256` as step 1 printed them.
      Raise the `version`: the minor number for new behaviour, the patch number for a fix to what
      was taken. Update `took` if what's taken changed.
   4. If the change alters what the slot's check should catch, add an eval for it: a planted bug
      the check must catch, or a fixture it must pass.
   5. Run `python3 tools/modules.py check --only <module>` again, and keep what it prints: the
      evals after. Then run the whole of CI: `GODOT=$(tools/get_godot.sh) tools/ci.sh`.
5. **Pull request.** Commit, push, and open it to `main` with `python3 tools/conductor.py pr`.
   It isn't a PROGRESS.md step: its pull request is its record. Add a DECISIONS.md line only for
   a choice that isn't obvious. The body's headings are What changed upstream (the commits, with
   their links), What changed here, and Evals before and after (both outputs, as printed). It ends
   with "Closes #<n>", for the watch's issue, and the attribution lines. Wait for green CI, fixing
   on the same branch. Then give Harsh the link, with a line per change: taken, or why not.
6. **After the merge.** The next weekly watch finds nothing new since the new pin and closes
   the module's issue. To see it at once, run `python3 tools/upstream.py watch`, which only
   prints.
