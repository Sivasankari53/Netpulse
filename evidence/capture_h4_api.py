from dotenv import dotenv_values
import httpx


ENV = dotenv_values("/home/sivasm615/Netpulse/fastapi-react/.env")
BASE_URL = "http://127.0.0.1:8014"


def main() -> None:
    client = httpx.Client(base_url=BASE_URL, timeout=10)
    login = client.post("/auth/login", json={"username": "admin", "password": ENV["DEMO_ADMIN_PASSWORD"]})
    if login.status_code != 200:
        raise SystemExit(f"Admin login failed with HTTP {login.status_code}")
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    device = {
        "device_id": "RTR-401",
        "name": "Hands-on 4 Trace Router",
        "device_type": "router",
        "ip_address": "192.168.40.1",
        "status": "online",
    }
    registration = client.post("/devices", headers=headers, json=device)
    if registration.status_code != 201:
        raise SystemExit(f"Device registration failed with HTTP {registration.status_code}")

    request_id = "lab-h4-offline-401"
    traced_headers = {**headers, "X-Request-ID": request_id}
    first = client.patch("/devices/RTR-401/status", headers=traced_headers, json={"status": "offline"})
    second = client.patch("/devices/RTR-401/status", headers={**headers, "X-Request-ID": "lab-h4-repeat-401"}, json={"status": "offline"})
    alerts = client.get("/alerts", headers=traced_headers)
    matching = [alert for alert in alerts.json() if alert["device_id"] == "RTR-401"]
    if first.status_code != 200 or second.status_code != 200 or len(matching) != 1:
        raise SystemExit("H4 status or alert assertion failed")
    if first.headers.get("x-request-id") != request_id or alerts.headers.get("x-request-id") != request_id:
        raise SystemExit("Request ID did not return to the client")
    print(f"registration_status={registration.status_code}")
    print(f"first_offline_patch={first.status_code} repeated_offline_patch={second.status_code}")
    print(f"request_id={request_id} response_header={first.headers.get('x-request-id')}")
    print(f"alerts_for_RTR-401={len(matching)}")
    print(f"alert_message={matching[0]['message']}")


if __name__ == "__main__":
    main()
