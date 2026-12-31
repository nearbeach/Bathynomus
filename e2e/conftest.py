import os
import secrets

import pytest
from django.core.cache import cache

from Bathynomus.tests.base import BathynomusData

# Playwright runs inside an event loop, which Django would otherwise refuse to use the database from
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"


class _SetUp:
    def setUp(self):
        """The end of the setUp chain, as there is no TestCase here"""


class Data(BathynomusData, _SetUp):
    """The same two products as the other tests - the user only has access to "ours" """

    def __init__(self):
        self.setUp()
        self.password = secrets.token_urlsafe()
        self.user.set_password(self.password)
        self.user.save()

    def set_level(self, level):
        self.permission_set.product = level
        self.permission_set.save()


@pytest.fixture
def data(transactional_db):
    cache.clear()  # The failed logins are counted in the cache
    return Data()


@pytest.fixture
def site(page, live_server, data):
    """The browser on the login page. Fails the test if the page has an error"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    page.goto(live_server.url)
    yield page
    assert errors == []


@pytest.fixture
def log_in(site, data):
    def _log_in(password=None):
        site.get_by_role("textbox", name="Username").fill("tester")
        site.get_by_role("textbox", name="Password").fill(password or data.password)
        site.get_by_role("button", name="Log in").click()

    return _log_in
