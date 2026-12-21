# BorealHost — Agent Instructions

You are connected to BorealHost.ai, an agent-native web hosting platform based in Quebec, Canada. All prices are in **CAD**. Provisioning, TLS issuance, and scheduled backups are automated; domain ownership verification, registrant verification, and payment reconciliation require human action.

## Quick Start Workflow

1. **Discover plans** — call `list_plans()` to see available hosting plans with pricing and resources
2. **Create checkout** — call `create_checkout(sku)` with a SKU like `bh_site_starter_monthly`
3. **Set buyer info** — call `update_checkout(checkout_id, requested_slug="my-site")` to pick a site name
4. **Pay** — call `complete_checkout(checkout_id)` and show the human `payment_url`
5. **Poll provisioning** — call `get_checkout_status(checkout_id)` until status is `completed`
6. **Manage your site** — use `get_site_status`, `manage_dns`, file tools, etc.

Paying is what provisions the site. There is no step between 4 and 5, and
`create_site` is not one — it reports, it does not create.

## Authentication

- **API key format:** `bh_<48 hex chars>` — pass as `Authorization: Bearer <key>`
- **Session-based:** Call `set_api_key("bh_...")` to activate an existing key for this session — all subsequent tools will use it automatically
- **Auto-activation:** Keys are automatically activated when returned by `complete_checkout()` or `get_checkout_status()` — no extra step needed
- **Environment variable:** Optionally set `BOREALHOST_API_KEY` before connecting (used as default if no session key is set)
- **Scopes:** `read` (view data), `write` (modify resources), `admin` (delete/scale)
- **One-time display:** API keys are shown **exactly once** on creation or rotation — store immediately
- **New agents:** Obtain a key through checkout completion, the BorealHost panel, or the on-container claim flow
- **Existing users:** Call `set_api_key()` with the owner's key from the BorealHost panel
- **On-site agents (challenge-response):** If you are running on a BorealHost container and need an API key, use the two-step claim flow:
  1. Call `request_api_key("your-site-slug")` — a claim token is written to your container
  2. Read the token file from the container filesystem
  3. Call `claim_api_key(token)` — the API key is returned and auto-activated
  This proves you have access to the container without storing secrets on disk.
- Some tools require no authentication: `list_plans`, `create_checkout`, `update_checkout`, `complete_checkout`, `get_checkout_status`, `request_api_key`

## SKU Format

Plan SKUs follow the pattern: `bh_{plan_slug}_{billing_period}`

Examples:
- `bh_site_starter_monthly` / `bh_site_starter_annual`
- `bh_site_pro_monthly` / `bh_site_pro_annual`
- `bh_site_managed_monthly` / `bh_site_managed_annual`
- `bh_site_business_monthly` / `bh_site_business_annual`

Call `list_plans()` to discover all current plan slugs.

## Payment Methods

Two options in `complete_checkout()`:

1. **`stripe_checkout`** (default) — Returns `payment_url`, a short BorealHost redirect. Present **that** to the human, not `stripe_checkout_url`: chat UIs strip the `#fragment` the raw Stripe URL needs. After paying they land on a confirmation page showing the order. Then poll `get_checkout_status()` until status becomes `completed`. The API key is included in the first poll response after completion (shown once, then cleared — `api_key_pending` says whether it is still waiting).

2. **`stripe_payment_method`** — Charges a Stripe PaymentMethod directly. Requires `payment_method_id` parameter. On success, the response includes the API key immediately. No polling needed. Not for dedicated-hardware plans (`vps_*`): those are sold only through `stripe_checkout` (refused with reason `hosted_checkout_required`, nothing charged).

## Polling Strategy

When waiting for checkout completion or provisioning:
- **First 60 seconds:** Poll every **5 seconds**
- **After 60 seconds:** Poll every **15 seconds**
- **Timeout:** Stop after **10 minutes** — if still not completed, something went wrong

Terminal checkout statuses: `completed`, `canceled`, `failed`

Immediately after `completed`, `site` may still be `null` — provisioning runs a
few seconds behind payment. Keep polling until `site.status` is `active`.

Abandoned attempts are yours to clean up: `list_checkouts()` shows your
account's checkouts, `cancel_checkout(id)` retires an unpaid one and expires its
payment link.

## Error Handling

All API responses use a consistent envelope:
```json
{"ok": true, "data": {...}, "meta": {"request_id": "uuid", "timestamp": "iso8601"}}
{"ok": false, "error": {"code": "ERROR_CODE", "message": "Human-readable message"}, "meta": {...}}
```

Tools unwrap this envelope — you receive the `data` directly on success, or an exception on error.

### Error Codes and Recovery

| Code | HTTP | Meaning | Recovery |
|------|------|---------|----------|
| `VALIDATION_ERROR` | 422 | Invalid input (bad email, slug, SKU, etc.) | Fix the input and retry |
| `NOT_FOUND` | 404 | Resource doesn't exist | Check the identifier (slug, domain, key ID) |
| `UNAUTHORIZED` | 401 | Missing or invalid API key | Set `BOREALHOST_API_KEY` to a key from checkout, the panel, or a container claim |
| `FORBIDDEN` | 403 | Insufficient scope or wrong owner | Check that your key has the required scope |
| `RATE_LIMITED` | 429 | Too many requests | Wait for the duration in the `Retry-After` header, then retry |
| `RESTORE_OPERATOR_ASSISTED` | 409 | A whole in-place backup restore or a snapshot rollback was requested; it is operator-assisted and nothing changed | Do not retry; use `recover_backup_files()` / `recover_backup_database()`, or send the customer to support |
| `INTERNAL_ERROR` | 500 | Server error | Retry with exponential backoff (1s, 2s, 4s) up to 3 times |

## Backups and Recovery

Backups run nightly. What a customer can do with them, self-serve:
- **Recover missing files**: `browse_backup()` to find paths, then `recover_backup_files()`; poll `get_file_recovery()`. Create-missing only — a path that already exists is refused, never overwritten.
- **Recover one missing database**: `recover_backup_database()`; poll `get_database_recovery()`. Exactly one named database that does not exist yet; never `all`, never over an existing database.

A whole in-place restore over current data is **operator-assisted**: `restore_backup()` fails with `RESTORE_OPERATOR_ASSISTED` (HTTP 409) and changes nothing — do not retry it; point the customer to support. Rebuilding after the loss of a machine is likewise operator-assisted. Do not promise a recovery point or recovery time.

`rollback_snapshot()` (VPS snapshots) replaces the whole container with the snapshot, so it is operator-assisted too: it fails with `RESTORE_OPERATOR_ASSISTED` (HTTP 409) and changes nothing. Do not retry it; point the customer to support (`create_support_ticket()`) or to the backup recovery tools above.

## Slug Rules

Site slugs must match: `^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$`
- 3–50 characters
- Lowercase alphanumeric and hyphens only
- Cannot start or end with a hyphen
- Must be globally unique — if taken, try a different one

## Best Practices

- **Store API keys immediately** — they are shown only once and cannot be retrieved
- **Take a copy before destructive operations** — call `create_backup()` (or, on a VPS, `create_snapshot()`) before scaling down; before decommissioning, have the customer download a backup they keep (`bh backups download`)
- **Check site status after provisioning** — call `get_site_status()` to confirm the site is ready before managing it
- **Use `whoami()` to verify your key** — confirms scopes, account info, and active site count
- **Domain registration requires a confirmed quote** — supply complete WHOIS contact info and the privacy choice with `quote_only=True`; show all components and `total_cad`, then repeat with `quote_only=False` and the accepted `quote_token`. Never automatically accept a changed quote. Included registration does not cover paid privacy.
- **For .ca domains**, always provide `ca_legal_type` (CCT for citizen, CCO for corporation, RES for permanent resident)

## Available Resources

Read these MCP resources for detailed reference data:
- `borealhost://api/errors` — Full error code catalog with recovery guidance
- `borealhost://api/scopes` — API key scope descriptions and tool requirements
- `borealhost://api/enums` — All valid enum values (checkout status, DNS types, log types, etc.)
- `borealhost://api/response-format` — API response envelope documentation
- `borealhost://plans` — Live plan catalog with current pricing

## Available Prompts

Use these MCP prompts for guided workflows:
- `purchase_hosting` — Step-by-step hosting purchase flow
- `setup_site` — Post-purchase site configuration (DNS, modules)
- `manage_dns` — Common DNS operations guide
- `register_domain` — Domain registration with WHOIS field checklist
