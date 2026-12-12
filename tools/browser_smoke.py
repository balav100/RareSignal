"""Verify detector comparison, operating point, scoring and mobile layout."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--chromium")
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--ignore-https-errors", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 1060}, ignore_https_errors=args.ignore_https_errors)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url)
        page.get_by_role("heading", name="Operating point").wait_for()
        outside = page.get_by_role("button", name="One-Class SVM")
        outside.click()
        assert outside.get_attribute("aria-pressed") == "true"
        slider = page.get_by_role("slider")
        before = slider.input_value()
        slider.press("ArrowLeft")
        assert slider.input_value() != before
        page.get_by_role("button", name="Best validation F1").click()
        page.get_by_role("button", name="Random Forest").click()
        page.get_by_role("button", name="Score sample").click()
        page.get_by_role("heading", name="Scania test examples").wait_for()
        if args.captures:
            args.captures.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=args.captures / "workspace.png")
        with page.expect_download() as download:
            page.get_by_role("button", name="Export scores").click()
        assert download.value.suggested_filename == "raresignal-scores.json"
        csv = page.request.get(args.url.rstrip("/") + "/api/sample.csv")
        page.locator("input[type=file]").set_input_files({"name": "measured.csv", "mimeType": "text/csv", "buffer": csv.body()})
        page.get_by_role("heading", name="measured.csv").wait_for()
        page.locator("input[type=file]").set_input_files({"name": "invalid.csv", "mimeType": "text/csv", "buffer": b"invalid"})
        page.get_by_role("alert").wait_for()
        assert "headers" in page.get_by_role("alert").inner_text()
        page.get_by_role("link", name="Overview").click()
        page.get_by_role("heading", name="Find the failures hidden in routine telemetry.").wait_for()
        if args.captures:
            page.screenshot(path=args.captures / "overview.png")
        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_role("link", name="Open the detection lab").click()
        page.get_by_role("heading", name="Operating point").wait_for()
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        if args.captures:
            page.screenshot(path=args.captures / "mobile.png")
        assert not errors, errors
        browser.close()
    print("Desktop and mobile workflows passed.")


if __name__ == "__main__":
    main()
