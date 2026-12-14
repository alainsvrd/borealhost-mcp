import ast
import unittest
from pathlib import Path
from unittest.mock import Mock
from mcp_server.naming import validate


class EmailMCPTests(unittest.TestCase):
    def tool(self, name):
        tree = ast.parse((Path(__file__).resolve().parents[1] / 'mcp_server/server.py').read_text())
        node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
        node.decorator_list = []
        client = Mock()
        scope = {'api_client': client}
        exec(compile(ast.Module(body=[node], type_ignores=[]), 'email-tool', 'exec'), scope)
        return scope[name], client

    def test_registry_has_all_sdk_methods(self):
        validate()

    def test_alias_actor_and_reason_reach_api(self):
        tool, client = self.tool('add_mailbox_alias')
        tool('box@syndical.ca', 'alias@syndical.ca', actor='42', reason='elected')
        client.add_mailbox_alias.assert_called_once_with('box@syndical.ca', 'alias@syndical.ca', actor='42', reason='elected')

    def test_create_mailbox_omits_unset_smtp_limit(self):
        tool, client = self.tool('create_email_mailbox')
        tool('syndical.ca', 'essai', idempotency_key='union-42')
        self.assertNotIn('smtp_sent_limit', client.create_email_mailbox.call_args.kwargs)
        self.assertEqual(client.create_email_mailbox.call_args.kwargs['idempotency_key'], 'union-42')
