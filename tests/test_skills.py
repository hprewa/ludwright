"""Skills live once, in .agents/skills/, keep to the Agent Skills standard, and every agent can reach them.
Maintainer skills, for work on Ludwright itself, live in .agents/maintainer/, which the plugin doesn't ship.

The standard's rules, as its reference validator (skills-ref 0.1.1, from agentskills.io) applies
them: SKILL.md starts with YAML frontmatter between `---` lines; the only fields are name,
description, license, compatibility, metadata and allowed-tools; name is at most 64 lowercase
letters, digits and single hyphens, with no hyphen at either end, and matches its folder;
description is 1 to 1024 characters; compatibility is at most 500. This check reads only the
simple YAML our skills use (one `key: value` per line, the value plain or in double quotes) and
refuses anything else, so it is stricter than the standard, never looser.

Reaching them: Claude Code loads a project's skills from .claude/skills/<name>/ and documents
that such an entry may be a symlink, so each skill has a relative symlink there. Agents that
don't load skills read AGENTS.md, which names every skill's SKILL.md.
"""

import json
import os
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINE = re.compile(r"^([a-z][a-z-]*): (.+)$")
YAML_SYMBOLS = tuple("-?:,[]{}#&*!|>'%@`")
# Where skills live: the plugin's, which every game's agent gets, and the maintainer's, for Ludwright's own repo.
SKILL_DIRS = (".agents/skills", ".agents/maintainer")


def frontmatter(text):
    """The frontmatter's fields as a dict, or a string saying why they can't be read."""
    lines = text.split("\n")
    if lines[0] != "---":
        return "SKILL.md must start with a --- line"
    if "---" not in lines[1:]:
        return "the frontmatter has no closing --- line"
    fields = {}
    for line in lines[1:lines.index("---", 1)]:
        m = LINE.match(line)
        if not m:
            return f"can't read {line!r}: write one `key: value` per line"
        key, value = m.groups()
        if key in fields:
            return f"{key} appears twice"
        if value.startswith('"'):
            try:
                value = json.loads(value)
            except ValueError:
                return f"{key}: the quoted value isn't one closed string"
        elif value.startswith(YAML_SYMBOLS) or ": " in value or " #" in value or value.endswith(":"):
            return f"{key}: put the value in double quotes; YAML reads ': ', ' #' or a leading symbol as structure"
        fields[key] = value
    return fields


def skill_problems(folder):
    """Why a skill folder breaks the standard; an empty list when it doesn't."""
    skill = folder / "SKILL.md"
    if not skill.is_file():
        return ["no SKILL.md"]
    fields = frontmatter(skill.read_text(encoding="utf-8"))
    if isinstance(fields, str):
        return [fields]
    problems = [f"{key} isn't a field the standard allows" for key in sorted(set(fields) - FIELDS)]
    name, description = fields.get("name", ""), fields.get("description", "")
    if not NAME.match(name) or len(name) > 64:
        problems.append(f"name {name!r} must be 1 to 64 lowercase letters, digits and single hyphens, "
                        "with no hyphen at either end")
    if name != folder.name:
        problems.append(f"name {name!r} must match its folder, {folder.name!r}")
    if not description.strip() or len(description) > 1024:
        problems.append(f"description must be 1 to 1024 characters (it has {len(description.strip())})")
    if len(fields.get("compatibility", "")) > 500:
        problems.append("compatibility must be at most 500 characters")
    return problems


def skill_folders(root):
    """Every skill folder, from the plugin's and the maintainer's: [(its folder from the root, as text)]."""
    return [f"{where}/{p.name}" for where in SKILL_DIRS if (root / where).is_dir()
            for p in sorted((root / where).iterdir()) if p.is_dir()]


def reach_problems(root):
    """Why a skill can't be reached: from Claude Code through .claude/skills/, or from AGENTS.md."""
    links = root / ".claude" / "skills"
    folders = skill_folders(root)
    if not any(f.startswith(".agents/skills/") for f in folders):
        return ["no skills in .agents/skills/"]
    agents_md = (root / "AGENTS.md").read_text(encoding="utf-8") if (root / "AGENTS.md").is_file() else ""
    problems, names = [], [f.rsplit("/", 1)[1] for f in folders]
    problems += [f"two skills are named {n}: in {' and '.join(f for f in folders if f.endswith('/' + n))}"
                 for n in sorted(set(names)) if names.count(n) > 1]
    for folder in folders:
        name = folder.rsplit("/", 1)[1]
        link, want = links / name, f"../../{folder}"
        if not link.is_symlink():
            problems.append(f".claude/skills/{name} must be a symlink to {want}")
        elif os.readlink(link) != want:
            problems.append(f".claude/skills/{name} points at {os.readlink(link)}, not {want}")
        if f"{folder}/SKILL.md" not in agents_md:
            problems.append(f"AGENTS.md doesn't name {folder}/SKILL.md")
    if links.is_dir():
        problems += [f".claude/skills/{p.name} isn't a skill in .agents/skills/ or .agents/maintainer/, where "
                     "skills live" for p in sorted(links.iterdir()) if p.name not in names]
    return problems


GOOD = '---\nname: demo\ndescription: "Does one thing: well. Use when asked."\n---\n\n# Demo\n'


def make_skill(root, folder, text):
    path = Path(root) / ".agents" / "skills" / folder
    path.mkdir(parents=True)
    (path / "SKILL.md").write_text(text, encoding="utf-8")
    return path


class SkillsTest(unittest.TestCase):
    def test_every_skill_meets_the_standard(self):
        for folder in skill_folders(ROOT):
            with self.subTest(skill=folder):
                self.assertEqual(skill_problems(ROOT / folder), [])

    def test_every_skill_is_reachable(self):
        self.assertEqual(reach_problems(ROOT), [])

    def test_a_good_skill_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(skill_problems(make_skill(tmp, "demo", GOOD)), [])

    def test_planted_breaks_are_caught(self):
        desc = '"Does one thing: well. Use when asked."'
        cases = {
            "colon in a plain value": ("demo", GOOD.replace(desc, "Does one thing: well."), "double quotes"),
            "no frontmatter": ("demo", "# Demo\n", "must start with a --- line"),
            "frontmatter not closed": ("demo", "---\nname: demo\n", "no closing --- line"),
            "capital letters": ("Demo", GOOD.replace("name: demo", "name: Demo"), "lowercase"),
            "double hyphen": ("a--b", GOOD.replace("name: demo", "name: a--b"), "single hyphens"),
            "hyphen at the end": ("demo-", GOOD.replace("name: demo", "name: demo-"), "single hyphens"),
            "name too long": ("a" * 65, GOOD.replace("name: demo", "name: " + "a" * 65), "1 to 64"),
            "name not the folder's": ("other", GOOD, "must match its folder"),
            "no description": ("demo", "---\nname: demo\n---\n", "1 to 1024 characters (it has 0)"),
            "description too long": ("demo", GOOD.replace(desc, "x" * 1025), "1 to 1024 characters (it has 1025)"),
            "unknown field": ("demo", GOOD.replace("\n---\n\n", "\nversion: 1\n---\n\n"), "version isn't a field"),
        }
        for label, (folder, text, expected) in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                problems = skill_problems(make_skill(tmp, folder, text))
                self.assertTrue(any(expected in p for p in problems), f"{label}: {problems}")

    def test_unreachable_skills_are_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(reach_problems(root), ["no skills in .agents/skills/"])
            make_skill(tmp, "demo", GOOD)
            links = root / ".claude" / "skills"
            (links / "demo").mkdir(parents=True)
            self.assertEqual(reach_problems(root), [
                ".claude/skills/demo must be a symlink to ../../.agents/skills/demo",
                "AGENTS.md doesn't name .agents/skills/demo/SKILL.md"])
            (links / "demo").rmdir()
            (links / "demo").symlink_to(root / ".agents" / "skills" / "demo")
            (root / "AGENTS.md").write_text("- `.agents/skills/demo/SKILL.md`\n")
            self.assertEqual(reach_problems(root), [
                f".claude/skills/demo points at {root}/.agents/skills/demo, not ../../.agents/skills/demo"])
            (links / "demo").unlink()
            (links / "demo").symlink_to("../../.agents/skills/demo")
            (links / "old").mkdir()
            self.assertEqual(reach_problems(root), [
                ".claude/skills/old isn't a skill in .agents/skills/ or .agents/maintainer/, where skills live"])
            (links / "old").rmdir()
            self.assertEqual(reach_problems(root), [])
            self.assertEqual((links / "demo" / "SKILL.md").read_text(), GOOD)
            # A maintainer skill is reached the same way, from its own folder.
            tool = root / ".agents" / "maintainer" / "tool"
            tool.mkdir(parents=True)
            (tool / "SKILL.md").write_text(GOOD.replace("name: demo", "name: tool"))
            self.assertEqual(reach_problems(root), [
                ".claude/skills/tool must be a symlink to ../../.agents/maintainer/tool",
                "AGENTS.md doesn't name .agents/maintainer/tool/SKILL.md"])
            (links / "tool").symlink_to("../../.agents/maintainer/tool")
            (root / "AGENTS.md").write_text("- `.agents/skills/demo/SKILL.md`\n- `.agents/maintainer/tool/SKILL.md`\n")
            self.assertEqual(reach_problems(root), [])
            (root / ".agents" / "maintainer" / "demo").mkdir()
            self.assertIn("two skills are named demo: in .agents/skills/demo and .agents/maintainer/demo",
                          reach_problems(root))


class PluginTest(unittest.TestCase):
    """Ludwright is also a Claude Code plugin, from its own repo as a marketplace (README.md, "Make a game with
    Ludwright"): the plugin is the whole repo, and its skills are the ones in .agents/skills/."""

    def test_the_plugin_is_the_repo_with_its_skills(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        # Only .agents/skills/: the maintainer's skills, in .agents/maintainer/, are for Ludwright's own repo.
        self.assertEqual((plugin["name"], plugin["license"], plugin["skills"]), ("ludwright", "MIT", "./.agents/skills/"))
        self.assertTrue((ROOT / plugin["skills"]).is_dir())
        # No version: each commit is the plugin's next one. A fixed version keeps users on it until it changes.
        self.assertNotIn("version", plugin)
        self.assertTrue(plugin["description"].strip())

    def test_the_repo_is_its_marketplace(self):
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual((market["name"], market["owner"]["name"]), ("ludwright", "hprewa"))
        self.assertTrue(market["description"].strip())
        self.assertEqual([(p["name"], p["source"]) for p in market["plugins"]], [("ludwright", "./")])
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("/plugin install ludwright --marketplace hprewa/ludwright\n/ludwright:onboarding\n", readme)


if __name__ == "__main__":
    unittest.main()
