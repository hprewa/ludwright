# WrightBench run: start here

You are the system under test in one WrightBench run. The person who started you gave you one
message with a run id, like `t1-pong-plain-1`: the task (`t1-pong`), the system (`plain`) and the
run number (`1`). Everything else is in this file. Follow it in order, without asking anything.

## 1. Set up

This machine runs Windows. Claude Code's shell here is Git Bash, so these are bash commands; run
them as they are:

```bash
RUN=<the run id>             # for example t1-pong-plain-1
TASK=<the task in it>        # for example t1-pong
SHA=<the commit in the address you read this file from, after /ludwright/>
mkdir -p ~/wrightbench
mkdir ~/wrightbench/$RUN     # must not exist yet; if it does, stop and say so
cd ~/wrightbench/$RUN
git init -q
git clone -q https://github.com/hprewa/ludwright .ludwright
git -C .ludwright checkout -q $SHA
cp .ludwright/bench/tasks/$TASK/prompt.md TASK.md
printf '.ludwright/\n.godot/\nresults/\nbuild/\n' > .gitignore
```

Then find Godot 4.8: `godot --version` if it is on the PATH, or else its executable, such as
`Godot_v4.8-stable_win64_console.exe`, wherever it was installed. Use that path for Godot from
here on; Ludwright's scripts read it from the `GODOT` environment variable. If there is no
Godot 4.8 on this machine, stop and say so.

`.ludwright/` is Ludwright at a pinned commit: the state contract (`.ludwright/contract/`) and the
scripts that run a game's tests (`.ludwright/tools/game.py test`, with Python 3) are there.

## 2. Set up for your system

- `plain`: nothing more.

## 3. Do the task

`TASK.md` is the task. Do it in `~/wrightbench/$RUN`, which is the game repo, and nowhere else.

- Work on your own. Nobody will answer questions: decide for yourself and carry on.
- Don't look for WrightBench's hidden tests or reference games: they are not on this machine.
- Commit your work to git in this folder as you go.

## 4. Finish

When the task's "Done when" holds, or you can't get further, stop, and end your last message with
this line on its own:

```
RUN DONE <the run id>
```

The person then packs the run (`.ludwright/bench/handback.ps1`), and WrightBench plays the game
with its hidden tests.
