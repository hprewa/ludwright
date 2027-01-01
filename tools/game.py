"""A game repo's ludwright.json, and the game's tests through Ludwright's runner.

Every game has a repo of its own. Its CI calls Ludwright's game workflow
(.github/workflows/game.yml) at a pinned Ludwright commit, which checks Ludwright
out into .ludwright/ and runs this from the game repo's root. ludwright.json, at
that root, says where things are; paths are relative to the root:

    {
      "game": "game",                         the Godot project: the folder with project.godot
      "tests": ["tests/game_test.gd"],        the game's tests, run headless by the runner
      "web_tests": ["tests/game_web.js"],     the same plans, played in a browser
      "itch": "https://you.itch.io/your-game" the itch.io page; optional, no prod without it
      "dev_itch": "https://you.itch.io/your-game-dev"
                                              optional, for a private repo: a restricted itch.io
                                              page of its own, where each run puts its dev build
                                              and its page in the evaluator, instead of GitHub
                                              Pages, which is public whatever the repo's visibility
      "pending": ["tests/jump_test.gd"],      optional: tests written before their mechanic is
                                              built (stage 2), their web twins kept out of
                                              web_tests; with it, tests and web_tests may be
                                              empty. CI checks that each pending test fails
                                              (tools/stages.py tests-first), and the step that
                                              builds a mechanic moves its test to tests and
                                              its twin to web_tests
      "person": "pixelfox",                   optional: the handle of the person who makes the
                                              game and approves its steps; onboarding writes it
      "choices": {"dimension": "2D", ...}     optional: the developer choices, all ten (CHOICES
                                              below, SPEC.md's "Developer choices"); onboarding
                                              writes them. A game onboarded before "share
                                              fingerprints" was one has nine, and shares none
      "modules": {"brief": "brief-standin"}   optional: a module for a slot, for each slot whose
                                              module isn't the default (tools/modules.py); each
                                              must be in the Ludwright the game pins, .ludwright/
    }

    python3 .ludwright/tools/game.py check        read ludwright.json and say what it names
    python3 .ludwright/tools/game.py get FIELD    one field, for scripts: game, tests, web_tests,
                                                  itch (as <user>/<game>, butler's target), page,
                                                  dev_itch, dev_page or pending
    python3 .ludwright/tools/game.py test         the tests, through the runner; exit 0 when all pass
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath

LUDWRIGHT = Path(__file__).resolve().parent.parent
CONFIG = "ludwright.json"
# game.py test's runs, with the print of the game they played (game_print), for stages.py.
RUNS = "results/runs.json"
FIELDS = ("game", "tests", "web_tests", "itch", "dev_itch", "pending", "person", "choices", "modules")
ITCH_PAGE = re.compile(r"^https://([a-z0-9_-]+)\.itch\.io/([a-z0-9_-]+)/?$")
HANDLE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,38}$")
# The developer choices (SPEC.md, "Developer choices"): each one's options, its default first, and the
# options Ludwright can't make yet, with the part of its plan (PLAN.md) that brings each, or None while
# no part does. Art, animation and lighting apply from stage 5 (Part 6), so their 2D options are
# all accepted now; a pre-rendered 3D character ends as frames in a 2D game, so it is one of them. "share fingerprints" (tools/fingerprints.py) may be missing, in a game onboarded
# before it was a choice: such a game shares none.
CHOICES = {
    "dimension": (("2D", "2.5D", "3D"), {"2.5D": "Part 9", "3D": "Part 9"}),
    "art": (("AI plus packs", "AI generation", "asset packs", "human artist", "a mix"), {}),
    "animation": (("frame-by-frame", "cut-out rig", "pre-rendered 3D", "3D skeletal"), {"3D skeletal": "Part 9"}),
    "lighting": (("2D lights", "flat", "3D lit"), {"3D lit": "Part 9"}),
    "platform": (("web", "desktop"), {"desktop": None}),
    "rigor": (("light", "standard", "heavy"), {"standard": None, "heavy": None}),
    "mode": (("build it for me", "teach me"), {"teach me": "Part 8"}),
    "team": (("solo", "team with roles"), {"team with roles": None}),
    "guidance": (("explain every block", "brief"), {}),
    "share fingerprints": (("on", "off"), {}),
}
SHARE = "share fingerprints"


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

    # At stage 2 every test is pending, so with a pending list, tests and web_tests may be empty.
    staged = "pending" in data
    config = {"game": game,
              "tests": _files(repo, data, "tests", ".gd", may_be_empty=staged),
              "web_tests": _files(repo, data, "web_tests", ".js", may_be_empty=staged),
              "itch": "", "page": "", "dev_itch": "", "dev_page": "", "pending": None,
              "person": _person(data.get("person")), "choices": _choices(data.get("choices")),
              "modules": _modules(repo, data.get("modules"))}
    if staged:
        config["pending"] = _files(repo, data, "pending", ".gd", may_be_empty=True)
        for path in config["pending"]:
            if path in config["tests"]:
                raise ConfigError(f"{CONFIG}: {path} is in both 'tests' and 'pending': a test is pending "
                                  "until its mechanic is built, then it moves to 'tests'")
        if not config["tests"] and not config["pending"]:
            raise ConfigError(f"{CONFIG}: 'tests' and 'pending' are both empty: list at least one test")
    itch = data.get("itch")
    if itch is not None:
        m = ITCH_PAGE.match(itch) if isinstance(itch, str) else None
        if not m:
            raise ConfigError(f"{CONFIG}: 'itch' must be the page's address, like "
                              f"https://you.itch.io/your-game, not {itch!r}")
        config.update(itch=f"{m[1]}/{m[2]}", page=f"https://{m[1]}.itch.io/{m[2]}")
    dev = data.get("dev_itch")
    if dev is not None:
        m = ITCH_PAGE.match(dev) if isinstance(dev, str) else None
        if not m:
            raise ConfigError(f"{CONFIG}: 'dev_itch' must be the restricted page's address, like "
                              f"https://you.itch.io/your-game-dev, not {dev!r}")
        if f"{m[1]}/{m[2]}" == config["itch"]:
            raise ConfigError(f"{CONFIG}: 'dev_itch' must be a page of its own, not the prod page 'itch' names: "
                              "each run's dev build would replace prod")
        config.update(dev_itch=f"{m[1]}/{m[2]}", dev_page=f"https://{m[1]}.itch.io/{m[2]}")
    return config


def _modules(repo, value):
    """The slots whose module isn't the default, slot to module name, from the Ludwright the game pins (its
    .ludwright/, or this one), or ConfigError."""
    if value is None:
        return {}
    if str(LUDWRIGHT) not in sys.path:
        sys.path.insert(0, str(LUDWRIGHT))
    from tools.modules import ModuleError, game_root, resolve
    try:
        resolve(game_root(repo), value)
    except ModuleError as e:
        raise ConfigError(f"{CONFIG}: {e}")
    return dict(value)


def _person(value):
    """The person's handle, or None when ludwright.json names nobody, or ConfigError."""
    if value is None:
        return None
    if not isinstance(value, str) or not HANDLE.match(value):
        raise ConfigError(f"{CONFIG}: 'person' must be the handle the game's maker goes by, like pixelfox: letters, "
                          "digits, - and _, with no spaces. A handle, not a real name: the repo and its builds are "
                          f"public. Not {value!r}")
    return value


def _choices(value):
    """The developer choices, all ten, or None when ludwright.json has none, or ConfigError."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ConfigError(f"{CONFIG}: 'choices' must be an object of the developer choices, like "
                          '{"dimension": "2D", ...}')
    for name in value:
        if name not in CHOICES:
            raise ConfigError(f"{CONFIG}: unknown choice {name!r} (the choices are {', '.join(CHOICES)})")
    for name, (options, later) in CHOICES.items():
        if name not in value and name == SHARE:
            continue
        if name not in value:
            raise ConfigError(f"{CONFIG}: 'choices' has no {name!r}: list all ten, each at its default, "
                              f'"{options[0]}", unless the person chose otherwise')
        option = value[name]
        if option not in options:
            shown = " or ".join(f'"{o}"' for o in options) if len(options) == 2 else \
                ", ".join(f'"{o}"' for o in options[:-1]) + f' or "{options[-1]}"'
            raise ConfigError(f"{CONFIG}: choice {name!r} is {shown}, not {option!r}")
        if option in later:
            when = f"Ludwright makes it from {later[option]} of its plan" if later[option] else \
                "no part of Ludwright's plan makes it yet"
            raise ConfigError(f'{CONFIG}: choice {name!r} can\'t be "{option}" yet: {when}. Keep "{options[0]}" '
                              "for now; a choice can change later")
    return dict(value)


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


def _files(repo, data, key, suffix, may_be_empty=False):
    if key not in data:
        raise ConfigError(f"{CONFIG}: '{key}' is missing: list the game's {suffix} test files")
    value = data[key]
    if may_be_empty and not isinstance(value, list):
        raise ConfigError(f"{CONFIG}: '{key}' must be a list of {suffix} files, like [\"tests/jump_test{suffix}\"]")
    if not isinstance(value, list) or not (value or may_be_empty):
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


def game_print(repo, config):
    """A hash of the game and its tests as they are now: every file under the game's folder but the ones
    Godot makes as it imports (.godot/, *.import), and each test in "tests". Two runs with the same print
    played the same game with the same tests."""
    h = hashlib.sha256()
    game = repo / config["game"]
    files = sorted(p for p in game.rglob("*") if p.is_file() and ".godot" not in p.relative_to(game).parts
                   and p.suffix != ".import")
    files += [repo / test for test in config["tests"] if (repo / test).is_file()]
    for path in files:
        h.update(path.relative_to(repo).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return h.hexdigest()


def played(repo, config):
    """The runs game.py test made of each test in "tests", {test: record}, when the game and its tests
    are as they were then and each run's log is still there; else {}. stages.py's feature loop check
    uses them rather than play every test a second time."""
    try:
        saved = json.loads((repo / RUNS).read_text())
    except (OSError, ValueError):
        return {}
    runs = saved.get("runs") if isinstance(saved, dict) else None
    if (not isinstance(runs, dict) or saved.get("print") != game_print(repo, config)
            or sorted(runs) != sorted(config["tests"])):
        return {}
    if not all(isinstance(r, dict) and r.get("log") and Path(r["log"]).is_file() for r in runs.values()):
        return {}
    return runs


def run_tests(repo, config):
    """Each test through the runner, one line each; the exit code of the first that didn't pass. The runs
    go to results/runs.json with the game's print (game_print), for stages.py's feature loop check."""
    sys.path.insert(0, str(LUDWRIGHT))
    from runner.run import EXIT_CODES, append_result, run_test
    from tools import fingerprints

    if not config["tests"]:
        n = len(config["pending"] or [])
        print(f"No tests to run yet: {n} {'is' if n == 1 else 'are'} pending, and stages.py tests-first "
              f"checks {'it' if n == 1 else 'them'}.")
        return 0
    code = 0
    print_before = game_print(repo, config)
    (repo / RUNS).unlink(missing_ok=True)
    runs = {}
    for test in config["tests"]:
        record = run_test(repo / test, repo / config["game"], logs_dir=repo / "results" / "logs")
        runs[test] = {**record, "log": str(Path(record["log"]).resolve()) if record.get("log") else None}
        append_result(record, repo / "results" / "results.jsonl")
        fingerprints.test_run(record)
        detail = " ".join(record.get("checkpoints") or []) if record["passed"] else record["reason"]
        print(f"{record['verdict']} {test}: {detail}")
        code = code or EXIT_CODES[record["verdict"]]
    # Only when nothing changed the game while the tests played.
    if game_print(repo, config) == print_before:
        (repo / RUNS).write_text(json.dumps({"print": print_before, "runs": runs}))
    return code


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--repo", default=".", help="the game repo's root (default: here)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    get = sub.add_parser("get")
    get.add_argument("field", choices=("game", "tests", "web_tests", "itch", "page", "dev_itch", "dev_page", "pending"))
    sub.add_parser("test")
    args = p.parse_args(argv)
    if str(LUDWRIGHT) not in sys.path:
        sys.path.insert(0, str(LUDWRIGHT))
    from tools import fingerprints

    fingerprints.place(args.repo)
    try:
        config = load(args.repo)
    except ConfigError as e:
        print(e, file=sys.stderr)
        fingerprints.found([str(e)], "config")
        return 1
    if args.cmd == "get":
        value = config[args.field]
        # One line per file, and nothing when there are none, so a shell loop over them runs no times.
        if args.field in ("tests", "web_tests", "pending"):
            sys.stdout.write("".join(f"{v}\n" for v in value or []))
        else:
            print(value)
        return 0
    if args.cmd == "test":
        return run_tests(Path(args.repo), config)
    dev = (f"{config['dev_page']}, restricted: a private repo's dev builds and run pages" if config["dev_page"]
           else "none: dev builds go to GitHub Pages, from a public repo")
    print(f"{CONFIG}\n  game       {config['game']}\n  tests      {', '.join(config['tests']) or 'none yet'}\n"
          f"  web tests  {', '.join(config['web_tests']) or 'none yet'}\n"
          f"  pending    {', '.join(config['pending'] or []) or 'none'}\n"
          f"  itch.io    {config['page'] or 'none: no prod until ludwright.json names the page'}\n"
          f"  dev page   {dev}\n"
          f"  person     {config['person'] or 'none named'}\n"
          f"  choices    {chosen(config['choices'])}\n"
          f"  modules    the defaults{''.join(f', but {slot}: {name}' if i == 0 else f', {slot}: {name}' for i, (slot, name) in enumerate(config['modules'].items()))}")
    return 0


def chosen(choices):
    """The developer choices in a few words: the defaults, and any that differ."""
    if choices is None:
        return "none yet: onboarding writes them"
    changed = [f"{name}: {choices[name]}" for name, (options, _) in CHOICES.items()
               if name in choices and choices[name] != options[0]]
    if SHARE not in choices:
        changed.append(f"{SHARE}: not chosen, so none are shared")
    return "the defaults" + (f", but {', '.join(changed)}" if changed else "")


if __name__ == "__main__":
    sys.path.insert(0, str(LUDWRIGHT))
    from tools import fingerprints

    sys.exit(fingerprints.run(main, "game", "config"))
