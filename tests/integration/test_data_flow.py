"""Cross-layer assertions verify independent database or browser observations."""
import pytest
from playwright.sync_api import expect


@pytest.mark.case("INT-01")
def test_api_create_matches_sqlite(api, db_rows, title):
    """R-DATA: HTTP route -> service -> SQLite persists exact task fields, read via independent SQL."""
    created = api.post("/tasks", json={"title": title, "deadline": "2026-12-15"}).json()
    assert db_rows() == [{"id": created["id"], "title": title, "deadline": "2026-12-15", "completed": 0}]


@pytest.mark.case("INT-02")
def test_api_create_appears_in_browser(api, page, title):
    """R-DATA: API -> database -> UI displays a newly created task after refresh."""
    api.post("/tasks", json={"title": title}).raise_for_status()
    page.reload()
    expect(page.locator(".task-title")).to_have_text(title)
    expect(page.locator(".task-item input")).not_to_be_checked()


@pytest.mark.case("INT-03")
def test_rejected_date_leaves_database_unchanged(api, db_rows, title):
    """R-VALIDATION: Invalid API date is rejected before service persistence; existing SQL data is unchanged."""
    api.post("/tasks", json={"title": title}).raise_for_status()
    before = db_rows()
    rejected = api.post("/tasks", json={"title": "Invalid", "deadline": "2026-13-01"})
    assert rejected.status_code == 400
    assert db_rows() == before


@pytest.mark.case("INT-04")
def test_browser_create_complete_matches_sqlite(page, db_rows, title):
    """R-DATA: UI create -> completion -> backend -> independent SQL preserves title and completion."""
    page.locator("#task-title").fill(title)
    page.locator("#new-task-form button").click()
    row = page.locator(".task-item").filter(has_text=title)
    expect(row).to_have_count(1)
    with page.expect_response(lambda r: r.request.method == "PUT" and "/tasks/" in r.url) as changed:
        row.locator("input").check()
    assert changed.value.status == 200
    expect(page.locator(".task-item.completed")).to_have_count(1)
    rows = db_rows()
    assert len(rows) == 1 and rows[0]["title"] == title and rows[0]["completed"] == 1


@pytest.mark.case("INT-05")
def test_delete_propagates_to_sqlite_and_ui(api, page, db_rows, title):
    """R-DATA: API deletion propagates to independent SQLite and refreshed browser state."""
    created = api.post("/tasks", json={"title": title}).json()
    page.reload()
    expect(page.locator(".task-title")).to_have_text(title)
    assert api.delete(f"/tasks/{created['id']}").status_code == 204
    assert db_rows() == []
    page.reload()
    expect(page.locator(".task-item")).to_have_count(0)
