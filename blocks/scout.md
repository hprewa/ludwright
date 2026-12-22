# Scout

## What it is

A maintainer skill that looks for outside work that could fill one of Ludwright's slots better
than what fills it now: skills, scripts, MCP servers, Godot addons and services. It searches the
directories in its references, slot by slot. For each candidate, it reads the licence file in the
candidate's own repo, and every file, without installing or running anything. Then it writes
`scout/<date>.md`: each candidate's slot, what it does, its licence with a link to the file read,
its last update, security notes, and a verdict with its reason (module candidate, trial first,
ideas only or not adopted). On the first of each month, a workflow opens a "Scout due" issue if no
report is from that month. The scout also runs at the start of each part.

## Why it's there

New tools for making games with agents appear every month, and a proven piece beats rebuilding
it, as long as it comes in through the module rules. But popularity isn't quality: one study found
a vulnerability in 26.1% of 42,447 skills, and another found 157 malicious ones among 98,380. So the scout reads
before anything else happens, and only reports. `tools/scout.py check` holds every report to what
a decision needs: a slot, a licence read from the source, and a verdict with its reason. It
refuses a module candidate whose licence Ludwright can't copy from, such as a noncommercial one.

## See it work

There is no planted run: the scout works in Ludwright's repo, not in a game's, so the demo's
evaluator has no run of it. Ludwright's CI runs `python3 tools/scout.py check` on every report. Its
tests plant a report with a candidate that has no licence link, no verdict or no slot, and one
with a noncommercial candidate marked as a module candidate, and each fails. They also show the
"Scout due" issue opening in a month with no report, and closing once a report comes.

## Your part

When the "Scout due" issue appears, or a part starts, say "run the scout" in chat, in Ludwright's
repo. Read the report in its pull request, and merge it. If a candidate should come in, say so:
it becomes a module in the part that needs it, through the module path.

## How to check it

`python3 tools/scout.py check` checks every report but the seed, `scout/2026-12-21.md`, which was
done by hand before the check. `python3 tools/scout.py due` says whether the scout is due this
month. `python3 -m unittest tests.test_scout` plants each case.
