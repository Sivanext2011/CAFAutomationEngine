"""
ENM Plugin - Generates SNMP alarm provider YAML configuration.
"""


def generate_snmp_yaml(input_data: dict) -> dict:
    """Generate SNMP alarm provider YAML from input."""
    version = input_data.get("version", "v2c")
    oam_ip = input_data.get("oamIngressIp", "")
    enm_vip = input_data.get("enmFmVip", "")
    enm_port = input_data.get("enmPort", "162")

    lines = [
        "eric-fh-snmp-alarm-provider:",
        f'  sourceIdentifier: "{oam_ip}"',
        "  service:",
        "    snmpTrapConfig:",
        "      trapTargets:",
        f'        - address: "{enm_vip}"',
        f"          port: {enm_port}",
    ]

    if version == "v2c":
        community = input_data.get("community", "public")
        lines.extend([
            '          version: "v2c"',
            f'          community: "{community}"',
        ])
    elif version == "v3":
        lines.extend([
            '          version: "v3"',
            f'          userName: "{input_data.get("userName", "")}"',
            f'          securityLevel: "{input_data.get("securityLevel", "authPriv")}"',
        ])
        sec = input_data.get("securityLevel", "")
        if sec in ("authNoPriv", "authPriv"):
            lines.append(f'          authProtocol: "{input_data.get("authProtocol", "SHA")}"')
            lines.append(f'          authPassword: "{input_data.get("authPassword", "")}"')
        if sec == "authPriv":
            lines.append(f'          privProtocol: "{input_data.get("privProtocol", "AES")}"')
            lines.append(f'          privPassword: "{input_data.get("privPassword", "")}"')

    yaml_content = "\n".join(lines) + "\n"
    return {"yaml": yaml_content, "filename": "z_eric-fh-snmp-alarm-provider.yaml"}
