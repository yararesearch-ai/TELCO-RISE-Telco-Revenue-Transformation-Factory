"""Headless Chromium Playwright E2E test against the built SvelteKit Control Tower."""

import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import sync_playwright


def _cached_chromium_binary() -> str | None:
    cache_dir = Path.home() / "Library" / "Caches" / "ms-playwright"
    if not cache_dir.is_dir():
        return None
    matches = sorted(
        cache_dir.glob("chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell")
    )
    return str(matches[-1]) if matches else None


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_playwright_control_tower_end_to_end(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    if not Path("apps/web/build/index.html").exists():
        pytest.skip("SvelteKit production build not present.")

    monkeypatch.setenv("RISE_REGISTRY_DB", str(tmp_path / "pw_e2e.db"))
    monkeypatch.setenv("RISE_CONNECTIONS_FILE", str(tmp_path / "pw_conns.json"))
    port = _free_port()

    config = uvicorn.Config(
        "telco_rise.api.app:app",
        host="127.0.0.1",
        port=port,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait briefly for uvicorn socket readiness
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.05)

    try:
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(headless=True)
            except Exception as exc:
                fallback = _cached_chromium_binary()
                if not fallback:  # pragma: no cover
                    pytest.skip(f"Playwright Chromium unavailable: {exc}")
                browser = pw.chromium.launch(headless=True, executable_path=fallback)

            page = browser.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda err: errors.append(str(err)))

            page.set_viewport_size({"width": 1280, "height": 800})
            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            page.get_by_role("heading", name="TELCO RISE").wait_for()
            page.get_by_text("Topology & Mapping Workbench").wait_for()

            # Check interactive SFI & Rate Card Ingestion tab
            page.get_by_role("tab", name="SFI & Rate Ingest").click()
            page.get_by_role("button", name="Assess SFI Core").click()
            page.get_by_text("Active OmniStudio items to migrate:").wait_for()

            # Cutover Gate: Sync Registry, approve EuroConnectQCP, verify live equivalence match
            page.get_by_role("button", name="2. Cutover Gate").click()
            page.get_by_role("button", name="Sync Registry from Estate").click()
            qcp_row = page.locator("tr", has_text="EuroConnectQCP")
            qcp_row.wait_for()
            qcp_row.get_by_role("button", name="Approve").click()

            scen1_row = page.locator("tr", has_text="EC-SCEN-001")
            scen1_row.get_by_text("matched").wait_for()
            page.get_by_text("33-Scenario Telecom Library").wait_for()
            page.get_by_text("/33 scenarios verified").wait_for()

            # Cutover Gate -> DRO & Agents + Org Connections
            page.get_by_role("tab", name="DRO & Agents").click()
            page.get_by_text("11-Agent LangGraph Workforce").wait_for()
            page.get_by_role("region", name="Live Execution Traces").wait_for()

            page.get_by_role("tab", name="Org Connections").click()
            page.get_by_placeholder("Never echoed in API/UI responses").fill("tok_secret_pw")
            page.get_by_role("button", name="Store Connection").click()
            page.locator("td", has_text="Encrypted").wait_for()

            # Executive Case: ROI & Digital Twin
            page.get_by_role("button", name="3. Executive Case").click()
            page.get_by_text("EUR 1010000.00").wait_for()
            page.get_by_text("Digital Migration Twin:").wait_for()

            # Bottom About TELCO RISE screen fits 1280x720 desktop with zero scroll
            page.set_viewport_size({"width": 1280, "height": 720})
            page.get_by_role("button", name="About TELCO RISE").click()
            page.get_by_text(
                "TELCO RISE: Open AI-Led Telecom Revenue Transformation Factory"
            ).wait_for()
            page.get_by_text("NaaS, CAMARA & Agentforce").wait_for()
            no_scroll = page.evaluate(
                "() => document.documentElement.scrollHeight "
                "<= document.documentElement.clientHeight"
            )
            assert no_scroll, (
                "About TELCO RISE screen must fit desktop viewport without scrolling"
            )

            assert errors == []
            browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=5)
