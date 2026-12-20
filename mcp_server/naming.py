"""Canonical SDK-method ↔ MCP-tool name mapping — single source of truth.

MCP tool names are tuned for LLM clarity (e.g. ``cloudflare_proxy_status``),
while SDK method names match the internal API (``cf_proxy_status``). This
module keeps both sides in lockstep.

When the ``borealhost_sdk`` package grows a new ``Client.foo`` method, it MUST
either be added to ``SDK_TO_MCP`` (exposed as a MCP tool) or to ``NOT_IN_MCP``
(intentionally hidden). ``validate()`` is called at server import time —
drift crashes the process fast instead of silently shipping a regression.

See ``/root/.claude/projects/-/memory/feedback_api_surface_sync.md`` for the
full cross-surface protocol.
"""

from borealhost_sdk import Client


# ── The canonical map: SDK method name → MCP tool name ────────────────────
#
# Entries where key == value are identity mappings (tool name matches SDK
# method name). Entries where they differ are intentional renames for LLM
# consumability. Changing any entry is a user-visible MCP-API change and
# requires a semver bump + changelog note.

SDK_TO_MCP: dict[str, str] = {
    "add_site":                "add_site",
    "set_site_type":           "set_site_type",
    "get_wallet":              "get_wallet",
    # Auth / identity
    "whoami":                  "whoami",
    "request_api_key":         "request_api_key",
    "claim_api_key":           "claim_api_key",

    # Plans & checkout
    "list_plans":              "list_plans",
    "create_checkout":         "create_checkout",
    "update_checkout":         "update_checkout",
    "complete_checkout":       "complete_checkout",
    "get_checkout":            "get_checkout_status",    # rename: clarity
    "list_checkouts":          "list_checkouts",
    "cancel_checkout":         "cancel_checkout",

    # Sites — lifecycle
    "get_site":                "get_site_status",         # rename: clarity
    "preview_scale":           "preview_scale",
    "scale":                   "scale",
    "get_disk":                "get_disk",
    "preview_disk_change":     "preview_disk_change",
    "change_disk":             "change_disk",
    "decommission":            "decommission",
    "get_metrics":             "get_metrics",

    # Snapshots
    "list_snapshots":          "list_snapshots",
    "create_snapshot":         "create_snapshot",
    "create_b2_snapshot":      "create_b2_snapshot",
    "delete_snapshot":         "delete_snapshot",
    "rollback_snapshot":       "rollback_snapshot",
    "get_snapshot_usage":      "get_snapshot_usage",
    "schedule_snapshot":       "schedule_snapshot",
    "cancel_scheduled_snapshot": "cancel_scheduled_snapshot",

    # Backups
    "list_backups":            "list_backups",
    "create_backup":           "create_backup",
    "restore_backup":          "restore_backup",
    "browse_backup":           "browse_backup",
    "recover_backup_files":    "recover_backup_files",
    "get_file_recovery":       "get_file_recovery",
    "recover_backup_database": "recover_backup_database",
    "get_database_recovery":   "get_database_recovery",
    "get_backup_retention":    "get_backup_retention",
    "set_backup_retention":    "set_backup_retention",
    "delete_backup":           "delete_backup",

    # Container lifecycle
    "container_action":        "container_action",

    # Support tickets
    "list_support_tickets":    "list_support_tickets",
    "get_support_ticket":      "get_support_ticket",
    "create_support_ticket":   "create_support_ticket",
    "reply_support_ticket":    "reply_support_ticket",

    # Redirects & HTTPS
    "list_redirects":          "list_redirects",
    "add_redirect":            "add_redirect",
    "delete_redirect":         "delete_redirect",
    "set_force_https":         "set_force_https",

    # Database users
    "list_db_users":           "list_db_users",
    "manage_db_user":          "manage_db_user",

    # Account & keys
    "update_account":          "update_account",
    "delete_account":          "delete_account",
    "list_subscriptions":      "list_subscriptions",
    "get_billing_portal":      "get_billing_portal",
    "rotate_key":              "rotate_key",
    "create_api_key":          "create_api_key",
    "list_api_keys":           "list_api_keys",
    "revoke_api_key":          "revoke_api_key",

    # Files
    "list_files":              "list_files",
    "read_file":               "read_file",
    "write_file":              "write_file",
    "upload_file":             "upload_file",
    "mkdir":                   "create_directory",        # rename: clarity
    "delete_file":             "delete_file",

    # Apps
    "list_apps":               "list_apps",
    "install_app":             "install_app",
    "get_app":                 "get_app_status",          # rename: clarity

    # Logs & modules
    "get_logs":                "get_logs",
    "list_modules":            "list_modules",
    "toggle_module":           "toggle_module",

    # Domains
    "list_domains":            "list_domains",
    "search_domain":           "search_domain",
    "register_domain":         "register_domain",
    "get_domain_detail":       "domain_detail",           # rename
    "list_domain_dns":         "list_domain_dns",
    "add_domain_dns":          "add_domain_dns",
    "delete_domain_dns":       "delete_domain_dns",
    "list_subdomains":         "list_subdomains",
    "add_subdomain":           "add_subdomain",
    "delete_subdomain":        "delete_subdomain",
    "link_domain":             "link_domain",
    "get_domain_nginx_snippet": "get_site_nginx_snippet",     # rename: it is the site's proxy
    "set_domain_nginx_snippet": "set_site_nginx_snippet",     # rename: it is the site's proxy
    "set_domain_usage":        "set_domain_usage",
    "registrant_verification_resend": "resend_registrant_verification",
    "domain_settings":         "domain_settings",
    "transfer_out_domain":     "transfer_out_domain",
    "enable_wildcard":         "enable_wildcard",

    # Custom SSL
    "upload_ssl_cert":         "upload_ssl_cert",

    # Business email
    "rotate_email_key": "rotate_email_key",
    "enable_email_domain": "enable_email_domain",
    "list_email_domains": "list_email_domains",
    "get_email_domain": "get_email_domain",
    "update_email_domain": "update_email_domain",
    "configure_email_dns": "configure_email_dns",
    "disable_email_domain": "disable_email_domain",
    "list_mailboxes": "list_mailboxes",
    "get_mailbox": "get_mailbox",
    "create_email_mailbox": "create_email_mailbox",
    "update_mailbox": "update_mailbox",
    "delete_email_mailbox": "delete_email_mailbox",
    "restore_mailbox": "restore_mailbox",
    "reset_email_mailbox_password": "reset_email_mailbox_password",
    "logout_mailbox_sessions": "logout_mailbox_sessions",
    "clear_mailbox_forwarding": "clear_mailbox_forwarding",
    "create_mailbox_token": "create_mailbox_token",
    "get_email_webmail_url": "get_email_webmail_url",
    "find_address": "find_address",
    "list_mailbox_aliases": "list_mailbox_aliases",
    "add_mailbox_alias": "add_mailbox_alias",
    "remove_mailbox_alias": "remove_mailbox_alias",
    "set_mailbox_aliases": "set_mailbox_aliases",
    "list_email_audit": "list_email_audit",
    "get_email_status":        "get_email_status",
    "setup_email":             "setup_email",
    "create_mailbox":          "create_mailbox",
    "delete_mailbox":          "delete_mailbox",
    "reset_mailbox_password":  "reset_mailbox_password",
    "get_webmail_url":         "get_webmail_url",

    # Webhooks
    "list_webhooks":           "list_webhooks",
    "create_webhook":          "create_webhook",
    "delete_webhook":          "delete_webhook",
    "test_webhook":            "test_webhook",

    # SMTP relay
    "get_smtp_relay":          "get_smtp_relay",
    "enable_smtp_relay":       "enable_smtp_relay",
    "revoke_smtp_relay":       "revoke_smtp_relay",

    # Site DNS
    "manage_dns":              "manage_dns",

    # SSH
    "get_ssh_info":            "get_ssh_info",
    "add_ssh_key":             "add_ssh_key",

    # WordPress
    "list_plugins":            "list_plugins",
    "list_themes":             "list_themes",
    "manage_plugin":           "manage_plugin",
    "manage_theme":            "manage_theme",
    "wp_check_updates":        "wp_check_updates",
    "wp_update_all":           "wp_update_all",

    # Cron
    "list_cron":               "list_cron",
    "add_cron":                "add_cron",
    "delete_cron":             "delete_cron",

    # SSL
    "get_ssl_info":            "ssl_info",                # rename
    "renew_ssl":               "ssl_renew",               # rename: verb→noun

    # PHP
    "list_php_versions":       "list_php_versions",
    "switch_php":              "switch_php",

    # Cache
    "get_cache_status":        "cache_status",            # rename
    "flush_cache":             "cache_flush",             # rename
    "toggle_cache":            "cache_toggle",            # rename

    # Database
    "wpdb_info":               "get_database_info",       # rename: clarity
    "wpdb_optimize":           "optimize_database",       # rename
    "wpdb_search_replace":     "database_search_replace", # rename
    "list_databases":          "list_databases",
    "list_tables":             "list_tables",
    "execute_query":           "execute_query",

    # System & security
    "get_stack_info":          "get_stack_info",
    "get_resource_snapshot":   "get_resource_snapshot",
    "malware_scan":            "run_malware_scan",        # rename

    # FTP
    "list_ftp_accounts":       "list_ftp_accounts",
    "create_ftp_account":      "create_ftp_account",
    "remove_ftp_account":      "remove_ftp_account",

    # Alerts
    "list_alert_rules":        "list_alert_rules",
    "create_alert_rule":       "create_alert_rule",
    "delete_alert_rule":       "delete_alert_rule",

    # Cloudflare (all renamed: cf_* → cloudflare_*)
    "cf_proxy_status":         "cloudflare_proxy_status",
    "cf_set_proxy":            "cloudflare_set_proxy",
    "cf_cache_purge":          "cloudflare_purge_cache",

    # Firewall
    "list_firewall_rules":     "list_firewall_rules",
    "add_firewall_rule":       "add_firewall_rule",
    "remove_firewall_rule":    "remove_firewall_rule",
    "list_port_forwards":      "list_port_forwards",
    "add_port_forward":        "add_port_forward",
    "remove_port_forward":     "remove_port_forward",

    # On-demand compute (LeaseWeb Public Cloud, hourly, ca-central-1)
    "list_compute_types":      "list_compute_types",
    "list_compute_images":     "list_compute_images",
    "launch_compute_instance": "launch_compute_instance",
    "list_compute_instances":  "list_compute_instances",
    "get_compute_instance":    "get_compute_instance",
    "start_compute_instance":  "start_compute_instance",
    "stop_compute_instance":   "stop_compute_instance",
    "reboot_compute_instance": "reboot_compute_instance",
    "terminate_compute_instance": "terminate_compute_instance",

    # Compute volumes — persistent machines that outlive their instance and can
    # be re-attached to a different instance type. detach/snapshot are queued,
    # not synchronous: callers poll get_compute_volume for the outcome.
    "list_compute_volumes":    "list_compute_volumes",
    "get_compute_volume":      "get_compute_volume",
    "create_compute_volume":   "create_compute_volume",
    "adopt_compute_instance":  "adopt_compute_instance",
    "detach_compute_volume":   "detach_compute_volume",
    "attach_compute_volume":   "attach_compute_volume",
    "snapshot_compute_volume": "snapshot_compute_volume",
    "delete_compute_volume":   "delete_compute_volume",
}


# ── Deliberately NOT exposed as MCP tools ────────────────────────────────
#
# If you add an SDK method that should stay out of MCP, add it here with a
# one-line reason. Otherwise validate() will fail.

NOT_IN_MCP: dict[str, str] = {
    "download_backup":   "streams a binary archive to a local file, waiting while the archive is prepared; meaningless over MCP — use the CLI (bh backups download)",
    "create_site":       "misnamed: it reports what payment already provisioned and creates nothing. get_checkout_status returns the same state plus the API key",
    "get_plan":          "subsumed by list_plans which returns full detail",
    "list_sites":        "not a priority; agents can call whoami for account overview",
    "ftp_set_password":  "password-handling surface; confirm with user before exposing",
}


# ── MCP tools that do NOT call a Client method (session helpers) ─────────
#
# The `set_api_key` tool mutates session state via api_client.set_session_key,
# not a Client instance method. Listed explicitly so validate() doesn't flag
# it as an orphan.

MCP_TOOLS_WITHOUT_SDK_TARGET: set[str] = {
    "set_api_key",
}


# ── Ignored client attributes (helpers, not API methods) ─────────────────

_CLIENT_NON_API = {
    "set_api_key", "get_api_key",
    # Session state, not API calls: they move a checkout_secret in and out
    # of the client so a caller can persist it across processes.
    "set_checkout_secret", "get_checkout_secret",
}


def _defined_tool_names() -> set:
    """Names of functions carrying an @mcp.tool() decorator in server.py.

    Parsed from source rather than imported: this runs at server.py's own import
    time, so the module is mid-execution and its namespace is not yet populated.
    """
    import ast
    import pathlib

    src_path = pathlib.Path(__file__).with_name("server.py")
    try:
        tree = ast.parse(src_path.read_text())
    except (OSError, SyntaxError):
        return set()          # cannot read it — leave the other checks to speak

    names = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        for dec in node.decorator_list:
            fn = dec.func if isinstance(dec, ast.Call) else dec
            if isinstance(fn, ast.Attribute) and fn.attr == "tool":
                names.add(node.name)
    return names


def validate() -> None:
    """Raise AssertionError if SDK_TO_MCP / NOT_IN_MCP / Client drift.

    Called once at module-import time from server.py. Drift surfaces at
    service start (systemctl start borealhost-mcp fails) instead of slipping
    into a silent release.
    """
    sdk_methods = {m for m in dir(Client)
                   if not m.startswith("_")
                   and callable(getattr(Client, m))
                   and m not in _CLIENT_NON_API}

    mapped = set(SDK_TO_MCP.keys())
    excluded = set(NOT_IN_MCP.keys())

    # 1. Every SDK method must be either mapped or excluded
    orphan_sdk = sdk_methods - mapped - excluded
    assert not orphan_sdk, (
        f"SDK methods not in SDK_TO_MCP or NOT_IN_MCP: {sorted(orphan_sdk)}. "
        f"Add to mcp/mcp_server/naming.py."
    )

    # 2. No SDK method can be in BOTH
    double = mapped & excluded
    assert not double, f"SDK methods in both SDK_TO_MCP and NOT_IN_MCP: {sorted(double)}"

    # 3. NOT_IN_MCP entries must reference real SDK methods
    fake_excluded = excluded - sdk_methods
    assert not fake_excluded, (
        f"NOT_IN_MCP entries that don't exist on Client: {sorted(fake_excluded)}"
    )

    # 4. SDK_TO_MCP keys must reference real SDK methods
    fake_mapped = mapped - sdk_methods
    assert not fake_mapped, (
        f"SDK_TO_MCP keys that don't exist on Client: {sorted(fake_mapped)}"
    )

    # 5. MCP tool names must be unique
    tool_names = list(SDK_TO_MCP.values())
    dupes = {t for t in tool_names if tool_names.count(t) > 1}
    assert not dupes, f"Duplicate MCP tool names in SDK_TO_MCP: {sorted(dupes)}"

    # 6. Every mapped tool name must actually be defined in server.py.
    #    Checks 1-5 only compare this file against the SDK, so a name could be
    #    promised here with no function behind it and nothing would notice —
    #    delete_subdomain sat that way until 2026-08-25. The registry is what an
    #    agent is told exists; a name in it that resolves to nothing is a tool
    #    the agent will try to call and cannot.
    for missing in sorted(set(tool_names) - _defined_tool_names()):
        raise AssertionError(
            f"SDK_TO_MCP maps to tool {missing!r}, which is not defined in "
            f"server.py. Write the @mcp.tool() function, or move the SDK method "
            f"to NOT_IN_MCP."
        )


# Validate at import time — fail fast, fail loud.
validate()
