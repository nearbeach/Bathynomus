import pytest
from playwright.sync_api import expect


@pytest.fixture
def bugs(site, log_in, data):
    """The product, for a user who can do everything. It already has bug 1, called "ours" """
    for permission in ("bug", "requirement", "test_case", "test_run"):
        data.set_level(4, permission)
    log_in()
    site.get_by_role("link", name="ours", exact=True).click()
    expect(site.get_by_role("link", name="Bugs")).to_be_visible()
    return site


def test_report_a_bug_from_a_failed_result_and_fix_it(bugs, check_accessibility):
    page = bugs
    page.get_by_role("link", name="Test runs").click()
    page.get_by_role("link", name="ours", exact=True).click()
    page.get_by_role("link", name="Start testing").click()
    page.get_by_role("radio", name="Failed").check()
    page.get_by_role("textbox", name="Notes").fill("Error 500")
    page.get_by_role("button", name="Save", exact=True).click()
    expect(page.get_by_text("Saved.")).to_be_visible()

    page.get_by_role("link", name="Report a bug").click()
    expect(page.get_by_text("Found while testing ours:")).to_be_visible()
    expect(page.get_by_role("textbox", name="Steps to reproduce")).to_have_value("1. open")
    expect(page.get_by_role("textbox", name="Actual result")).to_have_value("Error 500")

    # The expected result is empty, as the step has none
    page.get_by_role("button", name="Report bug").click()
    expect(page.get_by_text("Some details need fixing before this can be saved.")).to_be_visible()
    expect(page.get_by_role("textbox", name="Title")).to_be_focused()
    check_accessibility()

    page.get_by_role("textbox", name="Title").fill("Checkout fails with 50 items")
    page.get_by_role("textbox", name="Expected result").fill("The order is placed")
    page.get_by_role("combobox", name="Environment").select_option(label="Staging")
    page.get_by_role("combobox", name="Severity").select_option(label="Critical")
    page.get_by_role("combobox", name="Assigned to").select_option(label="tester")
    page.get_by_role("button", name="Report bug").click()

    expect(page.get_by_role("heading", name="Bug 2: Checkout fails with 50 items")).to_be_visible()
    expect(page.get_by_role("row", name="ours").get_by_text("Failed")).to_be_visible()
    check_accessibility()

    # Resolving needs a resolution
    page.get_by_role("combobox", name="Status").select_option(label="Resolved")
    page.get_by_role("button", name="Save status").click()
    expect(page.get_by_text("Say why the bug is resolved.")).to_be_visible()
    page.get_by_role("combobox", name="Resolution").select_option(label="Fixed")
    page.get_by_role("textbox", name="Root cause").fill("A limit of 49 items")
    page.get_by_role("button", name="Save status").click()
    expect(page.get_by_text("Your changes are saved.")).to_be_visible()
    expect(page.get_by_text("Resolved on")).to_be_visible()
    check_accessibility()

    # The result and the list show it
    page.get_by_role("row", name="ours").get_by_role("link", name="ours").first.click()
    expect(page.get_by_role("link", name="Bug 2: Checkout fails with 50 items")).to_be_visible()
    page.get_by_role("link", name="Bugs").click()
    row = page.get_by_role("row", name="Checkout fails with 50 items")
    expect(row.get_by_text("Resolved")).to_be_visible()
    expect(row.get_by_role("cell", name="Critical")).to_be_visible()
    check_accessibility()

    page.get_by_role("combobox", name="Status").select_option(label="Open (not resolved)")
    page.get_by_role("button", name="Search").click()
    expect(page.get_by_role("row", name="Checkout fails with 50 items")).not_to_be_visible()
    expect(page.get_by_role("row", name="ours")).to_be_visible()
    assert "status=open" in page.url


def test_report_change_and_delete(bugs):
    page = bugs
    page.get_by_role("link", name="Bugs").click()
    page.get_by_role("link", name="Report a bug").click()
    page.get_by_role("textbox", name="Title").fill("Logo is blurry")
    page.get_by_role("textbox", name="Steps to reproduce").fill("Open the home page")
    page.get_by_role("textbox", name="Expected result").fill("A sharp logo")
    page.get_by_role("textbox", name="Actual result").fill("A blurry logo")
    page.get_by_role("combobox", name="Environment").select_option(label="Production")
    page.get_by_role("button", name="Report bug").click()
    expect(page.get_by_role("heading", name="Bug 2: Logo is blurry")).to_be_visible()
    expect(page.get_by_text("This bug is not linked to a test result.")).to_be_visible()

    page.get_by_role("button", name="Edit details").click()
    page.get_by_role("combobox", name="Severity").select_option(label="Trivial")
    page.get_by_role("checkbox", name="There is a workaround").check()
    page.get_by_role("textbox", name="Workaround").fill("Zoom out")
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_text("Your changes are saved.")).to_be_visible()
    expect(page.get_by_text("Zoom out")).to_be_visible()

    # A duplicate of bug 1
    page.get_by_role("combobox", name="Status").select_option(label="Closed")
    page.get_by_role("combobox", name="Resolution").select_option(label="Duplicate")
    page.get_by_role("textbox", name="Number of the original bug").fill("1")
    page.get_by_role("button", name="Save status").click()
    page.get_by_role("link", name="Bug 1: ours").click()
    expect(page.get_by_role("heading", name="Bug 1: ours")).to_be_visible()
    page.go_back()

    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Delete").click()
    expect(page.get_by_role("heading", name="Bugs")).to_be_visible()
    expect(page.get_by_role("row", name="Logo is blurry")).not_to_be_visible()


def test_fits_on_a_phone(bugs, check_accessibility):
    page = bugs
    page.set_viewport_size({"width": 375, "height": 800})
    page.get_by_role("link", name="Bugs").click()
    expect(page.get_by_role("heading", name="Bugs")).to_be_visible()
    check_accessibility()
    page.get_by_role("link", name="ours", exact=True).click()
    expect(page.get_by_role("heading", name="Bug 1: ours")).to_be_visible()
    check_accessibility()
    page.get_by_role("link", name="Bugs").click()
    page.get_by_role("link", name="Report a bug").click()
    expect(page.get_by_role("heading", name="Report a bug")).to_be_visible()
    check_accessibility()
