def device(device_id="RTR-101", status="online"):
    return {"device_id": device_id, "name": "Branch Router", "device_type": "router", "ip_address": "192.168.10.1", "status": status}


def test_health_and_request_id(client):
    response = client.get("/health", headers={"X-Request-ID": "lab_trace_1"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "lab_trace_1"


def test_register_duplicate_and_offline_alert(client, admin_headers):
    assert client.post("/devices", json=device(), headers=admin_headers).status_code == 201
    assert client.post("/devices", json=device(), headers=admin_headers).status_code == 409
    for _ in range(2):
        assert client.patch("/devices/RTR-101/status", json={"status": "offline"}, headers=admin_headers).status_code == 200
    assert len(client.get("/alerts", headers=admin_headers).json()) == 1


def test_validation_and_viewer_permissions(client, admin_headers, viewer_headers):
    invalid = device()
    invalid["ip_address"] = "999.999.1.1"
    assert client.post("/devices", json=invalid, headers=admin_headers).status_code == 422
    assert client.post("/devices", json=device(), headers=viewer_headers).status_code == 403
    assert client.get("/devices").status_code == 401


def test_search_filters_and_pagination(client, admin_headers):
    first = device()
    second = {**device("SW-102"), "name": "Floor Switch", "device_type": "switch", "ip_address": "192.168.10.2", "status": "offline"}
    for payload in (first, second):
        assert client.post("/devices", json=payload, headers=admin_headers).status_code == 201
    response = client.get("/devices?search=Floor&status=offline&device_type=switch", headers=admin_headers)
    assert [row["device_id"] for row in response.json()] == ["SW-102"]
    assert client.get("/devices?limit=101", headers=admin_headers).status_code == 422


def test_duplicate_ip_is_conflict_and_missing_device_is_404(client, admin_headers):
    assert client.post("/devices", json=device(), headers=admin_headers).status_code == 201
    duplicate_ip = {**device("RTR-102"), "name": "Another Router"}
    assert client.post("/devices", json=duplicate_ip, headers=admin_headers).status_code == 409
    assert client.get("/devices/not-found", headers=admin_headers).status_code == 404


def test_probe_is_simulated_and_does_not_change_device(client, admin_headers):
    assert client.post("/devices", json=device(), headers=admin_headers).status_code == 201
    probe = client.get("/devices/RTR-101/probe", headers=admin_headers)
    assert probe.json() == {"device_id": "RTR-101", "reachable": True, "simulated": True}
    assert client.get("/devices/RTR-101", headers=admin_headers).json()["status"] == "online"
    assert client.get("/alerts", headers=admin_headers).json() == []