"""
Mediation Plugin - Builds SFTP publishing destination config.
"""


def build_dest_config(input_data: dict) -> dict:
    """Build publishing destination JSON from user input."""
    settings = input_data.get("settings", {})
    entry = input_data if "primaryHost" in input_data else input_data.get("entry", input_data)

    config = {
        "sftp": {
            "commonConfig": {
                "sftpRetryAttempts": settings.get("retryAttempts", "0"),
                "sftpBinaryMode": settings.get("binaryMode", "false"),
                "sftpStrictHostKeyCheck": settings.get("strictHostKey", "yes"),
                "sftpConnectionTimeout": settings.get("connTimeout", "5000"),
            },
            "partitionConfigs": [{
                "partitionId": entry.get("partitionId", "1"),
                "primaryDestination": {
                    "sftpHostname": entry.get("primaryHost", ""),
                    "sftpUserName": entry.get("primaryUser", ""),
                    "sftpPassword": entry.get("primaryPassword", ""),
                    "sftpPortNumber": entry.get("primaryPort", "22"),
                    "sftpDestinationFolder": entry.get("primaryDestFolder", ""),
                    "sftpErrorDestinationFolder": entry.get("primaryErrorFolder", "") or (entry.get("primaryDestFolder", "") + "_error"),
                },
            }],
        },
    }

    if entry.get("fileType"):
        config["sftp"]["partitionConfigs"][0]["fileType"] = entry["fileType"]

    if entry.get("secondaryHost"):
        config["sftp"]["partitionConfigs"][0]["secondaryDestination"] = {
            "sftpHostname": entry["secondaryHost"],
            "sftpUserName": entry.get("secondaryUser") or entry.get("primaryUser", ""),
            "sftpPassword": entry.get("secondaryPassword") or entry.get("primaryPassword", ""),
            "sftpPortNumber": entry.get("secondaryPort", "22"),
            "sftpDestinationFolder": entry.get("secondaryDestFolder") or entry.get("primaryDestFolder", ""),
            "sftpErrorDestinationFolder": entry.get("secondaryErrorFolder") or entry.get("primaryErrorFolder", "") or (entry.get("primaryDestFolder", "") + "_error"),
        }

    return config
