"""MCP: scale is quote-then-confirm, and the docstrings say so truthfully."""

import ast
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root / part) for part in ('mcp', 'sdk')]

from mcp_server.annotations import classify
from mcp_server.naming import SDK_TO_MCP, validate


class ScaleToolTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse((root / 'mcp/mcp_server/server.py').read_text())
        wanted = {'preview_scale', 'scale'}
        nodes = [node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name in wanted]
        self.assertEqual({node.name for node in nodes}, wanted)
        self.docs = {node.name: ' '.join(ast.get_docstring(node).split()) for node in nodes}
        for node in nodes:
            node.decorator_list = []
        self.client = Mock()
        scope = {'api_client': self.client}
        exec(compile(ast.Module(body=nodes, type_ignores=[]),
                     'actual-scale-tools', 'exec'), scope)
        self.tools = {name: scope[name] for name in wanted}

    def test_tools_forward_the_exact_quote_flow(self):
        self.client.preview_scale.return_value = {'quote': 'signed-fixture'}
        self.client.scale.return_value = {'job_id': 'fixture-job', 'status': 'pending'}
        quote = self.tools['preview_scale']('scale-fixture', 'site_pro')['quote']
        self.tools['scale']('scale-fixture', 'site_pro', quote)
        self.client.preview_scale.assert_called_once_with('scale-fixture', 'site_pro', None)
        self.client.scale.assert_called_once_with(
            'scale-fixture', 'site_pro', 'signed-fixture', None)
        self.tools['scale']('scale-fixture', 'site_pro', quote, 'annual')
        self.client.scale.assert_called_with(
            'scale-fixture', 'site_pro', 'signed-fixture', 'annual')

    def test_docstrings_are_truthful(self):
        for doc in self.docs.values():
            self.assertNotIn('Plan changed successfully', doc)
        self.assertIn('Changes and charges nothing', self.docs['preview_scale'])
        self.assertIn('our team', self.docs['preview_scale'])
        self.assertIn('from VPS 1 to VPS 2', self.docs['preview_scale'])
        self.assertIn("shrink a server's disk", self.docs['preview_scale'])
        self.assertIn('explicit customer confirmation', self.docs['scale'])
        self.assertIn('never charges twice', self.docs['scale'])

    def test_naming_and_annotations(self):
        self.assertEqual(SDK_TO_MCP['preview_scale'], 'preview_scale')
        self.assertEqual(SDK_TO_MCP['scale'], 'scale')
        self.assertEqual(classify('preview_scale'), 'read')
        self.assertEqual(classify('scale'), 'destructive')   # spends: the host asks
        validate()


if __name__ == '__main__':
    unittest.main()
