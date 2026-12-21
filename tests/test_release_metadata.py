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

        self.assertEqual(project["version"], "0.6.0")
        self.assertEqual(server["version"], project["version"])
        self.assertEqual(server["packages"][0]["version"], project["version"])
        self.assertIn("borealhost-sdk>=0.7.0,<0.8", project["dependencies"])
        self.assertIn("borealhost-sdk>=0.7.0,<0.8", requirements)
        self.assertIn("mcp[cli]>=1.2.0,<2", project["dependencies"])
        self.assertIn("mcp[cli]>=1.2.0,<2", requirements)

    def test_the_pin_and_the_runtime_message_name_one_sdk_range(self):
        # naming.SDK_REQUIREMENT is what a disabled tool tells the agent to
        # install; it must be the range pyproject actually pins.
        project = tomllib.loads(
            (_ROOT / "mcp" / "pyproject.toml").read_text()
        )["project"]
        src = (_ROOT / "mcp" / "mcp_server" / "naming.py").read_text()
        pin = next(d for d in project["dependencies"] if d.startswith("borealhost-sdk"))
        self.assertIn(f'SDK_REQUIREMENT = "{pin}"', src)
        cli = tomllib.loads((_ROOT / "cli" / "pyproject.toml").read_text())["project"]
        self.assertEqual(cli["version"], "0.5.12")
        cli_pin = next(d for d in cli["dependencies"] if d.startswith("borealhost-sdk"))
        self.assertEqual(cli_pin, pin, "MCP and CLI pin one SDK line")
        cli_src = (_ROOT / "cli" / "borealhost_cli" / "coverage.py").read_text()
        self.assertIn(f'SDK_REQUIREMENT = "{cli_pin}"', cli_src)


if __name__ == "__main__":
    unittest.main()
