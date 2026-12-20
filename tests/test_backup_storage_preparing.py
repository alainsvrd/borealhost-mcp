"""`create_backup` on a new server whose backup storage is being prepared.

The API answers 409 BACKUP_STORAGE_PREPARING + Retry-After and creates nothing.
FastMCP renders a tool's exception as `str(exception)`, so the code, the message
and the retry delay must all be in there, and the tool description has to tell
the agent this is "wait and call again", not a failure to report.

The description assertion parses server.py as source (runs without `mcp`); the
call-path assertion needs the real import and skips without it.
"""

import ast
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "mcp"))
sys.path.insert(0, str(_ROOT / "sdk"))

from borealhost_sdk.exceptions import ApiError  # noqa: E402

SERVER = _ROOT / "mcp" / "mcp_server" / "server.py"
MESSAGE = ("Backup storage for this server is being prepared. "
           "No backup was created; retry in a minute.")


def _tool_docstring(name):
    tree = ast.parse(SERVER.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_docstring(node) or ""
    raise AssertionError(f"no tool named {name} in {SERVER}")


class DescriptionTests(unittest.TestCase):

    def test_the_description_names_the_code_and_says_retry(self):
        doc = _tool_docstring("create_backup")
        self.assertIn("BACKUP_STORAGE_PREPARING", doc)
        self.assertIn("call create_backup() again", doc)
        for banned in ("box1", "box2", "vault", "voucher", "agent_id"):
            self.assertNotIn(banned, doc.lower())


class ToolErrorTests(unittest.TestCase):

    def setUp(self):
        try:
            import mcp  # noqa: F401
        except ImportError as e:
            raise unittest.SkipTest(f"the mcp package is not installed ({e})")

    def test_the_refusal_reaches_the_agent_with_its_retry_delay(self):
        import borealhost_sdk

        from mcp_server import server

        tool = getattr(server.create_backup, "fn", server.create_backup)
        refusal = ApiError(code="BACKUP_STORAGE_PREPARING", message=MESSAGE,
                           status_code=409, retry_after="60")
        with patch.object(borealhost_sdk.Client, "create_backup", side_effect=refusal):
            with self.assertRaises(ApiError) as raised:
                tool("example-site")
        text = str(raised.exception)
        self.assertIn("BACKUP_STORAGE_PREPARING", text)
        self.assertIn("No backup was created", text)
        self.assertIn("Retry after 60 seconds.", text)


if __name__ == "__main__":
    unittest.main()
