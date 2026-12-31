import secrets

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from Bathynomus.tests.base import BathynomusData

URL = "/api/v1/session/"


# The real password hasher is slow on purpose
@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class SessionTests(BathynomusData, TestCase):
    def setUp(self):
        super().setUp()
        cache.clear()  # The failed logins are counted in the cache
        self.password = secrets.token_urlsafe()
        self.user.set_password(self.password)
        self.user.save()
        self.client = APIClient(enforce_csrf_checks=True)

    def get_token(self):
        """Open the login page the way a browser does, which sets the csrf cookie"""
        self.client.get("/login/")
        return self.client.cookies["csrftoken"].value

    def log_in(self, password=None, username="tester", **headers):
        headers = headers or {"X-CSRFToken": self.get_token()}
        return self.client.post(
            URL, {"username": username, "password": password or self.password}, format="json", headers=headers,
        )

    def test_log_in_and_out(self):
        self.assertEqual(self.client.get(URL).status_code, 401)
        self.assertEqual(self.log_in().status_code, 204)
        self.assertEqual(self.client.get(URL).data["username"], "tester")

        # Logging out needs the csrf token too, so another site can not do it
        self.assertEqual(self.client.delete(URL).status_code, 403)
        token = self.client.cookies["csrftoken"].value
        self.assertEqual(self.client.delete(URL, headers={"X-CSRFToken": token}).status_code, 204)
        self.assertEqual(self.client.get(URL).status_code, 401)

    def test_log_in_needs_the_csrf_token(self):
        self.assertEqual(self.log_in(Accept="application/json").status_code, 403)

    def test_wrong_details(self):
        wrong_password = self.log_in(password="wrong")
        unknown_user = self.log_in(username="nobody")
        self.assertEqual((wrong_password.status_code, unknown_user.status_code), (401, 401))
        self.assertEqual(wrong_password.data, unknown_user.data)

        self.user.is_active = False
        self.user.save()
        self.assertEqual(self.log_in().status_code, 401)

    def test_missing_details(self):
        response = self.client.post(URL, {}, format="json", headers={"X-CSRFToken": self.get_token()})
        self.assertEqual((response.status_code, set(response.data)), (400, {"username", "password"}))
        response = self.client.post(URL, ["x"], format="json", headers={"X-CSRFToken": self.get_token()})
        self.assertEqual(response.status_code, 400)

    def test_guessing_a_password_is_slowed_down(self):
        for attempt in range(10):
            self.log_in(password="wrong", username="Tester" if attempt % 2 else "tester")
        self.assertEqual(self.log_in().status_code, 429)
        self.assertEqual(self.log_in(username="owner").status_code, 401)

    def test_groups_the_user_can_create_products_for(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(URL).data["product_creation_groups"], [])

        self.permission_set.product = 3
        self.permission_set.save()
        self.assertEqual(
            self.client.get(URL).data["product_creation_groups"], [{"id": self.group.pk, "name": "ours"}],
        )

    def test_admin_url_is_only_for_staff(self):
        self.client.force_login(self.user)
        self.assertIsNone(self.client.get(URL).data["admin_url"])

        self.client.force_login(User.objects.create_user("staff", is_staff=True))
        self.assertEqual(self.client.get(URL).data["admin_url"], "/admin/")


# The real password hasher is slow on purpose. The rules are the ones of a new Django project
@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    AUTH_PASSWORD_VALIDATORS=[
        {"NAME": f"django.contrib.auth.password_validation.{name}"}
        for name in ("UserAttributeSimilarityValidator", "MinimumLengthValidator", "NumericPasswordValidator")
    ],
)
class PasswordTests(BathynomusData, TestCase):
    def setUp(self):
        super().setUp()
        cache.clear()  # The attempts are counted in the cache
        self.password, self.new_password = secrets.token_urlsafe(), secrets.token_urlsafe()
        self.user.set_password(self.password)
        self.user.save()
        self.client = APIClient()
        self.client.force_login(self.user)

    def change(self, client=None, **data):
        data = {"current_password": self.password, "new_password": self.new_password, **data}
        return (client or self.client).post(f"{URL}password/", data, format="json")

    def assert_password(self, password):
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(password))

    def test_change_password(self):
        elsewhere = APIClient()
        elsewhere.force_login(self.user)
        self.assertEqual(elsewhere.get(URL).status_code, 200)

        self.assertEqual(self.change().status_code, 204)
        self.assert_password(self.new_password)
        self.assertEqual(self.client.get(URL).status_code, 200)
        self.assertEqual(elsewhere.get(URL).status_code, 401)

    def test_spaces_are_part_of_the_password(self):
        password = f" {self.new_password} "
        self.assertEqual(self.change(new_password=password).status_code, 204)
        self.assert_password(password)

    def test_needs_the_current_password(self):
        for current in ("wrong", ""):
            with self.subTest(current=current):
                response = self.change(current_password=current)
                self.assertEqual((response.status_code, set(response.data)), (400, {"current_password"}))
        self.assert_password(self.password)

    def test_new_password_follows_the_rules_of_the_site(self):
        for new_password in ("short", "1234567890123", "tester123", ""):
            with self.subTest(new_password=new_password):
                response = self.change(new_password=new_password)
                self.assertEqual((response.status_code, set(response.data)), (400, {"new_password"}))
        self.assert_password(self.password)

    def test_needs_a_login_and_the_csrf_token(self):
        self.assertEqual(self.change(APIClient()).status_code, 401)

        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(self.change(client).status_code, 403)
        self.assert_password(self.password)

    def test_guessing_the_current_password_is_slowed_down(self):
        for _ in range(10):
            self.change(current_password="wrong")
        self.assertEqual(self.change().status_code, 429)
        self.assert_password(self.password)

        other = APIClient()
        other.force_login(self.owner)
        self.assertEqual(self.change(other).status_code, 400)


class PageTests(BathynomusData, TestCase):
    def test_application_needs_a_login(self):
        self.assertRedirects(self.client.get("/product/1"), "/login/?next=/product/1")

        self.client.force_login(self.user)
        for url in ("/", "/product/1"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn("csrftoken", response.cookies)

    def test_login_page(self):
        self.assertEqual(self.client.get("/login/").status_code, 200)
        self.client.force_login(self.user)
        self.assertRedirects(self.client.get("/login/"), "/")

    def test_unknown_api_urls_are_not_the_frontend(self):
        for url in ("/api/v1/unknown/", "/api/v2/product/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual((response.status_code, response.json()), (404, {"detail": "Not found."}))
