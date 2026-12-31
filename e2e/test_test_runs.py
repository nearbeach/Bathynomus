import csv
import re

import pytest
from playwright.sync_api import expect

from Bathynomus.models.test_case.test_case_result import TestCaseResult


@pytest.fixture
def test_runs(site, log_in, data, live_server):
    """The test runs of the product, for a user who can do everything"""
    data.set_level(4, "test_case")
    data.set_level(4, "test_run")
    log_in()
    site.get_by_role("link", name="ours", exact=True).click()
    site.get_by_role("link", name="Test runs").click()
    expect(site.get_by_role("heading", name="Test runs")).to_be_visible()
    return site


def add_test_case(page, title):
    page.get_by_role("link", name="Test cases").click()
    page.get_by_role("link", name="New test case").click()
    page.get_by_role("textbox", name="Title").fill(title)
    page.get_by_role("textbox", name="Step 1: action").fill(f"Do {title}")
    page.get_by_role("button", name="Create test case").click()
    expect(page.get_by_role("heading", name=title)).to_be_visible()


def test_a_full_run(test_runs):
    """What milestone 4 is about: complete a test run, and later edits do not affect it"""
    page = test_runs
    add_test_case(page, "aaa")
    page.get_by_role("link", name="Test runs").click()
    page.get_by_role("link", name="New test run").click()
    page.get_by_role("textbox", name="Title").fill("Sprint 1")
    page.get_by_role("checkbox", name="ours (2)").check()
    expect(page.get_by_text("2 selected")).to_be_visible()
    page.get_by_role("button", name="Create test run").click()
    expect(page.get_by_text("0 of 2 finished (0%)")).to_be_visible()

    page.get_by_role("link", name="Start testing").click()
    expect(page.get_by_role("heading", name="aaa")).to_be_visible()
    expect(page.get_by_text("Do aaa")).to_be_visible()
    page.get_by_role("radio", name="Passed").check()
    page.get_by_role("button", name="Save and next").click()

    expect(page.get_by_role("heading", name="ours")).to_be_visible()
    expect(page.get_by_role("main")).to_be_focused()
    assert page.evaluate("window.scrollY") == 0
    page.get_by_role("radio", name="Failed").check()
    page.get_by_role("textbox", name="Notes").fill("It crashed")
    page.get_by_role("button", name="Save and next").click()

    expect(page.get_by_text("2 of 2 finished (100%)")).to_be_visible()
    expect(page.get_by_text("50%", exact=True)).to_be_visible()
    expect(page.get_by_text("Every test case has a result.")).to_be_visible()
    run_url = page.url

    page.get_by_role("link", name="Test cases").click()
    page.get_by_role("cell", name="aaa").get_by_role("link").click()
    page.get_by_role("button", name="Edit").click()
    page.get_by_role("textbox", name="Title").fill("changed")
    page.get_by_role("textbox", name="Step 1: action").fill("Something else")
    page.get_by_role("button", name="Save changes").click()
    expect(page.get_by_text("Saved as version 2.")).to_be_visible()

    page.goto(run_url)
    page.get_by_role("cell", name="aaa").get_by_role("link").click()
    expect(page.get_by_text("Do aaa")).to_be_visible()
    expect(page.get_by_text(re.compile("Passed on .* by tester"))).to_be_visible()


def test_report(test_runs, data):
    page = test_runs
    result = data.ours["test_case_result"]
    TestCaseResult.objects.filter(pk=result.pk).update(status=3, notes="Crasht bij é", executed_by=data.user)
    page.get_by_role("link", name="ours", exact=True).click()
    page.get_by_role("link", name="Report").click()
    expect(page.get_by_role("heading", name="Report: ours")).to_be_visible()
    expect(page.get_by_text("1 of 1 finished (100%)")).to_be_visible()
    expect(page.get_by_text("0%", exact=True)).to_be_visible()
    expect(page.get_by_text("Crasht bij é")).to_be_visible()

    with page.expect_download() as download:
        page.get_by_role("link", name="Download as CSV").click()
    assert download.value.suggested_filename == "ours.csv"
    rows = list(csv.reader(open(download.value.path(), encoding="utf-8-sig", newline="")))
    assert rows[1] == ["ours", "1", "Normal", "Manual", "Failed", "Crasht bij é", "tester", ""]


def test_unsaved_result(test_runs, data):
    page = test_runs
    page.get_by_role("link", name="ours", exact=True).click()
    page.get_by_role("link", name="Start testing").click()
    page.get_by_role("textbox", name="Notes").fill("Not saved")

    questions = []
    page.once("dialog", lambda dialog: (questions.append(dialog.message), dialog.dismiss()))
    page.get_by_role("link", name="Back to ours").click()
    expect(page.get_by_role("textbox", name="Notes")).to_have_value("Not saved")
    assert questions == ["Your result is not saved yet. Leave without saving?"]

    page.get_by_role("button", name="Save", exact=True).click()
    expect(page.get_by_text("Saved.")).to_be_visible()
    page.get_by_role("link", name="Back to ours").click()
    expect(page.get_by_role("link", name="Start testing")).to_be_visible()
    assert TestCaseResult.objects.get(pk=data.ours["test_case_result"].pk).notes == "Not saved"


def test_edit_and_delete(test_runs):
    page = test_runs
    page.get_by_role("link", name="ours", exact=True).click()
    page.get_by_role("button", name="Edit details").click()
    page.get_by_role("textbox", name="Title").fill("Renamed")
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_role("heading", name="Renamed")).to_be_visible()

    page.on("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Delete").click()
    expect(page.get_by_text("There are no test runs yet.")).to_be_visible()


def test_read_only_user_and_other_products(site, log_in, data, live_server):
    data.set_level(1, "test_run")
    log_in()
    expect(site.get_by_role("heading", name="Products")).to_be_visible()

    def get_url(objects):
        return f"{live_server.url}/product/{objects['product'].pk}/test_run/{objects['test_run'].pk}"

    site.goto(get_url(data.ours))
    expect(site.get_by_role("heading", name="ours")).to_be_visible()
    expect(site.get_by_role("link", name="Start testing")).to_have_count(0)
    site.goto(get_url(data.theirs))
    expect(site.get_by_role("heading", name="Page not found")).to_be_visible()


@pytest.mark.parametrize("width", [375, 1280])
def test_accessibility(test_runs, check_accessibility, width):
    page = test_runs
    page.set_viewport_size({"width": width, "height": 800})
    check_accessibility()
    page.get_by_role("link", name="New test run").click()
    page.get_by_role("checkbox", name="ours (1)").check()
    check_accessibility()

    page.get_by_role("link", name="Test runs").click()
    page.get_by_role("link", name="ours", exact=True).click()
    expect(page.get_by_text("0 of 1 finished (0%)")).to_be_visible()
    check_accessibility()
    page.get_by_role("link", name="Report").click()
    expect(page.get_by_role("heading", name="Report: ours")).to_be_visible()
    check_accessibility()
    page.get_by_role("link", name="Back to ours").click()
    page.get_by_role("link", name="Start testing").click()
    page.get_by_role("radio", name="Blocked").check()
    check_accessibility()
