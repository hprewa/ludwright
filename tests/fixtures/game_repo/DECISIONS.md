# Decisions

Append-only. Newest at the bottom. Each entry: date, decision, why. The game workflow's tests job
fails if an old line changes (tools/gates.py).

- 2026-12-20: This fixture is a frozen copy of the demo (hprewa/ludwright-demo), laid out as a game repo, with no assets. Why: Ludwright's tests and CI run the game workflow on it without depending on another repo.
