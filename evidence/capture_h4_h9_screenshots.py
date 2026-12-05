from pathlib import Path

from dotenv import dotenv_values
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent
SHOTS = {handson: ROOT / f"hands-on-{handson}" / "screenshots" for handson in range(4, 10)}
ENV = dotenv_values(ROOT.parent / "fastapi-react" / ".env")


def sign_in(page, username: str, password: str) -> None:
    page.goto("http://localhost:5173/", wait_until="networkidle")
    page.get_by_label("Username").fill(username)
    page.locator("#password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.locator(".sidebar").wait_for(state="visible", timeout=15000)
    page.locator("#inventory tbody .device-name").first.wait_for(state="visible", timeout=15000)


def main() -> None:
    if not ENV.get("DEMO_ADMIN_PASSWORD") or not ENV.get("DEMO_VIEWER_PASSWORD"):
        raise SystemExit("Local demo passwords are missing from fastapi-react/.env")

    for folder in SHOTS.values():
        folder.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page(viewport={"width": 1440, "height": 1100}, device_scale_factor=1)

        sign_in(page, "admin", ENV["DEMO_ADMIN_PASSWORD"])
        page.screenshot(path=str(SHOTS[5] / "react-dashboard.png"), full_page=True)
        page.screenshot(path=str(SHOTS[9] / "admin-dashboard.png"), full_page=True)
        page.get_by_role("button", name="Add device").click()
        page.get_by_role("dialog").wait_for(state="visible")
        page.locator(".modal").screenshot(path=str(SHOTS[6] / "add-device-form.png"))
        page.get_by_role("button", name="Close dialog").click()

        page.get_by_role("textbox", name="Search devices").fill("Cisco")
        page.locator("#inventory tbody tr").filter(has_text="Cisco").first.wait_for(state="visible", timeout=15000)
        page.screenshot(path=str(SHOTS[6] / "search-cisco.png"), full_page=True)
        page.get_by_label("Filter by status").select_option("online")
        page.get_by_label("Filter by device type").select_option("switch")
        page.locator("#inventory tbody tr").filter(has_text="Cisco").first.wait_for(state="visible", timeout=15000)
        page.screenshot(path=str(SHOTS[6] / "combined-filters.png"), full_page=True)
        page.locator("#analytics").screenshot(path=str(SHOTS[7] / "analytics-dashboard.png"))

        page.get_by_role("button", name="Sign out").click()
        sign_in(page, "viewer", ENV["DEMO_VIEWER_PASSWORD"])
        page.screenshot(path=str(SHOTS[9] / "viewer-dashboard.png"), full_page=True)
        viewer_add_controls = page.get_by_role("button", name="Add device").count()
        viewer_status_controls = page.locator(".action-cell select").count()
        if viewer_add_controls or viewer_status_controls:
            raise AssertionError("Viewer screenshot must not show admin controls")
        print(f"Admin dashboard: captured; Add Device visible")
        print(f"Viewer dashboard: captured; Add Device={viewer_add_controls}, status controls={viewer_status_controls}")

        browser.close()


if __name__ == "__main__":
    main()
