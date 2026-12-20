"""An installed MCP must start whatever SDK pip put next to it.

Until 2026-12-20 naming.validate() raised at import on any difference between
the installed SDK's Client and SDK_TO_MCP / NOT_IN_MCP, so publishing a new SDK
(floor-only pin) broke every installed borealhost-mcp at start-up. Each case runs
in a fresh interpreter because validation happens at import.
"""

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root / part) for part in ('mcp', 'sdk')]

_PRELUDE = f"""
import sys, json
sys.path[:0] = [{str(root / 'mcp')!r}, {str(root / 'sdk')!r}]
import borealhost_sdk
"""


def _run(body, strict=False):
    env = {k: v for k, v in os.environ.items() if k != 'BOREALHOST_STRICT_SDK_COVERAGE'}
    if strict:
        env['BOREALHOST_STRICT_SDK_COVERAGE'] = '1'
    return subprocess.run([sys.executable, '-c', _PRELUDE + textwrap.dedent(body)],
                          capture_output=True, text=True, env=env, timeout=120)


def _have_fastmcp():
    try:
        import mcp.server.fastmcp  # noqa: F401
        return True
    except ImportError:
        return False


class SdkVersionMixTests(unittest.TestCase):

    def test_the_monorepo_sdk_is_fully_covered_strictly(self):
        # The strict contract the publish gate relies on.
        from mcp_server import naming
        naming.validate(strict=True)
        self.assertEqual(naming.DISABLED_TOOLS, {})
        self.assertEqual(naming.UNMAPPED_SDK_METHODS, set())

    def test_a_newer_sdk_with_an_extra_method_warns_once_and_imports(self):
        r = _run("""
            borealhost_sdk.Client.frobnicate_site = lambda self, slug: None
            from mcp_server import naming
            print(json.dumps({'unmapped': sorted(naming.UNMAPPED_SDK_METHODS),
                              'disabled': naming.DISABLED_TOOLS}))
        """)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(out, {'unmapped': ['frobnicate_site'], 'disabled': {}})
        self.assertEqual(r.stderr.count('frobnicate_site'), 1, r.stderr)

    def test_strict_mode_still_refuses_the_extra_method(self):
        r = _run("""
            borealhost_sdk.Client.frobnicate_site = lambda self, slug: None
            from mcp_server import naming
        """, strict=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('frobnicate_site', r.stderr)
        self.assertIn('AssertionError', r.stderr)

    def test_an_older_sdk_missing_a_mapped_method_disables_only_that_tool(self):
        r = _run("""
            del borealhost_sdk.Client.preview_scale
            from mcp_server import naming
            print(json.dumps({'disabled': naming.DISABLED_TOOLS}))
        """)
        self.assertEqual(r.returncode, 0, r.stderr)
        disabled = json.loads(r.stdout.strip().splitlines()[-1])['disabled']
        self.assertEqual(list(disabled), ['preview_scale'])
        self.assertIn('borealhost-sdk>=0.6.0,<0.7', disabled['preview_scale'])
        self.assertIn('Client.preview_scale', disabled['preview_scale'])

    def test_the_disabled_tool_answers_with_the_version_and_the_others_still_work(self):
        if not _have_fastmcp():
            self.skipTest('mcp is not installed in this interpreter')
        r = _run("""
            import asyncio
            del borealhost_sdk.Client.preview_scale
            from mcp_server import server
            tools = {t.name: t for t in asyncio.run(server.mcp.list_tools())}
            schema = tools['preview_scale'].inputSchema['properties']
            res = asyncio.run(server.mcp.call_tool(
                'preview_scale', {'slug': 's', 'new_plan': 'site_pro'}))
            texts = [getattr(c, 'text', '') for c in (res[0] if isinstance(res, tuple) else res)]
            print(json.dumps({'count': len(tools), 'params': sorted(schema),
                              'desc': tools['preview_scale'].description[:40],
                              'has_scale': 'scale' in tools, 'reply': texts}))
        """)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertTrue(out['has_scale'])
        self.assertGreater(out['count'], 150)
        self.assertIn('slug', out['params'])            # same parameters as before
        self.assertTrue(out['desc'].startswith('[UNAVAILABLE]'), out['desc'])
        reply = ' '.join(out['reply'])
        self.assertIn('unavailable', reply)
        self.assertIn('borealhost-sdk>=0.6.0,<0.7', reply)


if __name__ == '__main__':
    unittest.main()
