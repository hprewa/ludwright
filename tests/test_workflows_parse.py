"""Every workflow file is valid YAML. GitHub runs none of a workflow it can't parse, and reports
only a failed run with no jobs: 6.7b's first push put an unquoted ": " in a run line, and the
whole game workflow failed that way. Ludwright's CI installs PyYAML (python3-yaml) for this."""

import unittest
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

WORKFLOWS = Path(__file__).resolve().parent.parent / ".github" / "workflows"


@unittest.skipUnless(yaml, "needs PyYAML (python3-yaml)")
class ParseTest(unittest.TestCase):
    def test_every_workflow_parses(self):
        files = sorted(WORKFLOWS.glob("*.yml"))
        self.assertIn("game.yml", [f.name for f in files])
        for f in files:
            with self.subTest(workflow=f.name):
                self.assertIsInstance(yaml.safe_load(f.read_text()), dict)


if __name__ == "__main__":
    unittest.main()
