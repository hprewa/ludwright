"""Step 2.9a: the demo's win screen says the step went through the conductor.

Screen text is not part of the state contract, so this reads the game's own
source. Harsh checks the screen itself on the dev build and on itch.io.
"""

import re
import unittest
from pathlib import Path

MAIN = Path(__file__).resolve().parent.parent / "games" / "contract_demo" / "main.gd"


class DemoTextTest(unittest.TestCase):
    def test_win_screen_names_the_conductor(self):
        labels = re.search(r'label\.text = (\{.*?\})\[screen\]', MAIN.read_text())
        self.assertIsNotNone(labels, "main.gd no longer sets the label from a screen table")
        self.assertIn('"won": "You win! Delivered by the conductor."', labels.group(1))


if __name__ == "__main__":
    unittest.main()
