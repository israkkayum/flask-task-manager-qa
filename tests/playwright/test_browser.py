"""Shared core scenarios enable a separately reported tool comparison."""
import pytest
from playwright.sync_api import expect


def create(page, title):
    page.locator("#task-title").fill(title)
    page.locator("#new-task-form button").click()
    expect(page.locator(".task-title")).to_have_text(title)


@pytest.mark.case("PW-01")
def test_create_and_reload(page, title):
    """R-LIFECYCLE: Create a task, reload, and verify the same visible title."""
    create(page, title)
    page.reload()
    expect(page.locator(".task-title")).to_have_text(title)


@pytest.mark.case("PW-02")
def test_required_input_blocks_blank(page, api):
    """R-VALIDATION: Native required validation blocks empty input and creates no record."""
    page.locator("#new-task-form button").click()
    assert page.locator("#task-title").evaluate("e => e.validity.valueMissing")
    expect(page.locator(".task-item")).to_have_count(0)
    assert api.get("/tasks").json() == []


@pytest.mark.case("PW-03")
def test_whitespace_title_is_ignored(page, api):
    """R-VALIDATION: Whitespace-only input is trimmed and never persisted."""
    page.locator("#task-title").fill("   ")
    page.locator("#new-task-form button").click()
    expect(page.locator(".task-item")).to_have_count(0)
    assert api.get("/tasks").json() == []


@pytest.mark.case("PW-04")
def test_edit_workflow_and_reload(page, title):
    """R-LIFECYCLE: Create -> edit prompt -> reload preserves the edited title."""
    create(page, title)
    page.once("dialog", lambda dialog: dialog.accept(title + " edited"))
    page.get_by_role("button", name="Edit").click()
    expect(page.locator(".task-title")).to_have_text(title + " edited")
    page.reload()
    expect(page.locator(".task-title")).to_have_text(title + " edited")


@pytest.mark.case("PW-05")
def test_complete_then_reopen(page, title):
    """R-COMPLETION: Create -> complete -> reopen updates checkbox and styling after reload."""
    create(page, title)
    page.get_by_role("checkbox", name=title).check()
    expect(page.locator(".task-item.completed")).to_have_count(1)
    page.get_by_role("checkbox", name=title).uncheck()
    expect(page.locator(".task-item.completed")).to_have_count(0)
    page.reload()
    expect(page.get_by_role("checkbox", name=title)).not_to_be_checked()


@pytest.mark.case("PW-06")
def test_delete_persists_after_reload(page, title):
    """R-LIFECYCLE: Create -> delete -> reload leaves no task row."""
    create(page, title)
    page.get_by_role("button", name="Delete").click()
    expect(page.locator(".task-item")).to_have_count(0)
    page.reload()
    expect(page.locator(".task-item")).to_have_count(0)


@pytest.mark.case("PW-07")
@pytest.mark.defect("DEF-05")
def test_documented_deadline_control_exists(page, evidence_dir):
    """R-DEADLINE-UI: README-promised deadline entry must be available in the new-task form."""
    controls = page.locator("#new-task-form input").evaluate_all("es => es.map(e => ({id:e.id,type:e.type,placeholder:e.placeholder}))")
    import json
    (evidence_dir / "controls.json").write_text(json.dumps(controls, indent=2))
    expect(page.locator('#new-task-form input[type="date"]')).to_have_count(1)
