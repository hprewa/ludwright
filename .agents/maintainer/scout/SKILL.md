---
name: scout
description: "For Ludwright's maintainer, in Ludwright's own repo: look for outside work (skills, scripts, MCP servers, Godot addons, services) that fills one of Ludwright's slots better than what fills it now. Read each candidate's licence file and every file, never installing or running anything, and write scout/<date>.md: each candidate's slot, what it does, its licence, its last update, security notes and a verdict. Use when Harsh asks to run the scout, when the \"Scout due\" issue is open, or at the start of each part."
---

# Scout

Ludwright's process is made of slots (SPEC.md, "Plug and play: slots and modules"), and new tools
that could fill them appear every month. The scout finds them, reads them and reports, so that a
proven piece can come in as a module instead of being rebuilt. It never brings anything in itself.
A candidate Harsh picks becomes a module in the part that needs it, through the module path and
its rules.

It runs from chat, in Ludwright's own repo, when Harsh says "run the scout": at the start of each
part, and when the monthly "Scout due" issue is open (`.github/workflows/scout.yml`, which runs
`python3 tools/scout.py due`). The first report, `scout/2026-12-21.md`, was done by hand before
this skill, and is its seed. Its directories are this skill's references, and the next report
reads its candidates again, as its licences weren't read from each source.

## Rules

- **Never install or run anything you find:** no install command, script, MCP server, addon or
  demo. The scout only reads and reports.
- **Read the licence from the source.** Each candidate's licence comes from its own licence
  file, in its own repo, at the commit you read. Never take it from a directory's label or a
  README badge. Link that file in the report. A service has no licence file: link its terms.
- **Read every file** of any candidate you might call a module candidate or a trial: its
  scripts, hooks, workflows and skills. Name any binary or code that can't be read. Clone it
  shallow into a temporary folder outside any repo, with no secrets set, so no agent there
  loads its skills or runs its hooks.
- **Licences, as SPEC.md says.** Only MIT, Apache-2.0 or BSD work may ever be copied or
  adapted. A module candidate has one of those licences, or is a service nothing is copied from.
  Anything else (LGPL, GPL, noncommercial, Elastic, Business Source, no licence) is ideas only at
  most. Write each licence as its SPDX id, as its licence file says (MIT, Apache-2.0,
  BSD-2-Clause, BSD-3-Clause): `python3 tools/scout.py check` reads those, and refuses a module
  candidate under any other licence.
- **Popularity isn't quality.** Install counts and stars say how often a thing is used, not
  whether it is good or safe. One study found a vulnerability in 26.1% of 42,447 skills, and
  another found 157 malicious ones among 98,380 (`scout/2026-12-21.md`, Security).

## Steps

1. **Start from the last report.** Read the newest report in `scout/` (at first, the seed),
   SPEC.md's table of slots, and PLAN.md's parts. Choose the slots: at the start of a part, the
   slots that part builds; for the monthly scout, every slot of the current part and the next.
   Say which, and why.
2. **Search, slot by slot.** Search each directory in `references/directories.md` for each
   slot, in the words a maker would use (for art-process: sprite sheet, slicing, atlas,
   SpriteFrames). Read again each candidate of the last report whose verdict was module candidate
   or trial first, or whose licence wasn't read, and each lead in `references/leads.md`, tools
   come across between scouts; the report's pull request takes off that list every lead it gave
   a verdict. A new directory that indexes such work goes into
   `references/directories.md`, in the same pull request.
3. **Read each candidate** that might fill a slot: its repo or site; its licence file, linked at
   the commit you read; the date of its latest commit or release; and every file, for any you
   might call a module candidate or a trial. Note under security what you found: what its scripts
   do, the hosts they reach, install hooks, binaries or code that can't be read, and anything that
   writes outside its own folder.
4. **Give each a verdict, with its reason.**
   - Module candidate: its licence allows it, it reads clean, and it would fill its slot better
     than the module there now, or, for a slot still empty, than one Ludwright would write. For a
     slot a module fills (the stage slots, for now), `python3 tools/modules.py which <slot>` names
     its instructions, and its evals show what it does.
   - Trial first: a spike must decide.
   - Ideas only: its licence or its design rules out copying, so Ludwright writes its own.
   - Not adopted.
5. **Write the report,** `scout/<today>.md`, from `references/report-template.md`. Make one
   table of candidates per slot or stage, with every cell filled. Anything that fills no slot
   goes under "Seen, for no slot", never in a table.
6. **Check it.** `python3 tools/scout.py check scout/<today>.md` must pass. Fix the report,
   never the check.
7. **Pull request.**
   1. On a branch `claude/scout-<today>` from `origin/main`, commit the report and any new
      directories, then push.
   2. Write its body to a file outside the repo, then open the pull request to `main` with
      `python3 tools/conductor.py pr --title "Scout report, <today>" --body-file <that file>`.
      The body says why it ran; lists the module candidates and trials, each with its
      slot and the part that needs it; names any verdict that changed since the last report; and
      ends with "Closes #<n>" for the "Scout due" issue, if one is open. It isn't a PROGRESS.md
      step.
   3. Wait for green CI, then give Harsh the link. He picks what comes in, and a candidate he
      picks becomes a module in the part that needs it.
