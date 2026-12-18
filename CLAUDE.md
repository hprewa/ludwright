# Ludwright and WrightBench

This repo builds two things:

1. **Ludwright**: a gated, OcaDash-style process for making Godot games with agents, one step at a time.
2. **WrightBench**: a benchmark that scores agent systems by playing the games they make, using hidden tests.

The full spec is in `SPEC.md`. Read it before any work. It is the source of truth.

## How to work in this repo

- Read `PROGRESS.md` first. Do only the next unchecked item. Never jump ahead to a later part.
- Run each step with the conductor skill (`.claude/skills/conductor/SKILL.md`, helper `tools/conductor.py`).
- One step per feature branch. Every step ends with a dev build or a runnable result that Harsh checks.
- Stop and wait for Harsh's approval at the end of each part.
- **Never merge.** Do not run `git merge`, merge or rebase other branches into the working
  branch, or merge pull requests. Commit and push to the working branch only; Harsh does every
  merge. If a push is rejected because the remote has new commits, stop and say so.
- **A merge link every time.** After every push, make sure an open pull request from the working
  branch to `main` exists (open one if not) and give Harsh its link.
- **Start fresh after a merge.** Once the branch's pull request is merged, restart the branch
  from the latest `main` before new work.
- Keep it simple: when something is replaced, delete the old code and docs rather than leaving
  them behind with pointers.
- Log every non-obvious choice in `DECISIONS.md` (append-only, newest at the bottom, dated).
- Update `PROGRESS.md` after every step.

## Rules that stop a weak scaffold (from SPEC.md)

1. Tests before agents. The harness and hidden tests exist before any agent code.
2. The engine decides, the LLM explains. Pass or fail comes from Godot runs and its log, never from an agent saying "done".
3. Walking skeleton first: the smallest full loop works end to end before any stage gets detail.
4. One change per step, with its own test; every earlier test must keep passing.
5. State lives in files, not in chat.
6. A new test must be shown failing on a broken or missing feature before it is trusted.
7. Pinned versions: Godot 4.8 stable. Record model and tool versions with every run.
8. Written gates: each part has "done when" criteria in SPEC.md. "Looks fine" does not move it forward.

## Environment facts already proven

- Godot 4.8 stable runs headless on Linux: `godot --headless --path <proj> -s <script.gd>`.
- `spikes/probe.gd`: builds a floor and player in code, runs 120 physics frames, exits 0 if the player landed and moved. About 2 seconds.
- `spikes/input_probe.gd`: injects a held right-arrow via `Input.parse_input_event`; the game reads it every frame. Exit 0 on pass.
- Download Godot from the official GitHub release and verify it against the release's SHA512-SUMS.txt (match the exact file name; the mono build has its own line).

## Hosting

- Code: personal GitHub repo, separate from any employer work.
- CI: GitHub Actions running Godot headless. Reuse godot-ci (barichello/godot-ci) rather than writing export plumbing.
- Dev builds: GitHub Pages, one per feature branch.
- Prod: merge to main pushes the web build to itch.io with butler. The API key lives in the GitHub secret `BUTLER_API_KEY`, never in code.
- Use Godot's single-threaded web export so it runs on GitHub Pages without special headers. Verify this in Part 2.

## Licences of projects we borrow from

- Claude Code Game Studios: MIT. Skills may be adapted with credit.
- DeviLudo: Elastic License 2.0. Take ideas only; write our own code.
- GameDevBench: Apache-2.0. Its tasks may be reused with attribution.
