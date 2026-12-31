import re

import pytest
from playwright.sync_api import expect

from Bathynomus.models.product import Product


def test_log_in_and_out(site, log_in):
    expect(site).to_have_url(re.compile(r"/login/\?next=/$"))
    log_in(password="wrong")
    expect(site.get_by_role("alert").filter(has_text="Incorrect username or password.")).to_be_visible()

    log_in()
    expect(site.get_by_role("heading", name="Products")).to_be_visible()

    site.get_by_role("button", name="Log out").click()
    expect(site.get_by_role("heading", name="Log in to Bathynomus")).to_be_visible()
    site.go_back()
    expect(site.get_by_role("heading", name="Log in to Bathynomus")).to_be_visible()


def test_user_only_sees_the_products_of_their_groups(site, log_in, data, live_server):
    log_in()
    expect(site.get_by_role("link", name="ours", exact=True)).to_be_visible()
    expect(site.get_by_role("listitem")).to_have_count(1)
    expect(site.get_by_role("link", name="New product")).to_have_count(0)

    site.goto(f"{live_server.url}/product/{data.theirs['product'].pk}")
    expect(site.get_by_role("heading", name="Page not found")).to_be_visible()
    expect(site.get_by_text("theirs")).to_have_count(0)


def test_new_administrator_is_told_how_to_get_access(site, log_in, data, check_accessibility):
    data.membership.delete()
    data.user.is_staff = True
    data.user.save()
    log_in()
    expect(site.get_by_text("Under User Groups, choose your user")).to_be_visible()
    expect(site.get_by_text("Ask an administrator")).to_have_count(0)
    check_accessibility()

    site.get_by_role("link", name="Go to the administration pages").click()
    expect(site).to_have_url(re.compile(r"/admin/$"))


def test_log_in_goes_back_to_the_page_that_was_asked_for(site, log_in, data, live_server):
    site.goto(f"{live_server.url}/product/{data.ours['product'].pk}")
    log_in()
    expect(site.get_by_role("heading", name="ours")).to_be_visible()


def test_read_only_user_can_not_edit(site, log_in):
    log_in()
    site.get_by_role("link", name="ours", exact=True).click()
    expect(site.get_by_text("No description.")).to_be_visible()
    expect(site.get_by_role("button", name="Save changes")).to_have_count(0)


def test_create_edit_and_search(site, log_in, data):
    data.set_level(3)
    log_in()

    site.get_by_role("link", name="New product").click()
    site.get_by_role("button", name="Create product").click()
    expect(site.get_by_role("textbox", name="Title")).to_be_focused()

    site.get_by_role("textbox", name="Title").fill("Deep sea <b>isopod</b>")
    site.get_by_role("textbox", name="Description").fill("Lives on the sea floor")
    site.get_by_role("button", name="Create product").click()
    expect(site.get_by_role("heading", name="Deep sea <b>isopod</b>")).to_be_visible()

    site.get_by_role("textbox", name="Title").fill("Giant isopod")
    site.get_by_role("button", name="Save changes").click()
    expect(site.get_by_role("status").filter(has_text="Changes saved.")).to_be_visible()
    assert Product.objects.get(title="Giant isopod").description == "Lives on the sea floor"

    site.get_by_role("link", name="Products").click()
    expect(site.get_by_role("listitem")).to_have_count(2)
    site.get_by_role("searchbox", name="Search products").fill("giant")
    site.get_by_role("button", name="Search").click()
    expect(site.get_by_role("listitem")).to_have_count(1)
    site.go_back()
    expect(site.get_by_role("listitem")).to_have_count(2)


@pytest.mark.parametrize("width", [375, 1280])
def test_accessibility(site, log_in, data, check_accessibility, width):
    data.set_level(3)
    site.set_viewport_size({"width": width, "height": 800})
    check_accessibility()

    log_in()
    expect(site.get_by_role("listitem")).to_have_count(1)
    check_accessibility()

    site.get_by_role("link", name="New product").click()
    expect(site.get_by_role("button", name="Create product")).to_be_visible()
    check_accessibility()

    site.get_by_role("link", name="Products").click()
    site.get_by_role("link", name="ours", exact=True).click()
    expect(site.get_by_role("button", name="Save changes")).to_be_visible()
    check_accessibility()
