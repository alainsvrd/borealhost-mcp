"""Compile the actual tool body in isolation; no MCP server/network startup."""
import ast
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock
root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root / part) for part in ('mcp', 'sdk')]
from mcp_server.naming import SDK_TO_MCP, validate
from borealhost_sdk import ApiError


class ResendToolTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse((root / 'mcp/mcp_server/server.py').read_text())
        node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'resend_registrant_verification')
        self.assertTrue(any(isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == 'tool' for d in node.decorator_list))
        self.doc = ast.get_docstring(node)
        node.decorator_list = []
        self.client = Mock()
        scope = {'api_client': self.client}
        exec(compile(ast.Module(body=[node], type_ignores=[]), 'actual-resend-tool', 'exec'), scope)
        self.tool = scope[node.name]

    def test_named_registered_tool_forwards_exact_response_and_domain(self):
        data = {'send_acknowledged': True, 'inbox_delivery_confirmed': False, 'registrant_verified': False}
        self.client.registrant_verification_resend.return_value = data
        self.assertEqual(self.tool('owner.org'), data)
        self.client.registrant_verification_resend.assert_called_once_with('owner.org')
        self.assertEqual(SDK_TO_MCP['registrant_verification_resend'], 'resend_registrant_verification')
        validate()

    def test_provider_refusal_propagates_without_retry(self):
        refusal = ApiError(code='PROVIDER_REFUSED', status_code=502, message='No email should be assumed sent.')
        self.client.registrant_verification_resend.side_effect = refusal
        with self.assertRaises(ApiError) as raised: self.tool('owner.org')
        self.assertIs(raised.exception, refusal)
        self.client.registrant_verification_resend.assert_called_once_with('owner.org')

    def test_description_preserves_acknowledgement_and_consent_limits(self):
        for text in ('customer requests', 'No recipient override', 'neither inbox delivery nor verification',
                     'PROVIDER_REFUSED (502)', 'CONFLICT (409)', 'RATE_LIMITED (429)', 'Never automatically retry'):
            self.assertIn(text, self.doc)
        with self.assertRaises(TypeError): self.tool('owner.org', recipient='other@example.invalid')
        self.client.registrant_verification_resend.assert_not_called()
