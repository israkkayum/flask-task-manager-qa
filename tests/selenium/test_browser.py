"""Six independent Selenium scenarios, including negative and multistep cases."""
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def wait(driver):
    return WebDriverWait(driver, 6)


def create(driver, title):
    driver.find_element(By.ID, "task-title").send_keys(title)
    driver.find_element(By.CSS_SELECTOR, "#new-task-form button").click()
    wait(driver).until(EC.text_to_be_present_in_element((By.CSS_SELECTOR, ".task-title"), title))


@pytest.mark.case("SEL-01")
def test_create_and_reload(selenium_driver, title):
    """R-LIFECYCLE: Create a task, reload, and verify the same visible title."""
    create(selenium_driver, title)
    selenium_driver.refresh()
    wait(selenium_driver).until(EC.text_to_be_present_in_element((By.CSS_SELECTOR, ".task-title"), title))
    assert len(selenium_driver.find_elements(By.CSS_SELECTOR, ".task-item")) == 1


@pytest.mark.case("SEL-02")
def test_required_input_blocks_blank(selenium_driver, api):
    """R-VALIDATION: Native required validation blocks an empty title and creates no record."""
    field = selenium_driver.find_element(By.ID, "task-title")
    selenium_driver.find_element(By.CSS_SELECTOR, "#new-task-form button").click()
    assert selenium_driver.execute_script("return arguments[0].validity.valueMissing", field)
    assert api.get("/tasks").json() == []


@pytest.mark.case("SEL-03")
def test_whitespace_title_is_ignored(selenium_driver, api):
    """R-VALIDATION: Whitespace-only input is trimmed and never persisted."""
    field = selenium_driver.find_element(By.ID, "task-title")
    field.send_keys("   ")
    selenium_driver.find_element(By.CSS_SELECTOR, "#new-task-form button").click()
    # Script execution is queued after the click event's synchronous trim/return.
    assert selenium_driver.execute_script("return document.querySelectorAll('.task-item').length") == 0
    assert api.get("/tasks").json() == []


@pytest.mark.case("SEL-04")
def test_edit_workflow_and_reload(selenium_driver, title):
    """R-LIFECYCLE: Create -> edit prompt -> reload preserves the edited title."""
    create(selenium_driver, title)
    selenium_driver.find_element(By.CSS_SELECTOR, ".btn-outline-secondary").click()
    alert = wait(selenium_driver).until(EC.alert_is_present())
    alert.send_keys(title + " edited")
    alert.accept()
    wait(selenium_driver).until(EC.text_to_be_present_in_element((By.CSS_SELECTOR, ".task-title"), title + " edited"))
    selenium_driver.refresh()
    wait(selenium_driver).until(EC.text_to_be_present_in_element((By.CSS_SELECTOR, ".task-title"), title + " edited"))


@pytest.mark.case("SEL-05")
def test_complete_then_reopen(selenium_driver, title):
    """R-COMPLETION: Create -> complete -> reopen updates checkbox and styling after reload."""
    create(selenium_driver, title)
    selenium_driver.find_element(By.CSS_SELECTOR, ".form-check-input").click()
    wait(selenium_driver).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".task-item.completed")) == 1)
    selenium_driver.find_element(By.CSS_SELECTOR, ".form-check-input").click()
    wait(selenium_driver).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".task-item.completed")) == 0)
    selenium_driver.refresh()
    checkbox = wait(selenium_driver).until(EC.presence_of_element_located((By.CSS_SELECTOR, ".form-check-input")))
    assert not checkbox.is_selected()


@pytest.mark.case("SEL-06")
def test_delete_persists_after_reload(selenium_driver, title):
    """R-LIFECYCLE: Create -> delete -> reload leaves no task row."""
    create(selenium_driver, title)
    selenium_driver.find_element(By.CSS_SELECTOR, ".btn-outline-danger").click()
    wait(selenium_driver).until(lambda d: not d.find_elements(By.CSS_SELECTOR, ".task-item"))
    selenium_driver.refresh()
    wait(selenium_driver).until(EC.presence_of_element_located((By.ID, "task-title")))
    assert not selenium_driver.find_elements(By.CSS_SELECTOR, ".task-item")
