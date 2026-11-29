"""Regenerate the screenshots in docs/ from the running app.

Starts SOPatch in demo mode against a throwaway database, seeds a review queue,
drives the UI with Playwright and writes the PNGs the README uses.

    pip install -r requirements-dev.txt
    playwright install chromium
    python scripts/shoot_docs.py

Demo mode makes no external calls, so no API keys are needed. It writes only to
docs/ and a temp directory.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from urllib.parse import urljoin
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DOCS = REPO / "docs"
VIEWPORT = {"width": 1280, "height": 800}
# Retina-scale so the text stays crisp after GitHub and LinkedIn recompress it.
SCALE = 2


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_for_server(base, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{base}/healthz", timeout=1) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def _seed(db_path):
    """An older run that has already been approved, so the queue isn't empty.

    The demo returns the chatbot-launch analysis for every run, so the seeded
    change is about chat escalations too. The run that gets photographed is the
    one the dashboard's Simulate button creates.
    """
    sys.path.insert(0, str(REPO))
    os.environ["SOPATCH_DB"] = db_path
    from core.store import ReviewStore
    from demo_data import DEMO_ANALYSIS

    store = ReviewStore(db_path=db_path)
    approved = store.create_run(
        "Jira OPS-42",
        "OPS-42: Chat escalations now tagged [chat-escalation]\n\n"
        "Unresolved chatbot queries are escalated to Zendesk with the "
        "[chat-escalation] tag. QA and reporting SOPs should cover these tickets.",
        DEMO_ANALYSIS,
    )
    store.record_event(approved, "notified", detail="log")
    store.set_decision(approved, "approved", actor="Will Tam")


def main():
    from playwright.sync_api import sync_playwright

    tmp = tempfile.mkdtemp(prefix="sopatch-shots-")
    db_path = os.path.join(tmp, "shots.db")
    _seed(db_path)

    port = _free_port()
    base = f"http://127.0.0.1:{port}"
    env = {**os.environ, "SOPATCH_DEMO": "1", "SOPATCH_DB": db_path,
           "PORT": str(port), "FLASK_DEBUG": "0"}
    server = subprocess.Popen([sys.executable, "app.py"], cwd=REPO, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not _wait_for_server(base):
            raise SystemExit("the demo server did not come up")
        DOCS.mkdir(exist_ok=True)

        with sync_playwright() as p:
            browser = p.chromium.launch()
            # UTC, so the dashboard's clock matches the UTC times on the review pages.
            page = browser.new_page(viewport=VIEWPORT, device_scale_factor=SCALE,
                                    timezone_id="UTC")
            # Pin the light theme: it reads better in a README than dark.
            page.add_init_script(
                "try { localStorage.setItem('sopatch-theme','light'); } catch (e) {}")

            # 1. The dashboard mid-story: a Jira release has just been picked up,
            #    the SOPs are flagged, and the reviewer has a real link to open.
            page.goto(base, wait_until="networkidle")
            page.click("#btn-simulate")
            page.wait_for_selector(".review-link", timeout=30_000)
            page.wait_for_timeout(400)
            page.screenshot(path=str(DOCS / "demo.png"))
            review_url = page.get_attribute(".review-link", "href")

            # 2. The queue, with a decided run and a waiting one.
            page.goto(f"{base}/reviews", wait_until="networkidle")
            page.wait_for_timeout(300)
            page.screenshot(path=str(DOCS / "review-queue.png"))

            # 3. The review that release created, still waiting for a person.
            page.goto(urljoin(base, review_url), wait_until="networkidle")
            page.wait_for_timeout(300)
            page.screenshot(path=str(DOCS / "review-page.png"))

            browser.close()

        for name in ("demo.png", "review-queue.png", "review-page.png"):
            size = (DOCS / name).stat().st_size
            print(f"  wrote docs/{name}  ({size // 1024} KB)")
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
