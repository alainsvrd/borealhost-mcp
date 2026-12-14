"""The `execute_query` tool must describe the route that exists.

A tool description is the whole contract an agent reads before it acts. This one
promised "INSERT, UPDATE, DELETE, and DDL statements"; the route now runs ONE
bounded read and refuses everything else with HTTP 400 `READ_ONLY`. A tool that
advertises a capability the server refuses produces confident destructive
attempts, one refusal at a time.

The description assertions parse `server.py` as source, so they run without the
`mcp` package installed — the same trick `scripts/check_surface_coverage.py`
uses. The call-path assertion needs the real import and skips without it.

`unittest.TestCase` so it runs under pytest (as CI runs it) and under
`python -m unittest`.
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

DETAIL_EN = (
    "This route runs a single bounded read (SELECT, SHOW, DESCRIBE, EXPLAIN — "
    "one statement, row-limited result). Data and schema changes go through the "
    "typed database operations of the API: /database/optimize/, "
    "/database/search-replace/."
)


def _tool_docstring(name):
    tree = ast.parse(SERVER.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_docstring(node) or ""
    raise AssertionError(f"no tool named {name} in {SERVER}")


class ToolDescriptionTests(unittest.TestCase):

    def test_the_description_no_longer_offers_to_execute_sql(self):
        doc = _tool_docstring("execute_query").lower()
        for banned in ("execute a sql", "execute sql", "insert, update", "ddl"):
            self.assertNotIn(banned, doc, f"stale wording in the tool description: {banned!r}")

    def test_the_description_says_what_the_route_does_and_what_it_refuses(self):
        doc = _tool_docstring("execute_query").lower()
        self.assertIn("bounded read", doc)
        self.assertIn("select", doc)
        self.assertIn("read_only", doc)
        # The refusal is only useful if the agent is told where to go instead.
        self.assertIn("optimize_database", doc)


class ToolErrorTests(unittest.TestCase):
    """FastMCP renders an exception raised inside a tool as the tool's error
    text, so what the agent reads is `str(exception)` — the refusal detail has
    to be in there."""

    def setUp(self):
        try:
            import mcp  # noqa: F401
        except ImportError as e:            # no mcp package here: see the report
            raise unittest.SkipTest(f"the mcp package is not installed ({e})")

    def test_a_refused_write_reaches_the_agent_with_its_detail(self):
        import borealhost_sdk

        from mcp_server import server

        tool = getattr(server.execute_query, "fn", server.execute_query)
        refusal = ApiError(
            code="READ_ONLY",
            message="This route accepts a single bounded read statement.",
            status_code=400,
            detail=DETAIL_EN,
        )
        # The server resolves a client per caller (mcp_server.keyed_client), so the
        # SDK's module-level shim is never called: patch the Client method.
        with patch.object(borealhost_sdk.Client, "execute_query", side_effect=refusal):
            with self.assertRaises(ApiError) as raised:
                tool("example-site", "example_db", "DELETE FROM t")
        self.assertIn("typed database operations", str(raised.exception))
        self.assertIn("/database/optimize/", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
