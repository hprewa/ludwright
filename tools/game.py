"""A game repo's ludwright.json, and the game's tests through Ludwright's runner.

Every game has a repo of its own. Its CI calls Ludwright's game workflow
(.github/workflows/game.yml) at a pinned Ludwright commit, which checks Ludwright
out into .ludwright/ and runs this from the game repo's root. ludwright.json, at
that root, says where things are; paths are relative to the root:

    {
      "game": "game",                         the Godot project: the folder with project.godot
      "tests": ["tests/game_test.gd"],        hidden tests, run headless by the runner
      "web_tests": ["tests/game_web.js"],     the same plans, played in a browser
      "itch": "https://you.itch.io/your-game" the itch.io page; optional, no prod without it
    }

    python3 .ludwright/tools/game.py check        read ludwright.json and say what it names
    python3 .ludwright/tools/game.py get FIELD    one field, for scripts: game, tests, web_tests,
                                                  itch (as <user>/<game>, butler's target) or page
    python3 .ludwright/tools/game.py test         the tests, through the runner; exit 0 when all pass
"""

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath

LUDWRIGHT = Path(__file__).resolve().parent.parent
CONFIG = "ludwright.json"
FIELDS = ("game", "tests", "web_tests", "itch")
ITCH_PAGE = re.compile(r"^https://([a-z0-9_-]+)\.itch\.io/([a-z0-9_-]+)/?$")


class ConfigError(Exception):
    """ludwright.json is missing or wrong; the message says what to fix."""


def load(repo="."):
    """The checked config of the game repo at `repo`, or ConfigError."""
    repo = Path(repo)
    path = repo / CONFIG
    if not path.is_file():
        raise ConfigError(f"no {CONFIG} in {repo.resolve()}: a game repo needs one at its root, "
                          "saying where the game, its tests and its itch.io page are")
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        raise ConfigError(f"{CONFIG} is not valid JSON: {e.msg}, line {e.lineno} column {e.colno}")
    if not isinstance(data, dict):
        raise ConfigError(f'{CONFIG} must be a JSON object, like {{"game": "game", ...}}')
    for key in data:
        if key not in FIELDS:
            raise ConfigError(f"{CONFIG}: unknown field '{key}' (the fields are {', '.join(FIELDS)})")

    if data.get("game") is None:
        raise ConfigError(f"{CONFIG}: 'game' is missing: the folder with the game's project.godot")
    game = _relative(data["game"], "game")
    if not (repo / game / "project.godot").is_file():
        raise ConfigError(f"{CONFIG}: 'game' is {game}, but there is no project.godot in it")
    presets = repo / game / "export_presets.cfg"
    if not presets.is_file() or not re.search(r'^name="Web"$', presets.read_text(), re.M):
        raise ConfigError(f"{CONFIG}: the game in {game} has no Web export preset: "
                          "add one named Web in Godot (Project, Export)")

    config = {"game": game,
              "tests": _files(repo, data, "tests", ".gd"),
              "web_tests": _files(repo, data, "web_tests", ".js"),
              "itch": "", "page": ""}
    itch = data.get("itch")
    if itch is not None:
        m = ITCH_PAGE.match(itch) if isinstance(itch, str) else None
        if not m:
            raise ConfigError(f"{CONFIG}: 'itch' must be the page's address, like "
                              f"https://you.itch.io/your-game, not {itch!r}")
        config.update(itch=f"{m[1]}/{m[2]}", page=f"https://{m[1]}.itch.io/{m[2]}")
    return config


def _relative(value, key):
    """`value` as a tidy path inside the repo, or ConfigError."""
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{CONFIG}: '{key}' must be a path, like \"game\"")
    if any(ord(c) < 32 for c in value):
        raise ConfigError(f"{CONFIG}: '{key}' must be a path on one line, not {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value:
        raise ConfigError(f"{CONFIG}: '{key}' must be a path inside the repo, from its root, not {value!r}")
    return str(path)


def _files(repo, data, key, suffix):
    if key not in data:
        raise ConfigError(f"{CONFIG}: '{key}' is missing: list the game's {suffix} test files")
    value = data[key]
    if not isinstance(value, list) or not value:
        raise ConfigError(f"{CONFIG}: '{key}' must be a list of at least one {suffix} file, "
                          f"like [\"tests/game_test{suffix}\"]")
    files = []
    for item in value:
        path = _relative(item, key)
        if not path.endswith(suffix):
            raise ConfigError(f"{CONFIG}: in '{key}', {path} must be a {suffix} file")
        if not (repo / path).is_file():
            raise ConfigError(f"{CONFIG}: in '{key}', {path} is not found")
        files.append(path)
    return files


def run_tests(repo, config):
    """Each test through the runner, one line each; the exit code of the first that didn't pass."""
    sys.path.insert(0, str(LUDWRIGHT))
    from runner.run import EXIT_CODES, append_result, run_test

    code = 0
    for test in config["tests"]:
        record = run_test(repo / test, repo / config["game"], logs_dir=repo / "results" / "logs")
        append_result(record, repo / "results" / "results.jsonl")
        detail = " ".join(record.get("checkpoints") or []) if record["passed"] else record["reason"]
        print(f"{record['verdict']} {test}: {detail}")
        code = code or EXIT_CODES[record["verdict"]]
    return code


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--repo", default=".", help="the game repo's root (default: here)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    get = sub.add_parser("get")
    get.add_argument("field", choices=("game", "tests", "web_tests", "itch", "page"))
    sub.add_parser("test")
    args = p.parse_args(argv)
    try:
        config = load(args.repo)
    except ConfigError as e:
        print(e, file=sys.stderr)
        return 1
    if args.cmd == "get":
        value = config[args.field]
        print("\n".join(value) if isinstance(value, list) else value)
        return 0
    if args.cmd == "test":
        return run_tests(Path(args.repo), config)
    print(f"{CONFIG}\n  game       {config['game']}\n  tests      {', '.join(config['tests'])}\n"
          f"  web tests  {', '.join(config['web_tests'])}\n"
          f"  itch.io    {config['page'] or 'none: no prod until ludwright.json names the page'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
