import secrets

import pytest
from playwright.sync_api import expect


@pytest.mark.parametrize("width", [375, 1280])
def test_change_password(site, log_in, data, check_accessibility, width):
    site.set_viewport_size({"width": width, "height": 800})
    log_in()
    site.get_by_role("link", name="Account").click()
    expect(site.get_by_role("heading", name="Your account")).to_be_visible()
    check_accessibility()

    def change(current, new):
        site.get_by_role("textbox", name="Current password").fill(current)
        site.get_by_role("textbox", name="New password", exact=True).fill(new)
        site.get_by_role("textbox", name="Repeat new password").fill(new)
        site.get_by_role("button", name="Change password").click()

    new_password = secrets.token_urlsafe()
    change("wrong", new_password)
    expect(site.get_by_text("This is not your current password.")).to_be_visible()
    expect(site.get_by_role("textbox", name="Current password")).to_be_focused()
    change(data.password, "short")
    expect(site.get_by_text("This password is too short.")).to_be_visible()
    check_accessibility()

    change(data.password, new_password)
    expect(site.get_by_role("status").filter(has_text="Password changed.")).to_be_visible()

    # Still logged in here, and the next login needs the new password
    site.get_by_role("link", name="Products").click()
    expect(site.get_by_role("listitem")).to_have_count(1)
    site.get_by_role("button", name="Log out").click()
    log_in()
    expect(site.get_by_text("Incorrect username or password.")).to_be_visible()
    log_in(new_password)
    expect(site.get_by_role("heading", name="Products")).to_be_visible()
