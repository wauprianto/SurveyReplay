"""Optional local real-browser smoke test (requires Playwright + Chromium)."""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

from surveyreplay.demo import form, xlsx


def main():
    port = 8876
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "surveyreplay.studio:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--no-access-log",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(60):
            if server.poll() is not None:
                raise RuntimeError("Local Studio process failed")
            try:
                with urlopen(url, timeout=1) as r:
                    if r.status == 200:
                        break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Local Studio did not start")
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
            root = Path(tmp)
            (root / "before.xlsx").write_bytes(xlsx(form(15)))
            (root / "after.xlsx").write_bytes(xlsx(form(18)))
            (root / "data.csv").write_text(
                "age,working\n16,yes\n18,no\n20,yes\n", encoding="utf-8"
            )
            browser = p.chromium.launch(
                executable_path=os.environ.get("CHROMIUM_BIN") or None
            )
            try:
                for width, height in [(1280, 900), (390, 844)]:
                    page = browser.new_page(
                        viewport={"width": width, "height": height},
                        accept_downloads=True,
                        reduced_motion="reduce",
                    )
                    errors = []
                    page.on(
                        "pageerror",
                        lambda error, errors=errors: errors.append(str(error)),
                    )
                    page.route(
                        "**/*",
                        lambda route: (
                            route.continue_()
                            if route.request.url.startswith(url + "/")
                            else route.abort()
                        ),
                    )
                    page.goto(url)
                    assert "45%" in page.locator("#results").inner_text()
                    if width == 390:
                        expect(page.locator("#table-scroll-hint")).to_be_visible()
                        assert page.locator(".table-scroll").evaluate(
                            "(el) => el.scrollWidth > el.clientWidth"
                        )
                    # Synthetic playback must reflect engine decisions and remain keyboard-accessible.
                    snapshots = os.environ.get("STUDIO_SCREENSHOTS")
                    if snapshots:
                        Path(snapshots).mkdir(parents=True, exist_ok=True)
                        page.screenshot(
                            path=Path(snapshots) / f"{width}-impact.png",
                            full_page=True,
                            animations="disabled",
                        )
                    replay = page.locator('.view-nav [data-view="playback"]')
                    replay.focus()
                    page.keyboard.press("Enter")
                    expect(page.locator("#playback-view")).to_be_visible()
                    expect(page.locator("#record-id")).not_to_have_text("—")
                    if snapshots:
                        page.screenshot(
                            path=Path(snapshots) / f"{width}-replay.png",
                            full_page=True,
                            animations="disabled",
                        )
                    page.locator("#next-step").focus()
                    page.keyboard.press("Enter")
                    expect(page.locator("#step-badge")).to_have_text("Q02")
                    expect(page.locator("#after-state")).to_have_text(
                        "Question skipped"
                    )
                    page.locator('.view-nav [data-view="report"]').click()
                    expect(page.locator("#report-view")).to_be_visible()
                    expect(page.locator(".shift small")).to_have_css(
                        "color", "rgb(252, 250, 255)"
                    )
                    if snapshots:
                        page.screenshot(
                            path=Path(snapshots) / f"{width}-reports.png",
                            full_page=True,
                            animations="disabled",
                        )
                    # Keyboard-test mode selection and check focus stays actionable.
                    mode = page.locator('button[data-mode="files"]')
                    mode.focus()
                    page.keyboard.press("Enter")
                    assert mode.get_attribute("aria-pressed") == "true"
                    for key, path in [
                        ("before", "before.xlsx"),
                        ("after", "after.xlsx"),
                        ("data", "data.csv"),
                    ]:
                        page.locator(f'input[name="{key}"]').set_input_files(
                            root / path
                        )
                    page.locator('input[name="target"]').fill("working")
                    page.locator('input[name="positive"]').fill("yes")
                    with page.expect_response(
                        lambda response: (
                            response.url == url + "/run"
                            and response.request.method == "POST"
                        )
                    ) as run_response:
                        page.locator("button.primary").click()
                    assert run_response.value.status == 200
                    expect(page.locator('button[data-format="json"]')).to_be_enabled()
                    with page.expect_download() as download:
                        page.locator('button[data-format="json"]').click()
                    report = json.loads(Path(download.value.path()).read_text())
                    assert report["result"]["before"]["estimate"] == 100 * 2 / 3
                    assert report["result"]["after"]["estimate"] == 50
                    assert report["result"]["n"] == 3
                    assert page.locator("#replay-data").count() == 0
                    page.locator('.view-nav [data-view="playback"]').click()
                    expect(page.locator("#playback-view")).to_contain_text(
                        "Aggregate-only study"
                    )
                    assert page.locator("#record-id").count() == 0
                    page.locator('.view-nav [data-view="report"]').click()
                    with page.expect_download() as review_download:
                        page.locator('button[data-format="review-bundle"]').click()
                    bundle = Path(review_download.value.path()).read_bytes()
                    from surveyreplay.review import import_bundle

                    import_bundle(bundle)
                    # Screenshot only the bundled example, never uploaded data.
                    assert page.evaluate(
                        "document.documentElement.scrollWidth <= innerWidth"
                    ), "horizontal page overflow"
                    assert not errors, errors
                    print(
                        f"Chromium {width}x{height}: keyboard, synthetic upload, JSON export, no overflow"
                    )
                    page.close()
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    main()
