"""Unit tests call real upstream functions. ORM dependencies are mocked."""
from datetime import date
from unittest.mock import MagicMock

import pytest
from werkzeug.exceptions import BadRequest


@pytest.mark.case("UT-01")
def test_parse_valid_deadline(upstream):
    """R-DEADLINE: A valid ISO date becomes the corresponding date value."""
    assert upstream["routes"].format_date("2026-12-15") == date(2026, 12, 15)


@pytest.mark.case("UT-02")
def test_parse_leap_day(upstream):
    """R-DEADLINE: Leap-year February 29 is accepted."""
    assert upstream["routes"].format_date("2028-02-29") == date(2028, 2, 29)


@pytest.mark.case("UT-03")
def test_reject_non_leap_day(upstream):
    """R-DEADLINE: February 29 in a non-leap year raises HTTP 400."""
    with pytest.raises(BadRequest, match="Invalid date format"):
        upstream["routes"].format_date("2027-02-29")


@pytest.mark.case("UT-04")
def test_optional_deadline(upstream):
    """R-DEADLINE: An omitted deadline remains None."""
    assert upstream["routes"].format_date(None) is None


@pytest.mark.case("UT-05")
def test_serialize_dated_completed_task(upstream):
    """R-DATA: Model serialization preserves ID, title, ISO date, and completion."""
    task = upstream["models"].Task(id=7, title="Review", deadline=date(2028, 2, 29), completed=True)
    assert task.to_dict() == {"id": 7, "title": "Review", "deadline": "2028-02-29", "completed": True}


@pytest.mark.case("UT-06")
def test_serialize_optional_date_and_unicode(upstream):
    """R-DATA: Serialization preserves Unicode and a null optional deadline."""
    task = upstream["models"].Task(id=8, title="পড়া", deadline=None, completed=False)
    assert task.to_dict() == {"id": 8, "title": "পড়া", "deadline": None, "completed": False}


@pytest.fixture
def session(upstream, monkeypatch):
    session = MagicMock()
    monkeypatch.setattr(upstream["services"], "SessionLocal", lambda: session)
    return session


@pytest.mark.case("UT-07")
def test_service_create_defaults_and_commit(upstream, session):
    """R-LIFECYCLE: Create adds, commits, refreshes, and closes the session."""
    task = upstream["services"].TaskService().create_task("Review")
    assert (task.title, task.deadline, task.completed) == ("Review", None, False)
    session.add.assert_called_once_with(task)
    session.commit.assert_called_once_with()
    session.refresh.assert_called_once_with(task)
    session.close.assert_called_once_with()


@pytest.mark.case("UT-08")
def test_service_get_missing_closes_session(upstream, session):
    """R-LIFECYCLE: Missing task raises TaskNotFoundError and closes the session."""
    session.get.return_value = None
    with pytest.raises(upstream["services"].TaskNotFoundError):
        upstream["services"].TaskService().get_task(999)
    session.close.assert_called_once_with()


@pytest.mark.case("UT-09")
def test_service_update_false_is_not_ignored(upstream, session):
    """R-COMPLETION: An explicit False reopens a completed task without changing its title."""
    task = upstream["models"].Task(id=1, title="Keep", deadline=date(2026, 12, 15), completed=True)
    session.get.return_value = task
    result = upstream["services"].TaskService().update_task(1, completed=False)
    assert result is task
    assert (task.title, task.deadline, task.completed) == ("Keep", date(2026, 12, 15), False)
    session.commit.assert_called_once_with()
    session.close.assert_called_once_with()


@pytest.mark.case("UT-10")
def test_service_update_missing_does_not_commit(upstream, session):
    """R-LIFECYCLE: Updating an absent task raises and does not commit."""
    session.get.return_value = None
    with pytest.raises(upstream["services"].TaskNotFoundError):
        upstream["services"].TaskService().update_task(999, title="New")
    session.commit.assert_not_called()
    session.close.assert_called_once_with()


@pytest.mark.case("UT-11")
def test_service_delete_commits(upstream, session):
    """R-LIFECYCLE: Delete removes the located object and commits exactly once."""
    task = upstream["models"].Task(id=1, title="Delete")
    session.get.return_value = task
    upstream["services"].TaskService().delete_task(1)
    session.delete.assert_called_once_with(task)
    session.commit.assert_called_once_with()
    session.close.assert_called_once_with()


@pytest.mark.case("UT-12")
def test_service_failure_still_closes_session(upstream, session):
    """R-DATA: A commit failure propagates and the service always closes its session."""
    session.commit.side_effect = RuntimeError("simulated storage failure")
    with pytest.raises(RuntimeError, match="simulated storage failure"):
        upstream["services"].TaskService().create_task("Review")
    session.close.assert_called_once_with()
