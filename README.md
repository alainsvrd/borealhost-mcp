# BorealHost MCP Server

<!-- mcp-name: ai.borealhost/mcp -->

Agent-native web hosting tools for the [Model Context Protocol](https://modelcontextprotocol.io).

Connect any MCP-compatible AI agent to [BorealHost.ai](https://borealhost.ai) — purchase hosting, deploy sites, manage DNS, register domains, and scale infrastructure, entirely through tool calls.

## Quick Start

### Remote Server (Recommended)

No installation needed. Connect directly to the hosted server:

```json
{
  "mcpServers": {
    "borealhost": {
      "type": "streamable-http",
      "url": "https://borealhost.ai/mcp/"
    }
  }
}
```

### Local Installation (pip)

```bash
pip install borealhost-mcp
```

## 0.6.0 release notes (unpublished candidate)

Requires `borealhost-sdk>=0.7.0,<0.8` (the SDK line that adds the backup-path
methods). Two new tools, 190 in all.

- **`get_backup_paths` / `set_backup_paths`** (dedicated servers / VPS): see
  which folders the nightly backup covers — defaults, your extra paths, what the
  server last accepted and what the last backup included — and replace the extra
  paths with a full list (`[]` removes them all; absolute paths, at most 20;
  system locations are refused). If the server refuses the new backup
  schedule, nothing is saved; removing a path may require the owner's approval.
  Read scope for `get_backup_paths`, write scope for `set_backup_paths`.
- `complete_checkout` and the server instructions now say that a
  dedicated-hardware plan (`vps_*`) is paid only through `stripe_checkout`:
  `stripe_payment_method` and `wallet` are refused for it (`VALIDATION_ERROR`, reason
  `hosted_checkout_required`) before anything is charged.
- `list_modules`, `toggle_module`, the `module_name` reference values and the
  setup prompt now name the modules the API actually offers (`translate`,
  `seo`, `content`, depending on the plan) and the real response shapes; the
  old list named modules that do not exist. Compute tool descriptions refer to
  the region the API returns instead of a fixed location.

## 0.5.1 release notes (published)

Requires `borealhost-sdk>=0.6.0,<0.7`. Same tools as 0.5.0.

- **No more start-up crash on an SDK version mix.** 0.5.0 and earlier raised at
  import when the installed SDK had a method this server did not map (any newer
  SDK) or lacked one it did. Now an unknown SDK method is reported once on
  stderr and not exposed; a tool whose method the installed SDK lacks is
  disabled and answers `{"success": false, "unavailable": true, "error": ...}`
  naming the SDK range it needs. The monorepo check stays strict
  (`BOREALHOST_STRICT_SDK_COVERAGE=1`).
- SDK pin gains a ceiling (`<0.7`): a minor SDK release ships with a new MCP.

## 0.5.0 release notes (published)

Requires `borealhost-sdk>=0.6.0` (an older SDK has no `preview_scale`, and
`naming.validate()` refuses to start without it).

- **Plan change is quote, then confirm (breaking).** New read-only tool
  `preview_scale(slug, new_plan, billing_period)` returns the amount, timing
  and a 5-minute `quote`; `scale` now requires that `quote` and returns the
  job, not a finished change. Tool count 190.

## 0.4.5 release notes (published)

Everything since 0.4.2 (0.4.3 and 0.4.4 were never published). Requires
`borealhost-sdk>=0.5.5`; the MCP 1.x bound is unchanged.

- **API keys are per session on HTTP.** On the streamable-HTTP transport each
  MCP session gets its own client: the key from that session's `set_api_key`,
  else the request's `Bearer bh_` header, else `BOREALHOST_API_KEY`. Earlier
  versions stored a key process-wide, so one session could act with another's
  key. The HTTP server binds `127.0.0.1:8100` by default; `--transport stdio`
  is available, and `BOREALHOST_MCP_HOST` / `BOREALHOST_MCP_PORT` /
  `BOREALHOST_MCP_TRANSPORT` configure it.
- **Hosted email tools** (24): email domains, DNS, mailboxes, aliases,
  credentials, webmail links, address lookup, audit log and email-key rotation.
- **Backup recovery:** `browse_backup`, `recover_backup_files`,
  `get_file_recovery`, `recover_backup_database`, `get_database_recovery`.
  Whole restores onto the same site are refused with `RESTORE_OPERATOR_ASSISTED`
  (added to the error catalog). Snapshot tool descriptions now say snapshots
  are whole-container, VPS-only and stored in B2, not on local disk.
- **Disk grow:** `get_disk`, `preview_disk_change`, `change_disk`.
- **Domains and DNS:** `register_domain` quotes before registering
  (`quote_only`, `quote_token`, explicit `whois_privacy`);
  `resend_registrant_verification(domain_name)` (a send acknowledgement proves
  neither delivery nor verification); DNS tools drop `ttl` and accept SRV
  `weight`/`port`.
- **Backup downloads** (from 0.4.3): requires an SDK that waits on the `202`
  export response instead of saving it as the archive.
- **Removed:** the anonymous `register()` tool.

## 0.4.3 release notes

The local server now requires `borealhost-sdk>=0.5.3` (and continues to require
MCP 1.x). Older SDKs can mistake a pending backup-export `202` response for the
downloaded file. Binary backup downloads remain a CLI operation: use
`bh backups download --max-wait SECONDS` for timeout control and progress.

Then run (streamable HTTP on `127.0.0.1:8100`, loopback only):

```bash
borealhost-mcp
```

Or let your MCP client launch it over stdio:

```json
{
  "mcpServers": {
    "borealhost": {
      "command": "borealhost-mcp",
      "args": ["--transport", "stdio"]
    }
  }
}
```

### Environment Variables

| Variable | Description |
|----------|-------------|
| `BOREALHOST_BASE_URL` | API base URL (default: `https://borealhost.ai`) |
| `BOREALHOST_API_KEY` | Pre-configured API key (optional — you can also call `set_api_key()` at runtime) |
| `BOREALHOST_MCP_TRANSPORT` | `streamable-http` (default) or `stdio`; same as `--transport` |
| `BOREALHOST_MCP_HOST` | HTTP bind address (default `127.0.0.1`). Binding a non-loopback address with `BOREALHOST_API_KEY` set lets anyone who reaches the port act as that key |
| `BOREALHOST_MCP_PORT` | HTTP port (default `8100`) |

## What Can It Do?

BorealHost MCP exposes **47 tools** across the full hosting lifecycle:

### Authentication & Identity
- `set_api_key` — Activate an existing key for the session
- `whoami` — Verify your key and check account info
- `request_api_key` / `claim_api_key` — Challenge-response auth for on-site agents

### Plan Discovery & Checkout
- `list_plans` — Browse hosting plans with pricing (CAD)
- `create_checkout` / `update_checkout` / `complete_checkout` / `get_checkout_status` — Full purchase flow with Stripe

### Site Management
- `get_site_status` — Check site health, resources, and configuration
- `manage_dns` — Create and delete DNS records (A, AAAA, CNAME, MX, TXT, SRV)
- `deploy` — Trigger site deployment
- `scale` — Upgrade or downgrade hosting plan
- `decommission` — Delete site (7-day grace period)

### Applications
- `install_app` — Install from templates: Django, Laravel, Next.js, Node.js, Nuxt.js, Rails, static
- `get_app_status` / `list_apps` — Monitor installations

### File Management
- `list_files` / `read_file` / `write_file` / `upload_file` / `delete_file` — Full filesystem access

### Snapshots & Backups
- `list_snapshots` / `create_snapshot` / `delete_snapshot` — Whole-container VPS snapshots streamed to B2 cloud storage (the container stops briefly while one is taken)
- `create_b2_snapshot` — Alias of `create_snapshot`, kept for existing callers
- `rollback_snapshot` — Roll the whole container back to a snapshot: operator-assisted, refused with 409 `RESTORE_OPERATOR_ASSISTED`
- `schedule_snapshot` / `cancel_scheduled_snapshot` — Scheduled snapshots
- `get_snapshot_usage` — Snapshot count, limit and stored bytes
- `list_backups` / `create_backup` — Nightly and manual backups
- `browse_backup` / `recover_backup_files` / `get_file_recovery` — Recover missing files (create-missing only, never overwrites)
- `recover_backup_database` / `get_database_recovery` — Recover one missing database
- `restore_backup` — Whole in-place restore: operator-assisted, refused with `RESTORE_OPERATOR_ASSISTED` (409)

### Domains
- `search_domain` — Check availability and pricing
- `register_domain` — Register with WHOIS info (supports .ca, .com, .net, etc.)
- `list_domains` / `domain_detail` — Manage owned domains

### SSH & Logs
- `get_ssh_info` / `add_ssh_key` — SSH access for VPS plans
- `get_logs` — Retrieve error, access, and PHP logs

### Modules
- `list_modules` / `toggle_module` — Enable/disable AI modules (SEO, translation, content)

### Account & Billing
- `update_account` / `delete_account` — Profile management
- `list_subscriptions` / `get_billing_portal` — Billing info and Stripe portal
- `rotate_key` — Rotate API keys
- `get_metrics` — Traffic and performance metrics

## Resources

The server exposes 5 MCP resources for structured reference data:

| URI | Description |
|-----|-------------|
| `borealhost://api/errors` | Error codes with HTTP status and recovery guidance |
| `borealhost://api/scopes` | API key scope hierarchy and tool requirements |
| `borealhost://api/enums` | Valid enum values (checkout status, DNS types, log types, etc.) |
| `borealhost://api/response-format` | API response envelope documentation |
| `borealhost://plans` | Live plan catalog with current pricing |

## Prompts

5 guided workflow prompts for common operations:

- **`purchase_hosting`** — Step-by-step plan purchase flow
- **`setup_site`** — Post-purchase site configuration
- **`manage_dns`** — Common DNS operations
- **`register_domain`** — Domain registration with WHOIS checklist
- **`claim_site_key`** — Challenge-response key claiming

## Example Workflow

```
Agent: list_plans()
→ [{"slug": "starter", "price_monthly": 9.99, ...}, ...]

Agent: create_checkout("bh_site_starter_monthly")
→ {"checkout_id": "chk_...", "checkout_secret": "..."}

Agent: update_checkout("chk_...", requested_slug="my-new-site")
→ {"status": "ready"}

Agent: complete_checkout("chk_...")
→ {"payment_url": "https://borealhost.ai/pay/chk_.../?s=...",
   "confirmation_url": "https://borealhost.ai/pay/chk_.../confirmation/?s=..."}
  # show payment_url to the human; paying provisions the site

Agent: get_checkout_status("chk_...")  # poll until completed
→ {"status": "completed", "api_key": "bh_...",   # shown ONCE
   "site": {"slug": "my-new-site", "status": "active"}}

Agent: get_site_status("my-new-site")
→ {"status": "active", "url": "https://my-new-site.borealhost.ai"}
```

## Authentication

- **API key format:** `bh_` + 48 hex characters
- **Scopes:** `read` (view) → `write` (modify) → `admin` (delete/scale)
- **No auth needed** for: `list_plans`, `create_checkout`, `update_checkout`, `complete_checkout`, `get_checkout_status`
- Keys are shown **once** on creation — store immediately

## Requirements

- Python 3.10+
- Dependencies: `mcp[cli]>=1.2.0`, `httpx>=0.27.0`

## Links

- [BorealHost.ai](https://borealhost.ai)
- [API Documentation](https://borealhost.ai/api/)
- [Full LLM Reference](https://borealhost.ai/llms-full.txt)

## License

Proprietary. Copyright 2025-2026 BorealHost.ai. All rights reserved.
