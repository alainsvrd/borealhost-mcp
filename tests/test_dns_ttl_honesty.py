"""DNS MCP tools disclose the provider TTL boundary and accept no TTL."""
import ast
import unittest
from unittest.mock import Mock
from pathlib import Path


class DnsTtlMcpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2]
        cls.tree = ast.parse(
            (root / 'mcp/mcp_server/server.py').read_text(encoding='utf-8'))

    def _tool(self, name):
        return next(
            node for node in self.tree.body
            if isinstance(node, ast.FunctionDef) and node.name == name)

    def test_dns_tools_accept_no_ttl_and_explain_why(self):
        for name in ('manage_dns', 'add_domain_dns'):
            with self.subTest(tool=name):
                node = self._tool(name)
                self.assertNotIn('ttl', [arg.arg for arg in node.args.args])
                doc = ast.get_docstring(node)
                self.assertIn('provider manages the effective TTL', doc)
                self.assertIn('does not expose a', doc)
                self.assertIn('per-record value through this service', doc)

    def test_domain_dns_listing_does_not_document_local_ttl(self):
        doc = ast.get_docstring(self._tool('list_domain_dns'))
        self.assertNotIn('"ttl"', doc)
        self.assertIn('provider manages the effective TTL', doc)

    def test_srv_parameters_reach_sdk_through_both_tools(self):
        for name, args in (
            ('manage_dns', ('site', 'create', 'SRV', '_service._tcp', '.')),
            ('add_domain_dns', ('example.invalid', 'SRV', '.', '_service._tcp')),
        ):
            with self.subTest(tool=name):
                node = self._tool(name)
                node.decorator_list = []
                client = Mock()
                namespace = {'api_client': client}
                exec(compile(ast.Module(body=[node], type_ignores=[]), '<tool>', 'exec'), namespace)
                namespace[name](*args, priority=0, weight=0, port=0)
                call = getattr(client, name).call_args
                self.assertEqual(call.kwargs['weight'], 0)
                self.assertEqual(call.kwargs['port'], 0)
