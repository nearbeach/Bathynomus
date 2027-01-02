import pytest
from playwright.sync_api import expect


@pytest.fixture
def requirements(site, log_in, data):
    """The requirements of the product, for a user who can do everything"""
    for permission in ("requirement", "test_case", "test_run"):
        data.set_level(4, permission)
    log_in()
    site.get_by_role("link", name="ours", exact=True).click()
    site.get_by_role("link", name="Requirements").click()
    expect(site.get_by_role("heading", name="Requirements")).to_be_visible()
    return site


def test_a_requirement_shows_how_its_test_cases_went(requirements, check_accessibility):
    page = requirements
    page.get_by_role("link", name="New requirement").click()
    page.get_by_role("textbox", name="Title").fill("Log in")
    page.get_by_role("combobox", name="Status").select_option(label="Approved")
    page.get_by_role("textbox", name="Description").fill("Users log in with a password")
    page.get_by_role("checkbox", name="ours", exact=True).check()
    check_accessibility()
    page.get_by_role("button", name="Create requirement").click()

    expect(page.get_by_role("heading", name="Log in")).to_be_visible()
    expect(page.get_by_text("0 of 1 finished (0%)")).to_be_visible()
    expect(page.get_by_role("row", name="ours").get_by_text("Not run")).to_be_visible()
    check_accessibility()

    # Record a result in the test run that already has the test case
    page.get_by_role("link", name="Test runs").click()
    page.get_by_role("link", name="ours", exact=True).click()
    page.get_by_role("link", name="Start testing").click()
    page.get_by_role("radio", name="Passed").check()
    page.get_by_role("button", name="Save", exact=True).click()
    expect(page.get_by_text("Saved.")).to_be_visible()

    page.get_by_role("link", name="Requirements").click()
    row = page.get_by_role("row", name="Log in")
    expect(row.get_by_role("cell", name="Approved")).to_be_visible()
    expect(row.get_by_text("1 of 1 finished (100%)")).to_be_visible()
    check_accessibility()

    row.get_by_role("link").click()
    expect(page.get_by_role("row", name="ours").get_by_text("Passed")).to_be_visible()
    page.get_by_role("row", name="ours").get_by_role("link", name="ours").nth(1).click()
    expect(page.get_by_role("radio", name="Passed")).to_be_checked()


def test_change_and_delete(requirements):
    page = requirements
    page.get_by_role("link", name="ours", exact=True).click()
    expect(page.get_by_text("No test cases cover this requirement yet.")).to_be_visible()

    page.get_by_role("button", name="Change test cases").click()
    page.get_by_role("checkbox", name="ours (1)").check()
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_text("Your changes are saved.")).to_be_visible()
    expect(page.get_by_role("row", name="ours")).to_be_visible()

    page.get_by_role("button", name="Edit details").click()
    page.get_by_role("textbox", name="Title").fill("Renamed")
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_role("heading", name="Renamed")).to_be_visible()

    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Delete").click()
    expect(page.get_by_role("heading", name="Requirements")).to_be_visible()
    expect(page.get_by_text("There are no requirements yet.")).to_be_visible()


def test_fits_on_a_phone(requirements, check_accessibility):
    page = requirements
    page.set_viewport_size({"width": 375, "height": 800})
    check_accessibility()
    page.get_by_role("link", name="ours", exact=True).click()
    expect(page.get_by_role("heading", name="ours")).to_be_visible()
    check_accessibility()
