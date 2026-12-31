import re

import pytest
from playwright.sync_api import expect

from Bathynomus.models.test_case.test_case import TestCase
from Bathynomus.models.test_case.test_case_version import TestCaseVersion


@pytest.fixture
def test_cases(site, log_in, data, live_server):
    """The test cases of the product, for a user who can do everything"""
    data.set_level(4, "test_case")
    log_in()
    site.get_by_role("link", name="ours", exact=True).click()
    site.get_by_role("link", name="Test cases").click()
    expect(site.get_by_role("heading", name="Test cases")).to_be_visible()
    return site


def test_folders(test_cases):
    page = test_cases
    page.get_by_role("button", name="New folder").click()
    page.get_by_role("textbox", name="Folder name").fill("Login")
    page.get_by_role("button", name="Save folder").click()
    expect(page.get_by_role("link", name="Login", exact=True)).to_have_attribute("aria-current", "page")
    expect(page.get_by_text("There are no test cases here yet.")).to_be_visible()

    page.get_by_role("button", name="Edit folder").click()
    page.get_by_role("combobox", name="Inside").select_option("ours")
    page.get_by_role("button", name="Save folder").click()
    expect(page.get_by_role("link", name="ours / Login")).to_be_visible()

    page.on("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Delete folder").click()
    expect(page.get_by_role("link", name="ours / Login")).to_have_count(0)
    folders = page.get_by_role("region", name="Folders")
    expect(folders.get_by_role("link", name="ours", exact=True)).to_have_attribute("aria-current", "page")
    page.get_by_role("button", name="Delete folder").click()
    expect(page.get_by_role("alert").filter(has_text="Only an empty folder can be deleted.")).to_be_visible()


def test_create_edit_and_history(test_cases, live_server):
    page = test_cases
    page.get_by_role("link", name="New test case").click()
    page.get_by_role("textbox", name="Title").fill("Log in")
    page.get_by_role("combobox", name="Priority").select_option("High")
    page.get_by_role("textbox", name="Step 1: action").fill("Open the page")
    page.get_by_role("button", name="Add step").click()
    expect(page.get_by_role("textbox", name="Step 2: action")).to_be_focused()
    page.get_by_role("textbox", name="Step 2: action").fill("Fill in the form")
    page.get_by_role("textbox", name="Step 2: expected result").fill("The user is logged in")
    page.get_by_role("button", name="Create test case").click()

    expect(page.get_by_role("heading", name="Log in")).to_be_visible()
    expect(page.get_by_text("High", exact=True)).to_be_visible()

    page.get_by_role("button", name="Edit").click()
    page.get_by_role("button", name="Move step 2 up").press("Enter")
    expect(page.get_by_role("textbox", name="Step 1: action")).to_be_focused()
    expect(page.get_by_role("textbox", name="Step 1: action")).to_have_value("Fill in the form")
    page.get_by_role("textbox", name="Title").fill("Sign in")
    page.get_by_role("textbox", name="What did you change?").fill("Clearer title")
    page.get_by_role("button", name="Save changes").click()
    expect(page.get_by_role("status").filter(has_text="Saved as version 2.")).to_be_visible()
    expect(page.get_by_text("Clearer title")).to_be_visible()

    page.get_by_role("link", name="Version 1").click()
    expect(page.get_by_role("heading", name="Log in")).to_be_visible()
    expect(page.get_by_text("This is version 1. It can't be changed.")).to_be_visible()
    steps = page.get_by_role("listitem").all_inner_texts()
    assert "Open the page" in steps[0] and "Fill in the form" in steps[1]

    page.get_by_role("link", name="Go to the current version").click()
    expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
    versions = TestCaseVersion.objects.filter(test_case__current_version__title="Sign in").order_by("version_number")
    assert [version.title for version in versions] == ["Log in", "Sign in"]


def test_somebody_else_was_first(test_cases, data):
    page = test_cases
    page.get_by_role("cell", name="ours").get_by_role("link").click()
    page.get_by_role("button", name="Edit").click()

    test_case = TestCase.objects.get(pk=data.ours["test_case"].pk)
    test_case.current_version = data.create(TestCaseVersion, test_case=test_case, version_number=2, title="theirs now")
    test_case.save()

    page.get_by_role("textbox", name="Title").fill("mine")
    page.get_by_role("button", name="Save changes").click()
    expect(page.get_by_text("Somebody else has changed this test case")).to_be_visible()
    expect(page.get_by_role("textbox", name="Title")).to_have_value("mine")
    page.get_by_role("button", name="Load the latest version").click()
    expect(page.get_by_role("heading", name="theirs now")).to_be_visible()


def test_delete(test_cases):
    page = test_cases
    page.get_by_role("cell", name="ours").get_by_role("link").click()
    page.on("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Delete").click()
    expect(page).to_have_url(re.compile(r"/test_case\?folder="))
    expect(page.get_by_text("There are no test cases here yet.")).to_be_visible()


def test_read_only_user_and_other_products(site, log_in, data, live_server):
    data.set_level(1, "test_case")
    log_in()
    expect(site.get_by_role("heading", name="Products")).to_be_visible()

    site.goto(f"{live_server.url}/test_case/{data.ours['test_case'].pk}")
    expect(site.get_by_role("heading", name="ours")).to_be_visible()
    expect(site.get_by_role("button", name="Edit")).to_have_count(0)

    for path in (f"test_case/{data.theirs['test_case'].pk}", f"product/{data.theirs['product'].pk}/test_case"):
        site.goto(f"{live_server.url}/{path}")
        expect(site.get_by_role("heading", name="Page not found")).to_be_visible()


@pytest.mark.parametrize("width", [375, 1280])
def test_accessibility(test_cases, check_accessibility, width):
    page = test_cases
    page.set_viewport_size({"width": width, "height": 800})
    page.get_by_role("button", name="New folder").click()
    check_accessibility()
    page.get_by_role("button", name="Cancel").click()

    page.get_by_role("cell", name="ours").get_by_role("link").click()
    expect(page.get_by_role("heading", name="Version history")).to_be_visible()
    check_accessibility()
    page.get_by_role("button", name="Edit").click()
    page.get_by_role("button", name="Add step").click()
    check_accessibility()
