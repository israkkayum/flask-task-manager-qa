"""Isolated data, HTTP evidence, browser traces, and test outcome recording."""
from datetime import datetime
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
import requests

from qa_support import ROOT, META, source_dir

OUTCOMES = []
COLLECTED = []
RUN_DIR = None


def pytest_configure(config):
    global RUN_DIR
    RUN_DIR = Path(os.environ.get("SQA_RUN_DIR", ROOT / "test-results" / "manual")).resolve()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    config._sqa_reports = {}
    browsers = ROOT.parent / ".work" / "browsers"
    if browsers.is_dir() and not os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(browsers)
    os.environ.setdefault("SE_CACHE_PATH", str(ROOT / ".runtime" / "selenium"))
    # Firefox on macOS needs a real, accessible profile parent; avoid /var aliases.
    browser_tmp = (ROOT / ".runtime" / "browser-tmp").resolve()
    browser_tmp.mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(browser_tmp)


def pytest_collection_modifyitems(items):
    for item in items:
        mark = item.get_closest_marker("case")
        if mark is None:
            raise pytest.UsageError(f"Missing stable test ID: {item.nodeid}")
        COLLECTED.append({"id": mark.args[0], "nodeid": item.nodeid, "suite": item.path.parent.name})


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    item.config._sqa_reports.setdefault(item.nodeid, []).append(report)
    setattr(item, "rep_" + report.when, report)


def pytest_runtest_logfinish(nodeid):
    # Final aggregation is done after teardown, including cleanup failures.
    pass


def pytest_sessionfinish(session, exitstatus):
    records = []
    for case in COLLECTED:
        reports = session.config._sqa_reports.get(case["nodeid"], [])
        call = next((r for r in reports if r.when == "call"), None)
        errors = [r for r in reports if r.failed and r.when != "call"]
        if errors or call is None or (call and call.skipped):
            status = "Blocked" if reports else "Not run"
        else:
            status = "Pass" if call.passed else "Fail"
        detail = "\n".join(str(r.longrepr) for r in reports if r.failed or r.skipped)
        records.append({**case, "status": status, "duration_seconds": round(sum(r.duration for r in reports), 4), "detail": detail})
    environment = {
        "timestamp_dhaka": datetime.now(ZoneInfo("Asia/Dhaka")).isoformat(),
        "os": platform.platform(), "python": sys.version, "application": META,
        "packages": {p: importlib.metadata.version(p) for p in ["Flask", "Werkzeug", "SQLAlchemy", "pytest", "selenium", "playwright", "requests", "pytest-cov"]},
        "pytest_exit_code": int(exitstatus),
    }
    (RUN_DIR / "outcomes.json").write_text(json.dumps({"environment": environment, "tests": records}, indent=2))


@pytest.fixture(scope="session")
def upstream(tmp_path_factory):
    """Only unit tests use these imports; services use mocked sessions."""
    original = Path.cwd()
    directory = tmp_path_factory.mktemp("unit-import")
    os.chdir(directory)
    sys.path.insert(0, str(source_dir()))
    import models
    import services
    import routes
    os.chdir(original)
    try:
        yield {"models": models, "services": services, "routes": routes}
    finally:
        import database
        database.engine.dispose()


@pytest.fixture(scope="session")
def live_server(tmp_path_factory):
    directory = tmp_path_factory.mktemp("server")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    logfile = (RUN_DIR / "server.log").open("w")
    env = {**os.environ, "SQA_APP_DIR": str(source_dir()), "PYTHONUNBUFFERED": "1"}
    process = subprocess.Popen([sys.executable, str(ROOT / "scripts/serve_application.py"), "--port", str(port), "--database-dir", str(directory)], env=env, stdout=logfile, stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(150):
            if process.poll() is not None:
                raise RuntimeError((RUN_DIR / "server.log").read_text())
            try:
                if requests.get(url + "/tasks", timeout=1).status_code == 200:
                    break
            except requests.RequestException:
                pass
            time.sleep(0.1)
        else:
            raise RuntimeError("Local application did not become ready")
        yield {"url": url, "database": directory / "tasks.db"}
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        logfile.close()


@pytest.fixture
def case_id(request):
    return request.node.get_closest_marker("case").args[0]


@pytest.fixture
def evidence_dir(case_id):
    path = RUN_DIR / "evidence" / case_id
    path.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture
def api(live_server, evidence_dir):
    """Log every request, response, and cleanup. No third-party requests."""
    class API:
        def __init__(self):
            self.events = []

        def request(self, method, path, **kwargs):
            response = requests.request(method, live_server["url"] + path, timeout=10, **kwargs)
            self.events.append({"method": method, "endpoint": path, "request": kwargs, "status": response.status_code, "headers": dict(response.headers), "response": response.text})
            (evidence_dir / "http.json").write_text(json.dumps(self.events, indent=2))
            return response

        def get(self, path, **kwargs): return self.request("GET", path, **kwargs)
        def post(self, path, **kwargs): return self.request("POST", path, **kwargs)
        def put(self, path, **kwargs): return self.request("PUT", path, **kwargs)
        def delete(self, path, **kwargs): return self.request("DELETE", path, **kwargs)

    client = API()
    # Every local test starts and finishes with an empty dedicated database.
    def cleanup():
        response = client.get("/tasks")
        response.raise_for_status()
        for task in response.json():
            deleted = client.delete(f"/tasks/{task['id']}")
            assert deleted.status_code == 204
        assert client.get("/tasks").json() == []
    cleanup()
    try:
        yield client
    finally:
        cleanup()


@pytest.fixture
def title(case_id):
    return f"SQA {case_id} {uuid4().hex[:8]}"


@pytest.fixture
def db_rows(live_server, evidence_dir):
    def read():
        with sqlite3.connect(live_server["database"]) as db:
            db.row_factory = sqlite3.Row
            rows = [dict(r) for r in db.execute("SELECT id, title, deadline, completed FROM tasks ORDER BY id")]
        (evidence_dir / "database.json").write_text(json.dumps(rows, indent=2))
        return rows
    return read


@pytest.fixture
def selenium_driver(api, live_server, evidence_dir):
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,1000")
    if os.environ.get("SQA_CHROME_BINARY"):
        options.binary_location = os.environ["SQA_CHROME_BINARY"]
    service = Service(executable_path=os.environ["SQA_CHROMEDRIVER"]) if os.environ.get("SQA_CHROMEDRIVER") else Service()
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(25)
    (evidence_dir / "browser.json").write_text(json.dumps(driver.capabilities, indent=2))
    try:
        driver.get(live_server["url"])
        yield driver
    finally:
        try:
            driver.save_screenshot(str(evidence_dir / "browser.png"))
            (evidence_dir / "page.html").write_text(driver.page_source)
        finally:
            driver.quit()


@pytest.fixture
def pw_browser(api, evidence_dir):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        (evidence_dir / "browser.json").write_text(json.dumps({"engine": "chromium", "version": browser.version, "viewport": {"width": 1440, "height": 1000}}, indent=2))
        try:
            yield browser
        finally:
            browser.close()


@pytest.fixture
def page(pw_browser, live_server, evidence_dir):
    context = pw_browser.new_context(viewport={"width": 1440, "height": 1000})
    context.tracing.start(screenshots=True, snapshots=True, sources=True)
    page = context.new_page()
    page.set_default_timeout(6000)
    console = []
    page.on("pageerror", lambda error: console.append(str(error)))
    try:
        page.goto(live_server["url"])
        yield page
    finally:
        try:
            page.screenshot(path=str(evidence_dir / "browser.png"), full_page=True)
            (evidence_dir / "page.html").write_text(page.content())
            (evidence_dir / "page-errors.json").write_text(json.dumps(console, indent=2))
            context.tracing.stop(path=str(evidence_dir / "trace.zip"))
        finally:
            context.close()
