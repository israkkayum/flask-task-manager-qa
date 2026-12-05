"""Two accessibility checks and two viewport compatibility checks."""
import json
import re
import pytest
from playwright.sync_api import expect, sync_playwright


@pytest.mark.case("NF-01")
@pytest.mark.attribute("Accessibility")
def test_keyboard_create_complete_delete(page, title, evidence_dir):
    """R-ACCESS: Create, complete, and delete a task using keyboard actions without a focus trap."""
    observations = []
    page.keyboard.press("Tab")
    expect(page.locator(".navbar-brand")).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.locator("#task-title")).to_be_focused()
    observations.append("Tab order: brand -> title field")
    page.keyboard.type(title)
    page.keyboard.press("Tab")
    expect(page.locator("#new-task-form button")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator(".task-title")).to_have_text(title)
    page.keyboard.press("Tab")
    expect(page.get_by_role("checkbox", name=title)).to_be_focused()
    page.keyboard.press("Space")
    expect(page.locator(".task-item.completed")).to_have_count(1)
    # List rerender removes the old focused checkbox. Restart from the document.
    page.reload()
    for _ in range(6):
        page.keyboard.press("Tab")
    expect(page.get_by_role("button", name="Delete")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator(".task-item")).to_have_count(0)
    observations.append("Keyboard-only create, completion, and deletion succeeded. Dynamic list replacement requires renewed navigation.")
    (evidence_dir / "observations.json").write_text(json.dumps(observations, indent=2))


@pytest.mark.case("NF-02")
@pytest.mark.attribute("Accessibility")
@pytest.mark.defect("DEF-06")
def test_add_button_accessible_name(page, evidence_dir):
    """A-04: The Add submit button needs a meaningful name describing Add/Create, not a private-use icon glyph."""
    button = page.locator("#new-task-form button")
    (evidence_dir / "accessibility-tree.txt").write_text(button.aria_snapshot())
    expect(button).to_have_accessible_name(re.compile(r"\b(add|create)\b", re.IGNORECASE))


def compatibility_workflow(engine, live_server, title, evidence_dir, viewport):
    with sync_playwright() as pw:
        try:
            browser = getattr(pw, engine).launch(headless=True)
        except Exception as error:
            pytest.skip(f"Browser infrastructure unavailable: {error}")
        context = browser.new_context(viewport=viewport)
        context.tracing.start(screenshots=True, snapshots=True, sources=True)
        page = context.new_page()
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        try:
            page.goto(live_server["url"])
            page.locator("#task-title").fill(title)
            page.locator("#new-task-form button").click()
            expect(page.locator(".task-title")).to_have_text(title)
            page.get_by_role("checkbox", name=title).check()
            expect(page.locator(".task-item.completed")).to_have_count(1)
            page.reload()
            expect(page.get_by_role("checkbox", name=title)).to_be_checked()
            overflow = page.evaluate("document.documentElement.scrollWidth > innerWidth")
            (evidence_dir / "observations.json").write_text(json.dumps({"engine": engine, "version": browser.version, "viewport": viewport, "page_errors": errors, "workflow": "Create -> complete -> reload", "horizontal_overflow": overflow}, indent=2))
            assert not overflow, "Horizontal overflow"
            assert errors == []
        finally:
            page.screenshot(path=str(evidence_dir / "browser.png"), full_page=True)
            context.tracing.stop(path=str(evidence_dir / "trace.zip"))
            context.close()
            browser.close()


@pytest.mark.case("NF-03")
@pytest.mark.attribute("Compatibility")
def test_chromium_workflow(api, live_server, title, evidence_dir):
    """R-COMPAT: Chromium at 1280x800 supports create/complete/reload without page errors or horizontal overflow."""
    compatibility_workflow("chromium", live_server, title, evidence_dir, {"width": 1280, "height": 800})


@pytest.mark.case("NF-04")
@pytest.mark.attribute("Compatibility")
def test_mobile_viewport_workflow(api, live_server, title, evidence_dir):
    """R-COMPAT: Chromium at 390x844 supports the same create/complete/reload workflow without errors or overflow."""
    compatibility_workflow("chromium", live_server, title, evidence_dir, {"width": 390, "height": 844})
