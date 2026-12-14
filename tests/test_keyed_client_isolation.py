"""keyed_client never hands one caller another caller's API key, and the
self-hosted server binds loopback unless told otherwise.

14dde964 gave each MCP session its own SDK client, but only when the request
context carried an HTTP request object. With a session and no request object,
or with no request context at all, it fell back to the SDK's ONE process-wide
client — and `set_session_key` without a request wrote the caller's key onto
that same shared client. These tests drive the real tool functions under a real
`request_ctx` and assert which key the SDK call actually used (the effect), not
a return code.

Each `test_refuses_*` / `test_*_loopback_by_default` fails against 14dde964's
keyed_client.py / server.py.

Run (from mcp/): PYTHONPATH=.:../sdk python -m unittest tests.test_keyed_client_isolation
"""
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import mcp  # noqa: F401
except ImportError as e:                       # pragma: no cover
    raise unittest.SkipTest(f"the mcp package is not installed ({e})")

import borealhost_sdk
from borealhost_sdk import Client
from mcp.server.lowlevel.server import request_ctx
from mcp.shared.context import RequestContext

from mcp_server import keyed_client
from mcp_server import server

MCP_ROOT = Path(__file__).resolve().parents[1]
WHOAMI = getattr(server.whoami, "fn", server.whoami)
SET_KEY = getattr(server.set_api_key, "fn", server.set_api_key)


class _Session:
    """Stands in for a ServerSession: hashable and weak-referenceable."""


class _Req:
    def __init__(self, headers=None):
        self.headers = headers or {}


def _in_session(session, fn, *args, request=None):
    token = request_ctx.set(RequestContext(
        request_id=1, meta=None, session=session, lifespan_context=None,
        request=request))
    try:
        return fn(*args)
    finally:
        request_ctx.reset(token)


def _key_used(self):
    # What the SDK call would have authenticated with.
    return {"key": self.get_api_key()}


class KeyIsolation(unittest.TestCase):

    def setUp(self):
        self._saved_transport = getattr(keyed_client, "_transport", None)
        self._saved_default = borealhost_sdk._get_default_client().get_api_key()
        borealhost_sdk._get_default_client().set_api_key("")
        self.patch = patch.object(Client, "whoami", autospec=True, side_effect=_key_used)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        keyed_client._transport = self._saved_transport
        borealhost_sdk._get_default_client().set_api_key(self._saved_default)

    def _serve_http(self):
        configure = getattr(keyed_client, "configure", None)
        if configure is not None:
            configure("http")

    def test_refuses_to_share_a_key_between_sessions_without_a_request_object(self):
        self._serve_http()
        alice, mallory = _Session(), _Session()
        _in_session(alice, SET_KEY, "bh_" + "a" * 48)          # request=None
        seen = _in_session(mallory, WHOAMI)                     # request=None
        self.assertNotEqual(seen["key"], "bh_" + "a" * 48,
                            "a second session acted with the first session's key")
        self.assertEqual(borealhost_sdk._get_default_client().get_api_key(), "",
                         "set_api_key wrote a caller's key onto the process-wide client")

    def test_refuses_the_process_wide_client_when_http_has_no_session(self):
        self._serve_http()
        # Someone's key on the shared client: exactly what a fallback would use.
        borealhost_sdk._get_default_client().set_api_key("bh_" + "v" * 48)
        try:
            seen = WHOAMI()                                   # no request context at all
        except keyed_client.__dict__.get("NoSessionError", ()) as e:
            self.assertIn("No MCP session", str(e))
            return
        self.fail(f"a session-less call on the HTTP server ran as {seen['key']!r}")

    def test_header_key_and_explicit_key_still_work_per_session(self):
        self._serve_http()
        a, b = _Session(), _Session()
        seen = _in_session(a, WHOAMI, request=_Req({"authorization": "Bearer bh_" + "h" * 48}))
        self.assertEqual(seen["key"], "bh_" + "h" * 48)
        _in_session(b, SET_KEY, "bh_" + "b" * 48, request=_Req())
        self.assertEqual(_in_session(b, WHOAMI, request=_Req())["key"], "bh_" + "b" * 48)
        self.assertEqual(_in_session(a, WHOAMI, request=_Req())["key"], "bh_" + "h" * 48)

    def test_stdio_and_library_use_keep_single_user_semantics(self):
        keyed_client.configure("stdio")
        borealhost_sdk._get_default_client().set_api_key("bh_" + "s" * 48)
        self.assertEqual(WHOAMI()["key"], "bh_" + "s" * 48)
        keyed_client._transport = None
        self.assertEqual(WHOAMI()["key"], "bh_" + "s" * 48)


class Bind(unittest.TestCase):

    def _host_with(self, **env):
        full = {k: v for k, v in os.environ.items()
                if not k.startswith("BOREALHOST_MCP_")}
        full.update(env)
        full["PYTHONPATH"] = os.pathsep.join(
            [str(MCP_ROOT), str(MCP_ROOT.parent / "sdk"), full.get("PYTHONPATH", "")])
        out = subprocess.run(
            [sys.executable, "-c",
             "from mcp_server import server; s = server.mcp.settings; "
             "print(s.host, s.port, s.transport_security is not None)"],
            env=full, capture_output=True, text=True, timeout=120, check=True)
        return out.stdout.split()

    def test_binds_loopback_by_default(self):
        host, port, rebinding_guard = self._host_with()
        self.assertEqual((host, port), ("127.0.0.1", "8100"))
        self.assertEqual(rebinding_guard, "True")

    def test_network_bind_is_explicit(self):
        host, port, _ = self._host_with(BOREALHOST_MCP_HOST="0.0.0.0",
                                        BOREALHOST_MCP_PORT="8111")
        self.assertEqual((host, port), ("0.0.0.0", "8111"))

    def test_main_declares_the_transport_before_serving(self):
        saved = keyed_client._transport
        try:
            with patch.object(server.mcp, "run") as run:
                server.main([])
                self.assertEqual(keyed_client._transport, "http")
                run.assert_called_once_with(transport="streamable-http")
            with patch.object(server.mcp, "run") as run:
                server.main(["--transport", "stdio"])
                self.assertEqual(keyed_client._transport, "stdio")
                run.assert_called_once_with(transport="stdio")
        finally:
            keyed_client._transport = saved


if __name__ == "__main__":
    unittest.main()
