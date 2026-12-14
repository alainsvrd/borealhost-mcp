"""Per-caller SDK client for the MCP server.

The server used to call the SDK's module-level functions (`import borealhost_sdk as
api_client`), which all share ONE default client. `set_api_key` stored the caller's key
on it, so on the hosted streamable-HTTP server every later session — including anonymous
ones — ran as the last account that set a key. On 2026-10-11 that was traced as the cause
of compute instances "randomly" dying: an anonymous call-every-tool client inherited an
admin key and terminated the account's instance every ~6 h.

This module stands in for `borealhost_sdk` with the same flat interface, but resolves a
client per caller:

  * stdio: one process serves one user and one session, so its per-session client is
    effectively the single-user client (BOREALHOST_API_KEY, or set_api_key).
  * HTTP: one client per MCP session. Its key is whatever `set_api_key` / a claim stored
    for THAT session, else the request's `Authorization: Bearer bh_...`, else the
    server's own BOREALHOST_API_KEY (empty on the hosted server). Never another
    session's key. An explicit set_api_key wins over the header because clients do send
    stale headers and then fix it in-session (convergapp's did, 2026-10-11).

⚠ WHAT DECIDES "PER SESSION" IS THE SESSION, NOT THE PRESENCE OF AN HTTP REQUEST.
The first version keyed on `ctx.request`: no request => the process-wide default
client. But a request context can exist without an HTTP request object (the
transport does not always attach one), and a tool can run with no request
context at all (work handed to another thread). On the HTTP server both of those
fell through to the ONE shared client — whose key was whatever the last
`set_session_key` without a request had stored there. Now:

  * a request context exists  -> that session's own client, always (a stdio
    process has exactly one session, so this is still single-user there);
  * no request context, transport is HTTP -> NoSessionError. Fail closed: there
    is no caller to attribute the call to, so there is no key to use;
  * no request context, stdio or not serving (imports, tests, scripts) -> the
    SDK's default client, as before.

`server.main()` declares the transport with `configure()` before serving.
"""

import threading
import weakref

import borealhost_sdk
from borealhost_sdk import Client

from mcp.server.lowlevel.server import request_ctx

_lock = threading.Lock()
# ServerSession -> Client. Weak, so a closed session's client (and key) goes with it.
_by_session = weakref.WeakKeyDictionary()
# Sessions whose key was set explicitly (set_api_key / claim); the header no longer applies.
_explicit = weakref.WeakSet()

# "stdio" | "http" | None (not serving: imports, tests, library use).
_transport = None


class NoSessionError(RuntimeError):
    """A tool ran on the HTTP server with no MCP session to key it to."""


def configure(transport):
    """Declare how this process serves MCP. Called by server.main()."""
    global _transport
    if transport not in ("stdio", "http"):
        raise ValueError(f"unknown transport {transport!r}")
    _transport = transport


def _bearer_key(request):
    auth = request.headers.get("authorization") or ""
    scheme, _, token = auth.partition(" ")
    token = token.strip()
    if scheme.lower() == "bearer" and token.startswith("bh_"):
        return token
    return None


def _context():
    try:
        return request_ctx.get()
    except LookupError:
        return None


def current_client():
    """The SDK client for the caller of the tool now running."""
    ctx = _context()
    if ctx is None:
        if _transport == "http":
            raise NoSessionError(
                "No MCP session is attached to this call, so there is no caller "
                "to take an API key from. Refusing rather than using a "
                "process-wide key that belongs to someone else.")
        # stdio, or not serving at all: single-user semantics.
        return borealhost_sdk._get_default_client()

    with _lock:
        client = _by_session.get(ctx.session)
        if client is None:
            client = Client()
            _by_session[ctx.session] = client
    request = getattr(ctx, "request", None)
    if request is not None and ctx.session not in _explicit:
        header_key = _bearer_key(request)
        if header_key:
            client.set_api_key(header_key)
    return client


def set_session_key(key):
    client = current_client()
    client.set_api_key(key)
    ctx = _context()
    if ctx is not None:
        _explicit.add(ctx.session)


def get_session_key():
    return current_client().get_api_key()


def __getattr__(name):
    # Module-level fallthrough: api_client.list_sites(...) -> current_client().list_sites(...)
    attr = getattr(Client, name, None)
    if attr is None or name.startswith("_"):
        raise AttributeError(name)
    return getattr(current_client(), name)
