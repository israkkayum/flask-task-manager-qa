"""HTTP contract tests against the actual locally running application."""
import pytest


def assert_task(response, status, title):
    assert response.status_code == status, response.text
    assert response.headers["Content-Type"].startswith("application/json")
    data = response.json()
    assert set(data) == {"id", "title", "deadline", "completed"}
    assert type(data["id"]) is int
    assert type(data["completed"]) is bool
    assert data["title"] == title
    return data


@pytest.mark.case("API-01")
def test_create_valid_task(api, title):
    """R-LIFECYCLE: POST /tasks creates a JSON task with status 201 and default values."""
    data = assert_task(api.post("/tasks", json={"title": title}), 201, title)
    assert data["completed"] is False and data["deadline"] is None


@pytest.mark.case("API-02")
def test_retrieve_existing_task(api, title):
    """R-LIFECYCLE: GET /tasks/<id> returns the exact previously created task with status 200."""
    created = api.post("/tasks", json={"title": title}).json()
    assert assert_task(api.get(f"/tasks/{created['id']}"), 200, title) == created


@pytest.mark.case("API-03")
def test_missing_title(api):
    """R-VALIDATION: POST /tasks without title returns 400 with explanatory feedback and stores nothing."""
    response = api.post("/tasks", json={"completed": False})
    assert response.status_code == 400
    assert "Missing field: title" in response.text
    assert api.get("/tasks").json() == []


@pytest.mark.case("API-04")
def test_malformed_json(api):
    """R-VALIDATION: POST /tasks with malformed JSON returns 400 and stores nothing."""
    response = api.post("/tasks", data='{"title":', headers={"Content-Type": "application/json"})
    assert response.status_code == 400
    assert api.get("/tasks").json() == []


@pytest.mark.case("API-05")
def test_leap_year_boundary(api, title):
    """R-DEADLINE: POST /tasks accepts the valid leap-day boundary 2028-02-29."""
    data = assert_task(api.post("/tasks", json={"title": title, "deadline": "2028-02-29"}), 201, title)
    assert data["deadline"] == "2028-02-29"


@pytest.mark.case("API-06")
def test_invalid_calendar_boundary(api, title):
    """R-DEADLINE: POST /tasks rejects impossible 2027-02-29 with 400 and leaves no task."""
    response = api.post("/tasks", json={"title": title, "deadline": "2027-02-29"})
    assert response.status_code == 400
    assert "YYYY-MM-DD" in response.text
    assert api.get("/tasks").json() == []


@pytest.mark.case("API-07")
def test_missing_resource(api):
    """R-LIFECYCLE: GET /tasks/<id> returns 404 for an absent resource."""
    assert api.get("/tasks/2147483647").status_code == 404


@pytest.mark.case("API-08")
def test_update_title_and_completion(api, title):
    """R-COMPLETION: PUT /tasks/<id> updates title/completion and later GET preserves both."""
    created = api.post("/tasks", json={"title": title}).json()
    path = f"/tasks/{created['id']}"
    updated = assert_task(api.put(path, json={"title": title + " revised", "completed": True}), 200, title + " revised")
    assert updated["completed"] is True
    assert api.get(path).json() == updated


@pytest.mark.case("API-09")
def test_delete_and_not_found(api, title):
    """R-LIFECYCLE: DELETE /tasks/<id> returns empty 204; subsequent GET returns 404."""
    task = api.post("/tasks", json={"title": title}).json()
    path = f"/tasks/{task['id']}"
    response = api.delete(path)
    assert response.status_code == 204 and response.content == b""
    assert api.get(path).status_code == 404


@pytest.mark.case("API-10")
@pytest.mark.defect("DEF-01")
def test_empty_title_rejected(api):
    """A-01: Required titles must be nonblank; an empty title should return 400 and create nothing."""
    response = api.post("/tasks", json={"title": ""})
    assert response.status_code == 400, f"Empty title accepted: {response.status_code} {response.text}"
    assert api.get("/tasks").json() == []


@pytest.mark.case("API-11")
@pytest.mark.defect("DEF-02")
def test_numeric_deadline_validation(api, title):
    """A-02: Wrong-type deadline is a client error (400), never an unhandled server error."""
    response = api.post("/tasks", json={"title": title, "deadline": 20261215})
    assert response.status_code == 400, f"Wrong-type deadline returned {response.status_code}: {response.text}"
    assert api.get("/tasks").json() == []


@pytest.mark.case("API-12")
@pytest.mark.defect("DEF-03")
def test_clear_optional_deadline(api, title):
    """A-03: Explicit null clears an optional deadline, while an omitted field preserves it."""
    created = api.post("/tasks", json={"title": title, "deadline": "2026-12-15"}).json()
    path = f"/tasks/{created['id']}"
    response = api.put(path, json={"deadline": None})
    assert response.status_code == 200
    assert response.json()["deadline"] is None, f"Deadline was not cleared: {response.text}"
    assert api.get(path).json()["deadline"] is None


@pytest.mark.case("API-13")
@pytest.mark.defect("DEF-04")
def test_non_object_update_payload(api, title):
    """A-02: PUT expects a JSON object; a JSON array should return 400 without a state change."""
    created = api.post("/tasks", json={"title": title}).json()
    path = f"/tasks/{created['id']}"
    response = api.put(path, json=["invalid"])
    assert response.status_code == 400, f"JSON array returned {response.status_code}: {response.text}"
    assert api.get(path).json() == created


@pytest.mark.case("API-14")
@pytest.mark.defect("DEF-01")
def test_null_title_rejected(api):
    """A-01: A null required title should return validation error 400 and store nothing."""
    response = api.post("/tasks", json={"title": None})
    assert response.status_code == 400, f"Null title returned {response.status_code}: {response.text}"
    assert api.get("/tasks").json() == []
