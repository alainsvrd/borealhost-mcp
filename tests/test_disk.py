"""MCP tools preserve the disk quote-then-confirm contract."""

import ast
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root / part) for part in ('mcp', 'sdk')]

from mcp_server.naming import SDK_TO_MCP, validate


class DiskToolTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse((root / 'mcp/mcp_server/server.py').read_text())
        wanted = {'get_disk', 'preview_disk_change', 'change_disk'}
        nodes = [node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name in wanted]
        self.assertEqual({node.name for node in nodes}, wanted)
        self.docs = {node.name: ast.get_docstring(node) for node in nodes}
        for node in nodes:
            self.assertTrue(any(
                isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute)
                and d.func.attr == 'tool' for d in node.decorator_list))
            node.decorator_list = []
        self.client = Mock()
        scope = {'api_client': self.client}
        exec(compile(ast.Module(body=nodes, type_ignores=[]),
                     'actual-disk-tools', 'exec'), scope)
        self.tools = {name: scope[name] for name in wanted}

    def test_tools_forward_the_exact_quote_flow(self):
        self.client.get_disk.return_value = {'entitled_disk_gb': 20}
        self.client.preview_disk_change.return_value = {
            'amount_display': '7.00', 'quote': 'signed-fixture'}
        self.client.change_disk.return_value = {
            'job_id': 'fixture-job', 'status': 'pending'}

        self.assertEqual(
            self.tools['get_disk']('disk-fixture'), {'entitled_disk_gb': 20})
        self.assertEqual(
            self.tools['preview_disk_change']('disk-fixture', 100)['quote'],
            'signed-fixture')
        self.assertEqual(
            self.tools['change_disk']('disk-fixture', 100, 'signed-fixture')['job_id'],
            'fixture-job')
        self.client.get_disk.assert_called_once_with('disk-fixture')
        self.client.preview_disk_change.assert_called_once_with('disk-fixture', 100)
        self.client.change_disk.assert_called_once_with(
            'disk-fixture', 100, 'signed-fixture')

    def test_naming_and_docstrings_describe_grow_only_confirmation(self):
        for name in ('get_disk', 'preview_disk_change', 'change_disk'):
            self.assertEqual(SDK_TO_MCP[name], name)
        self.assertIn('grow-only', self.docs['get_disk'])
        self.assertIn('explicit confirmation', self.docs['preview_disk_change'])
        self.assertIn('cannot be reduced', self.docs['change_disk'])
        validate()


if __name__ == '__main__':
    unittest.main()
