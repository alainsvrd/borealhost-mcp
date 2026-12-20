"""Every tool tells the MCP host whether it reads, adds, or destroys.

Per the MCP spec a tool with no annotations is presumed destructive, so a host
that asks the human before destructive calls asks before every call — and a
human asked 187 times approves without reading. Reads say readOnlyHint, purely
additive writes say destructiveHint=false, and the rest — including every route
the API holds for confirmation (web/apps/api/destructive.py) — say
destructiveHint=true, so the prompts that remain are the ones that matter.

Run (from mcp/): PYTHONPATH=.:../sdk python -m unittest tests.test_tool_annotations
"""
import unittest

try:
    import mcp  # noqa: F401
except ImportError as e:                       # pragma: no cover
    raise unittest.SkipTest(f"the mcp package is not installed ({e})")

from mcp_server import annotations, server

# MCP tool -> the API route web/apps/api/destructive.py gates.
API_GATED = {
    'decommission', 'delete_account', 'delete_backup', 'delete_snapshot',
    'restore_backup', 'delete_file', 'database_search_replace', 'manage_db_user',
    'terminate_compute_instance', 'delete_compute_volume', 'manage_dns',
    'delete_domain_dns', 'delete_subdomain', 'revoke_api_key',
}


def tools():
    return {t.name: t for t in server.mcp._tool_manager.list_tools()}


class ToolAnnotationTests(unittest.TestCase):

    def test_every_tool_is_annotated(self):
        for name, tool in tools().items():
            with self.subTest(tool=name):
                self.assertIsNotNone(tool.annotations)

    def test_reads_are_read_only(self):
        for name in ('whoami', 'list_backups', 'get_logs', 'read_file', 'execute_query'):
            self.assertTrue(tools()[name].annotations.readOnlyHint, name)

    def test_api_gated_tools_are_destructive(self):
        for name in API_GATED:
            with self.subTest(tool=name):
                ann = tools()[name].annotations
                self.assertFalse(ann.readOnlyHint)
                self.assertTrue(ann.destructiveHint)

    def test_additive_tools_are_not_destructive(self):
        for name in ('create_backup', 'create_snapshot', 'add_cron', 'install_app'):
            ann = tools()[name].annotations
            self.assertFalse(ann.readOnlyHint, name)
            self.assertFalse(ann.destructiveHint, name)

    def test_unknown_tools_default_to_destructive(self):
        self.assertEqual(annotations.classify('some_new_tool'), 'destructive')

    def test_listed_names_are_real_tools(self):
        names = set(tools())
        for bucket in (annotations.READ_ONLY, annotations.ADDITIVE):
            self.assertEqual(set(bucket) - names, set())


if __name__ == '__main__':
    unittest.main()
