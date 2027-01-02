import re

from playwright.sync_api import expect


def test_the_api_documentation(site, log_in, live_server):
    # People who are not logged in log in first, and then come back to the documentation
    site.goto(f"{live_server.url}/api/v1/docs/")
    log_in()
    expect(site.get_by_role("heading", name=re.compile(r"^Bathynomus API"))).to_be_visible()
    expect(site.get_by_role("heading", name=re.compile(r"^Bugs"))).to_be_visible()

    # The page uses the session of the website, so trying an endpoint works straight away
    site.get_by_role("heading", name=re.compile(r"^Session")).click()
    site.get_by_role("button", name="GET /api/v1/session/ Who is logged in").click()
    site.get_by_role("button", name="Try it out").click()
    site.get_by_role("button", name="Execute").click()
    expect(site.locator(".live-responses-table").get_by_text('"username": "tester"')).to_be_visible()


def test_a_change_through_the_documentation(site, log_in, live_server, data):
    """Changes need the csrf token, which the page sends"""
    data.set_level(2)
    log_in()
    expect(site.get_by_role("link", name="ours", exact=True)).to_be_visible()
    site.goto(f"{live_server.url}/api/v1/docs/#/Products/product_partial_update")
    operation = site.locator("#operations-Products-product_partial_update")
    operation.get_by_role("button", name="Try it out").click()
    operation.get_by_placeholder("id").fill(str(data.ours["product"].pk))
    operation.locator("textarea.body-param__text").fill('{"title": "Renamed here"}')
    operation.get_by_role("button", name="Execute").click()
    expect(operation.locator(".live-responses-table").get_by_text('"title": "Renamed here"')).to_be_visible()
    data.ours["product"].refresh_from_db()
    assert data.ours["product"].title == "Renamed here"


def test_the_account_page_links_to_it(site, log_in):
    log_in()
    site.get_by_role("link", name="Account").click()
    site.get_by_role("link", name="Read the API documentation").click()
    expect(site.get_by_role("heading", name=re.compile(r"^Bathynomus API"))).to_be_visible()
