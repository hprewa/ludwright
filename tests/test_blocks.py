"""Block cards (blocks/): one per block built so far, each with the same five sections, and each
planted bug shown on its block's card by a run in the demo's evaluator."""

import json
import re
import unittest
from pathlib import Path

# The plants the cards show: the fixture's, which are the demo's.
PLANTS = json.loads((Path(__file__).resolve().parent / "fixtures" / "game_repo" / "plants.json").read_text())

BLOCKS = Path(__file__).resolve().parent.parent / "blocks"
CARDS = {"runner": "Runner", "verdicts": "Verdicts", "state-contract": "State contract", "ci": "CI",
         "dev-builds": "Dev builds", "prod": "Prod", "conductor": "Conductor", "game-repos": "Game repos",
         "evaluator": "Evaluator", "onboarding": "Onboarding", "brief": "Brief", "style-guide": "Style guide",
         "tests-first": "Tests first", "walking-skeleton": "Walking skeleton", "feature-loop": "Feature loop",
         "modules": "Modules",
         "fingerprints": "Failure fingerprints", "updates": "Updates", "scout": "Scout"}
SECTIONS = ["What it is", "Why it's there", "See it work", "Your part", "How to check it"]
RUN = re.compile(r"\]\(https://hprewa\.github\.io/ludwright-demo/evaluator/#run=\d+\)")


def section(text, name):
    return text.split(f"## {name}\n", 1)[1].split("\n## ", 1)[0]


class BlockCardsTest(unittest.TestCase):
    def test_every_block_has_a_card_listed_in_order(self):
        index = (BLOCKS / "README.md").read_text()
        self.assertEqual(sorted(p.stem for p in BLOCKS.glob("*.md") if p.stem != "README"), sorted(CARDS))
        listed = re.findall(r"\| \[([^\]]+)\]\(([a-z-]+)\.md\)", index)
        self.assertEqual([(title, stem) for stem, title in CARDS.items()], listed)

    def test_every_card_has_the_five_sections(self):
        for stem, title in CARDS.items():
            text = (BLOCKS / f"{stem}.md").read_text()
            with self.subTest(stem):
                self.assertTrue(text.startswith(f"# {title}\n"))
                self.assertEqual(re.findall(r"^## (.+)$", text, re.M), SECTIONS)
                for name in SECTIONS:
                    self.assertTrue(section(text, name).strip(), name)

    def test_each_plant_is_shown_failing_on_its_blocks_card(self):
        for name, p in PLANTS.items():
            stem = next(s for s, t in CARDS.items() if t.lower() == p["block"].lower())
            see = section((BLOCKS / f"{stem}.md").read_text(), "See it work")
            with self.subTest(name):
                self.assertIn(f"`plant.py {name}`", see)
                self.assertRegex(see, RUN)
                self.assertIn(p.get("expect", {}).get("verdict", "FAIL"), see)  # a run stopped by CI is a FAIL

    def test_a_card_without_a_plant_says_why(self):
        planted = {p["block"].lower() for p in PLANTS.values()}
        for stem, title in CARDS.items():
            if title.lower() not in planted:
                self.assertIn("There is no planted run", section((BLOCKS / f"{stem}.md").read_text(), "See it work"), stem)


if __name__ == "__main__":
    unittest.main()
