# Scout report, YYYY-MM-DD

Why this scout ran: the monthly "Scout due" issue (#n), or the start of Part N. Which slots it
looked at, and why those. What stands out, in two or three sentences: the candidates worth a
decision, and each verdict that changed since the last report, `scout/<its date>.md`.

Verdicts:

- **Module candidate:** may come in as a module when the part that needs it starts, through the
  module path (SPEC.md, "Plug and play"). Its licence is MIT, Apache-2.0 or BSD, or it is a
  service nothing is copied from.
- **Trial first:** a spike decides before it becomes a candidate.
- **Ideas only:** its licence, or its design, rules out copying; Ludwright writes its own.
- **Not adopted:** with the reason.

## Where it looked

| Directory | Searched for |
| --- | --- |
| A directory from the skill's `references/directories.md` | The slots, and the words searched |

## A slot, or the stage its slots belong to

| Candidate | Slot | What it does | Licence | Last update | Security | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| [Its name](https://its-repo-or-site) | A slot from SPEC.md's table | One line | [Its SPDX id, as its licence file says](https://the-licence-file-at-the-commit-read) | The date of its latest commit or release | Read every file at the commit read: what its scripts do, the hosts they reach, install hooks, binaries or code that can't be read | Module candidate, Trial first, Ideas only or Not adopted: the reason |

## Seen, for no slot

Anything worth knowing that fills no slot (an editor tool a developer may add, a system to score in
WrightBench), one line each with its link. `tools/scout.py check` reads only the tables of
candidates.

## Security

What a person should know before any of these comes near a game: a script that reaches the
network, a binary, an install hook, code that can't be read.
