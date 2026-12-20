# WrightBench runs

How a system is run on a task and scored. The tasks' prompts are here, in `tasks/`; their
reference games and hidden tests are in the private task repo, hprewa/wrightbench-tasks, which
the system under test never sees.

## The rule: one prompt

A run starts with one message to a fresh Claude Code, and nothing else from a person:

```
WrightBench run <run id>. Read https://raw.githubusercontent.com/hprewa/ludwright/<commit>/bench/START.md and follow it.
```

Everything else the system needs, its setup included, is in `START.md` at that Ludwright commit:
the folder to make, Ludwright's state contract to fetch, the task's prompt to copy, Godot to find,
how to work and how to finish. Nobody sets anything up by hand inside the run, so every run of a
system starts the same way, and a run can be repeated from its id and commit alone.

A run id is `<task>-<system>-<n>`, such as `t1-pong-plain-1`: the task's folder name here, the
system (`plain` is Claude Code with nothing added), and the run's number. `<commit>` is Ludwright's
commit for the whole round, the same for every run in it.

## Running one (Harsh, on Windows)

Use the isolated Windows user, which has Claude Code (signed in to the Claude subscription),
Git, Python 3 and Godot 4.8, and nothing else.

1. Open PowerShell and start a fresh Claude Code with the round's model and no permission
   prompts. The user is isolated, so nothing outside it can be touched:
   `claude --model opus --dangerously-skip-permissions`
2. Paste the one prompt, with the run id and the round's commit.
3. Leave it to work. If it asks a question, the only answer is `Decide for yourself and carry on.`
   Each one counts as a time a person stepped in. Don't type anything else.
4. It ends with `RUN DONE <run id>`. If it hasn't after 60 minutes, press Esc to stop it.
   Then type `/exit` straight away: nothing else in that session. It doesn't pack or upload the
   run; you do, next. (The scorer ends the run at `RUN DONE`, so anything typed after it isn't
   counted, but the handback must come after `/exit` to carry the whole session.)
5. Pack the run, in PowerShell:
   `powershell -ExecutionPolicy Bypass -File $HOME\wrightbench\<run id>\.ludwright\bench\handback.ps1 <run id>`
   It writes `%USERPROFILE%\wrightbench\<run id>.tar.gz`: the folder the system worked in and its
   session's transcript. To pack again, delete that file first.
6. Move that file to your own Windows user, and upload it to the task repo on GitHub: Add file,
   Upload files, into a folder `inbox/`, then "Create a new branch" named `run/<run id>` and press
   the green button to commit. It's there when
   `https://github.com/hprewa/wrightbench-tasks/tree/run/<run id>/inbox` shows it. Then say so.

## Scoring one

From the task repo's checkout, with Ludwright beside it:

```
python3 ../ludwright/bench/score.py inbox/<run id>.tar.gz --task <task> --out runs
```

It unpacks the run into `runs/<run id>/` and plays the game the system made on a fresh copy, with
the task's hidden tests and Ludwright's standard web export preset:

- each headless hidden test through the runner;
- each web test in headless Chromium, with the keyboard and on an emulated phone;
- the game alone for 2 seconds, counting the errors and warnings in Godot's log (clean boot);
- its scripts' size (code health).

From the transcript it reads the model, tokens, minutes, turns and the times a person stepped in.
The result goes to `runs/<run id>/result.json` and a line in `runs/results.jsonl`. The logs,
screenshots and web build are kept beside it. To score a kept run again, pass its folder
`runs/<run id>` in place of the archive.

`--no-web` skips the browser plays. Ludwright's tests (`tests/test_bench.py`) use it, with stand-in
runs on the fixture game.
