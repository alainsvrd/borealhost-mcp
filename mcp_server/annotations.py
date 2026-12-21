"""MCP tool annotations: which tools read, which only add, which destroy.

Per the MCP spec, a tool without annotations is presumed to be a destructive,
non-read-only one. A host that asks its human before destructive calls (Claude
and others do) therefore asks before EVERY BorealHost call, and a human asked
187 times stops reading. Classifying the tools leaves the prompts on the calls
that matter: deleting backups and snapshots, terminating compute, dropping DB
users, deleting DNS, revoking keys, decommissioning.

Fail-safe: a tool in neither list below is DESTRUCTIVE. A new tool therefore
prompts until someone decides it does not.

The hints are advisory — the host decides what to do with them. The server-side
control is the API's two-step confirmation (web/apps/api/destructive.py,
setting BH_DESTRUCTIVE_CONFIRM).
"""

READ_ONLY = frozenset({
    'whoami', 'list_plans', 'get_checkout_status', 'list_checkouts', 'get_wallet',
    'get_site_status', 'get_app_status', 'list_apps', 'list_snapshots',
    'get_snapshot_usage', 'list_backups', 'browse_backup', 'get_file_recovery',
    'get_database_recovery', 'get_metrics', 'get_disk', 'preview_disk_change', 'preview_scale',
    'list_subscriptions', 'list_api_keys', 'get_ssh_info', 'list_files', 'read_file',
    'list_plugins', 'list_themes', 'wp_check_updates', 'list_cron', 'ssl_info',
    'list_php_versions', 'cache_status', 'get_database_info', 'list_databases',
    'list_tables', 'execute_query', 'get_stack_info', 'get_resource_snapshot',
    'cloudflare_proxy_status', 'list_ftp_accounts', 'list_alert_rules',
    'list_firewall_rules', 'list_port_forwards', 'get_logs', 'list_domains',
    'search_domain', 'domain_detail', 'list_subdomains', 'get_site_nginx_snippet',
    'list_domain_dns', 'list_modules', 'list_compute_types', 'list_compute_images',
    'list_compute_instances', 'get_compute_instance', 'list_compute_volumes',
    'get_compute_volume', 'list_support_tickets', 'get_support_ticket',
    'get_backup_retention', 'get_backup_paths', 'list_redirects', 'list_db_users', 'list_email_domains',
    'get_email_domain', 'list_mailboxes', 'get_mailbox', 'find_address',
    'list_mailbox_aliases', 'list_email_audit', 'get_email_status', 'list_webhooks',
    'get_smtp_relay',
})

# Writes that only ADD: nothing existing is overwritten, removed or exposed, and
# nothing is bought. Credential grants (SSH/FTP keys, webmail tokens), network
# openings and anything that spends money are deliberately NOT here.
ADDITIVE = frozenset({
    'set_api_key', 'request_api_key', 'claim_api_key', 'create_checkout',
    'update_checkout', 'create_snapshot', 'create_b2_snapshot', 'schedule_snapshot',
    'create_backup', 'recover_backup_files', 'recover_backup_database',
    'create_directory', 'add_cron', 'ssl_renew', 'cache_flush', 'optimize_database',
    'run_malware_scan', 'create_alert_rule', 'add_redirect', 'create_support_ticket',
    'reply_support_ticket', 'add_subdomain', 'install_app', 'test_webhook',
    'create_webhook', 'add_domain_dns', 'resend_registrant_verification',
    'start_compute_instance', 'snapshot_compute_volume',
})


def classify(name):
    if name in READ_ONLY:
        return 'read'
    if name in ADDITIVE:
        return 'additive'
    return 'destructive'


def apply(mcp):
    """Set annotations on every registered tool. A no-op on an mcp too old to have them."""
    try:
        from mcp.types import ToolAnnotations
    except ImportError:                         # pragma: no cover — mcp < 1.7
        return
    for tool in mcp._tool_manager.list_tools():
        if not hasattr(tool, 'annotations'):    # pragma: no cover
            return
        kind = classify(tool.name)
        if kind == 'read':
            tool.annotations = ToolAnnotations(readOnlyHint=True)
        else:
            tool.annotations = ToolAnnotations(
                readOnlyHint=False, destructiveHint=(kind == 'destructive'))
