def test_analytics_empty_and_with_devices(client, admin_headers):
    empty = client.get("/analytics/devices", headers=admin_headers)
    assert empty.status_code == 200
    assert empty.json()["total_devices"] == 0
    devices = [
        {"device_id": "RTR-1", "name": "Core Router", "device_type": "router", "ip_address": "10.0.0.1", "status": "online"},
        {"device_id": "SW-1", "name": "Floor Switch", "device_type": "switch", "ip_address": "10.0.0.2", "status": "offline"},
    ]
    for payload in devices:
        assert client.post("/devices", json=payload, headers=admin_headers).status_code == 201
    assert client.patch("/devices/RTR-1/status", json={"status": "offline"}, headers=admin_headers).status_code == 200
    assert client.patch("/devices/RTR-1/status", json={"status": "online"}, headers=admin_headers).status_code == 200
    assert client.patch("/devices/RTR-1/status", json={"status": "offline"}, headers=admin_headers).status_code == 200
    result = client.get("/analytics/devices", headers=admin_headers).json()
    assert result["total_devices"] == 2
    assert result["total_alerts"] == 2
    assert result["offline_count"] == 2
    assert result["latest_alerts"][0]["device_id"] == "RTR-1"
    assert result["repeated_alert_devices"] == [{"device_id": "RTR-1", "name": "Core Router", "alert_count": 2}]
    assert {row["device_id"]: row["alert_count"] for row in result["alerts_per_device"]} == {"RTR-1": 2, "SW-1": 0}