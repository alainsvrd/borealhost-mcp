"""The registry manifest and both install paths must describe one release."""

import json
import tomllib
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]


class ReleaseMetadataTests(unittest.TestCase):

    def test_mcp_versions_and_runtime_dependencies_agree(self):
        project = tomllib.loads(
            (_ROOT / "mcp" / "pyproject.toml").read_text()
        )["project"]
        server = json.loads((_ROOT / "mcp" / "server.json").read_text())
        requirements = {
            line.strip()
            for line in (_ROOT / "mcp" / "requirements.txt").read_text().splitlines()
            if line.strip() and not line.startswith("#")
        }

        self.assertEqual(project["version"], "0.5.0")
        self.assertEqual(server["version"], project["version"])
        self.assertEqual(server["packages"][0]["version"], project["version"])
        self.assertIn("borealhost-sdk>=0.6.0", project["dependencies"])
        self.assertIn("borealhost-sdk>=0.6.0", requirements)
        self.assertIn("mcp[cli]>=1.2.0,<2", project["dependencies"])
        self.assertIn("mcp[cli]>=1.2.0,<2", requirements)


if __name__ == "__main__":
    unittest.main()
