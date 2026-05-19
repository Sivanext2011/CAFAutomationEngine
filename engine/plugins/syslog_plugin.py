"""
Syslog Plugin - Generates eric-log-transformer syslog egress YAML.
"""


def generate_syslog_yaml(input_data: dict) -> dict:
    """Generate syslog egress YAML from input."""
    host = input_data.get("host", "")
    port = input_data.get("port", "514")
    protocol = input_data.get("protocol", "udp")
    tls_enabled = input_data.get("tlsEnabled", False)
    trust_list = input_data.get("trustListName", "syslog-ca-list")

    # Build inclusions from filter flags
    inclusions = input_data.get("inclusions", [])
    if not inclusions:
        filter_all = input_data.get("filterAll", False)
        if not filter_all:
            if input_data.get("filterAudit", True):
                inclusions.append({"field": "log_type", "value": "audit"})
            if input_data.get("filterSecurity", True):
                inclusions.append({"field": "log_type", "value": "security"})

    lines = [
        "eric-log-transformer:",
        "  egress:",
        "    syslog:",
        "      enabled: true",
        "      remoteHosts:",
        f'        - host: "{host}"',
        f"          port: {port}",
        f'          protocol: "{protocol}"',
    ]

    if tls_enabled:
        lines.extend([
            "      tls:",
            "        enabled: true",
            "        certificates:",
            f'          trustedCertificateListName: "{trust_list}"',
        ])

    if inclusions:
        lines.append("      inclusions:")
        for inc in inclusions:
            lines.append(f'        - field: "{inc.get("field", "log_type")}"')
            lines.append(f'          value: "{inc.get("value", "")}"')

    yaml_content = "\n".join(lines) + "\n"
    return {"yaml": yaml_content, "filename": "z_eric-log-transformer-syslog.yaml"}
