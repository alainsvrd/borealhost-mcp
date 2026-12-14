"""MCP tools expose all JSON selected-file recovery operations."""

import ast
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root / part) for part in ('mcp', 'sdk')]

from mcp_server.naming import SDK_TO_MCP, validate


class BackupFileRecoveryMcpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse((root / 'mcp/mcp_server/server.py').read_text())

    def tool(self, name):
        node = next(n for n in self.tree.body
                    if isinstance(n, ast.FunctionDef) and n.name == name)
        self.assertTrue(any(
            isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute)
            and d.func.attr == 'tool' for d in node.decorator_list))
        node.decorator_list = []
        client = Mock()
        scope = {'api_client': client}
        exec(compile(ast.Module(body=[node], type_ignores=[]), name, 'exec'), scope)
        return scope[name], client, ast.get_docstring(node)

    def test_browse_forwards_paging(self):
        tool, client, doc = self.tool('browse_backup')
        tool('site', 'backup-1', '/var/www/app', cursor='a', limit=25)
        client.browse_backup.assert_called_once_with(
            'site', 'backup-1', '/var/www/app', cursor='a', limit=25)
        self.assertIn('metadata only', doc)

    def test_recover_forwards_all_paths(self):
        tool, client, doc = self.tool('recover_backup_files')
        paths = ['/var/www/app/a', '/var/www/app/b']
        tool('site', 'backup-1', paths)
        client.recover_backup_files.assert_called_once_with(
            'site', 'backup-1', paths)
        self.assertIn('never replaced', doc)

    def test_status_polls_once_and_registry_validates(self):
        tool, client, _doc = self.tool('get_file_recovery')
        tool('site', 'backup-1', 'recovery-1')
        client.get_file_recovery.assert_called_once_with(
            'site', 'backup-1', 'recovery-1')
        for name in ('browse_backup', 'recover_backup_files', 'get_file_recovery'):
            self.assertEqual(SDK_TO_MCP[name], name)
        validate()

    def test_database_recovery_tools_forward_one_name_and_poll(self):
        tool, client, doc = self.tool('recover_backup_database')
        tool('site', 'backup-1', 'e2e_alpha')
        client.recover_backup_database.assert_called_once_with(
            'site', 'backup-1', 'e2e_alpha')
        self.assertIn('write scope', doc)
        tool, client, _doc = self.tool('get_database_recovery')
        tool('site', 'backup-1', 'recovery-1')
        client.get_database_recovery.assert_called_once_with(
            'site', 'backup-1', 'recovery-1')
        self.assertEqual(SDK_TO_MCP['recover_backup_database'],
                         'recover_backup_database')
        self.assertEqual(SDK_TO_MCP['get_database_recovery'],
                         'get_database_recovery')

    def test_restore_and_snapshot_tools_describe_what_the_api_does(self):
        # 2026-12-13: a whole in-place restore is operator-assisted and the API
        # refuses it with 409; snapshots are streamed to B2, never local disk.
        tool, client, doc = self.tool('restore_backup')
        tool('site', 'backup-1')
        client.restore_backup.assert_called_once_with('site', 'backup-1')
        self.assertIn('RESTORE_OPERATOR_ASSISTED', doc)
        self.assertIn('recover_backup_files', doc)
        self.assertNotIn('Restore started', doc)
        for name in ('create_snapshot', 'create_b2_snapshot'):
            _tool, _client, doc = self.tool(name)
            self.assertNotIn('local container snapshot', doc)
            self.assertNotIn('count against disk quota', doc)
            self.assertIn('stopped', doc)
        _tool, _client, doc = self.tool('decommission')
        self.assertIn('No API or MCP tool reaches that final backup', doc)
        self.assertNotIn('create a snapshot before decommissioning', doc)
        instructions = (root / 'mcp/mcp_server/instructions.md').read_text()
        self.assertIn('RESTORE_OPERATOR_ASSISTED', instructions)


if __name__ == '__main__':
    unittest.main()
