"""
SDP Plugin - Builds realms and peers JSON from user input.
Handles: URI construction, realm grouping by appGrp, index1/index2, connectAddresses, merge with existing.
"""


def build_sdp_config(input_data: dict) -> dict:
    """Transform user input into realms + peers JSON ready for CLI."""
    settings = input_data.get("settings", {})
    entries = input_data.get("entries", [])

    port = settings.get("port", "3868")
    transport = settings.get("transport", "sctp")
    strategy = settings.get("strategy", "round-robin")
    apps = [s.strip() for s in settings.get("applications", "").split(",") if s.strip()]
    initiate = settings.get("initiateConnection", True)
    raise_alarm = settings.get("raiseAlarm", True)
    app_grps = [s.strip() for s in settings.get("appGrps", "cha1").split(",") if s.strip()]

    def build_uri(host):
        return f"aaa://{host}:{port};transport={transport}"

    # Group entries by realm
    realm_map = {}  # key: (realm, appGrp) -> {idx1_peers, idx2_peers, sdp_ids}
    all_peers = []
    seen_peers = set()

    for entry in entries:
        realm = entry.get("realm", "")
        sdp_ids = [s.strip() for s in entry.get("sdpIds", "").split(",") if s.strip()] or [realm]
        idx1_hosts = [s.strip() for s in entry.get("idx1Hosts", "").split(",") if s.strip()]
        idx2_hosts = [s.strip() for s in entry.get("idx2Hosts", "").split(",") if s.strip()]
        idx1_connect = entry.get("idx1ConnectIps", "")
        idx2_connect = entry.get("idx2ConnectIps", "")

        for grp in app_grps:
            key = f"{realm}|{grp}"
            if key not in realm_map:
                realm_map[key] = {"realm": realm, "appGrp": grp, "sdp_ids": sdp_ids, "idx1": [], "idx2": []}

            for host in idx1_hosts:
                uri = build_uri(host)
                realm_map[key]["idx1"].append(uri)
                peer_key = f"{uri}|{grp}"
                if peer_key not in seen_peers:
                    seen_peers.add(peer_key)
                    peer = {"peer": uri, "appGrp": grp, "initiateConnection": initiate, "raiseAlarm": raise_alarm}
                    if idx1_connect:
                        peer["connectAddresses"] = [s.strip() for s in idx1_connect.split(",") if s.strip()]
                    all_peers.append(peer)

            for host in idx2_hosts:
                uri = build_uri(host)
                realm_map[key]["idx2"].append(uri)
                peer_key = f"{uri}|{grp}"
                if peer_key not in seen_peers:
                    seen_peers.add(peer_key)
                    peer = {"peer": uri, "appGrp": grp, "initiateConnection": initiate, "raiseAlarm": raise_alarm}
                    if idx2_connect:
                        peer["connectAddresses"] = [s.strip() for s in idx2_connect.split(",") if s.strip()]
                    all_peers.append(peer)

    # Build realms
    realms = []
    for data in realm_map.values():
        addresses = []
        if data["idx1"]:
            addresses.append({"index": 1, "peerAddresses": data["idx1"]})
        if data["idx2"]:
            addresses.append({"index": 2, "peerAddresses": data["idx2"]})
        realms.append({
            "realm": data["realm"],
            "appGrp": data["appGrp"],
            "sdp_id": data["sdp_ids"],
            "applications": apps,
            "initiateConnection": initiate,
            "strategy": strategy,
            "addresses": addresses,
        })

    return {"realms": realms, "peers": all_peers}


def merge_sdp_config(existing_realms: list, existing_peers: list, new_realms: list, new_peers: list) -> dict:
    """Merge new config with existing (add/update, keep others)."""
    merged_realms = list(existing_realms)
    for nr in new_realms:
        idx = next((i for i, r in enumerate(merged_realms) if r.get("realm") == nr["realm"] and r.get("appGrp") == nr["appGrp"]), -1)
        if idx >= 0:
            merged_realms[idx] = nr
        else:
            merged_realms.append(nr)

    merged_peers = list(existing_peers)
    for np in new_peers:
        idx = next((i for i, p in enumerate(merged_peers) if p.get("peer", "").lower() == np["peer"].lower() and p.get("appGrp") == np["appGrp"]), -1)
        if idx >= 0:
            merged_peers[idx] = np
        else:
            merged_peers.append(np)

    return {"realms": merged_realms, "peers": merged_peers}
