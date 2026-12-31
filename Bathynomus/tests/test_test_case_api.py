import uuid

from django.test import TestCase
from rest_framework.test import APIClient

from Bathynomus.models.test_case.folder import Folder
from Bathynomus.models.test_case.test_case import TestCase as TestCaseModel
from Bathynomus.models.test_case.test_case_step import TestCaseStep
from Bathynomus.models.test_case.test_case_version import TestCaseVersion
from Bathynomus.tests.base import BathynomusData

URL = "/api/v1/test_case/"


class TestCaseApiTests(BathynomusData, TestCase):
    client_class = APIClient

    def setUp(self):
        super().setUp()
        self.set_level(4)
        self.client.force_login(self.user)
        self.product = self.ours["product"]
        self.folder = self.ours["folder"]
        self.test_case = self.ours["test_case"]
        self.url = f"{URL}{self.test_case.pk}/"

    def set_level(self, level):
        self.permission_set.test_case = level
        self.permission_set.save()

    def post(self, **data):
        return self.client.post(URL, {"folder": self.folder.pk, "title": "new", **data}, format="json")

    def patch(self, **data):
        return self.client.patch(self.url, data, format="json")

    def titles(self, **params):
        response = self.client.get(URL, {"product": self.product.pk, **params})
        self.assertEqual(response.status_code, 200)
        return [test_case["title"] for test_case in response.data["results"]]

    def test_create(self):
        response = self.post(
            preconditions="logged in",
            priority=0,
            automation_status=0,
            steps=[{"action": "b"}, {"action": "a", "expected_result": "opens"}],
        )
        self.assertEqual(response.status_code, 201)

        response = self.client.get(f"{URL}{response.data['id']}/")
        self.assertEqual((response.data["product"], response.data["folder"]), (self.product.pk, self.folder.pk))
        version = response.data["current_version"]
        self.assertEqual(
            {key: version[key] for key in ("version_number", "title", "preconditions", "priority", "automation_status")},
            {"version_number": 1, "title": "new", "preconditions": "logged in", "priority": 0, "automation_status": 0},
        )
        self.assertEqual(version["created_by"], "tester")
        self.assertEqual(
            version["steps"],
            [{"action": "b", "expected_result": ""}, {"action": "a", "expected_result": "opens"}],
        )

    def test_create_needs_a_folder_the_user_has_access_to(self):
        for folder, expected in ((self.theirs["folder"].pk, 403), (uuid.uuid4(), 403), ("x", 400), (None, 400)):
            with self.subTest(folder=folder):
                self.assertEqual(self.post(folder=folder).status_code, expected)
        self.assertEqual(TestCaseModel.objects.count(), 2)

    def test_content_is_checked(self):
        for data in (
            {"title": ""}, {"title": " "}, {"title": "x" * 256}, {"priority": 5}, {"priority": None},
            {"automation_status": 2}, {"steps": [{"expected_result": "x"}]}, {"steps": [{"action": " "}]},
            {"steps": "x"}, {"steps": None},
        ):
            with self.subTest(data=data):
                self.assertEqual(self.post(**data).status_code, 400)
                self.assertEqual(self.patch(version_number=1, **data).status_code, 400)
        self.assertEqual(TestCaseVersion.objects.count(), 2)

    def test_editing_never_changes_an_earlier_version(self):
        """What milestone 3 is about"""
        first = self.client.get(self.url).data["current_version"]
        response = self.patch(
            version_number=1, title="changed", steps=[{"action": "close"}], change_note="a better title",
        )
        second = response.data["current_version"]
        self.assertEqual((second["version_number"], second["title"]), (2, "changed"))
        self.assertEqual(second["change_note"], "a better title")
        self.patch(version_number=2, steps=[])

        history_url = f"{self.url}test_case_version/"
        history = self.client.get(history_url).data["results"]
        self.assertEqual([version["version_number"] for version in history], [3, 2, 1])
        self.assertEqual(self.client.get(f"{history_url}{first['id']}/").data, first)
        self.assertEqual(self.client.get(f"{history_url}{second['id']}/").data, second)
        self.ours["test_case_result"].refresh_from_db()
        self.assertEqual(str(self.ours["test_case_result"].test_case_version_id), str(first["id"]))

    def test_versions_can_only_be_read(self):
        version_url = f"{self.url}test_case_version/{self.ours['test_case_version'].pk}/"
        for method in ("post", "put", "patch", "delete"):
            for url in (version_url, f"{self.url}test_case_version/"):
                with self.subTest(method=method, url=url):
                    self.assertEqual(getattr(self.client, method)(url, {}, format="json").status_code, 405)

    def test_what_is_left_out_stays_the_same(self):
        self.patch(version_number=1, preconditions="logged in", priority=1)
        version = self.patch(version_number=2, title="changed").data["current_version"]
        self.assertEqual((version["preconditions"], version["priority"]), ("logged in", 1))
        self.assertEqual(version["steps"], [{"action": "open", "expected_result": ""}])

    def test_saving_without_changes_does_not_create_a_version(self):
        for data in (
            {},
            {"version_number": 1, "change_note": "nothing"},
            {"version_number": 1, "title": " ours ", "preconditions": "", "priority": 2, "automation_status": 1},
            {"version_number": 1, "steps": [{"action": "open"}]},
        ):
            with self.subTest(data=data):
                response = self.patch(**data)
                self.assertEqual((response.status_code, response.data["current_version"]["version_number"]), (200, 1))

    def test_order_of_the_steps_is_a_change(self):
        self.patch(version_number=1, steps=[{"action": "a"}, {"action": "b"}])
        version = self.patch(version_number=2, steps=[{"action": "b"}, {"action": "a"}]).data["current_version"]
        self.assertEqual(version["version_number"], 3)
        self.assertEqual([step["action"] for step in version["steps"]], ["b", "a"])

    def test_changes_to_an_old_version_are_refused(self):
        self.patch(version_number=1, title="first")
        self.assertEqual(self.patch(version_number=1, title="second").status_code, 409)
        self.assertEqual(self.patch(title="second").status_code, 400)
        self.assertEqual(self.client.get(self.url).data["current_version"]["title"], "first")

    def test_a_refused_change_does_not_move_the_test_case_either(self):
        self.patch(version_number=1, title="first")
        other = self.create(Folder, product=self.product, folder_name="other")
        self.assertEqual(self.patch(version_number=1, title="second", folder=other.pk).status_code, 409)
        self.test_case.refresh_from_db()
        self.assertEqual(self.test_case.folder, self.folder)

    def test_moving_does_not_create_a_version(self):
        other = self.create(Folder, product=self.product, folder_name="other")
        response = self.patch(folder=other.pk)
        self.assertEqual((response.data["folder"], response.data["current_version"]["version_number"]), (other.pk, 1))

        deleted = self.create(Folder, product=self.product, folder_name="deleted", is_deleted=True)
        for folder in (self.theirs["folder"], deleted):
            with self.subTest(folder=folder.folder_name):
                self.assertEqual(self.patch(folder=folder.pk).status_code, 400)

    def test_list(self):
        other = self.create(Folder, product=self.product, folder_name="other")
        self.post(folder=other.pk, title="Log in")
        self.assertEqual(self.titles(), ["Log in", "ours"])
        self.assertEqual(self.titles(folder=other.pk), ["Log in"])
        self.assertEqual(self.titles(folder=self.theirs["folder"].pk), [])
        self.assertEqual(self.titles(search="LOG"), ["Log in"])

        self.patch(version_number=1, title="Renamed")
        self.assertEqual(self.titles(search="ours"), [])
        with self.assertNumQueries(6):  # session, user, highest level, product, level there, count
            self.client.get(URL, {"product": self.product.pk, "search": "nothing"})

    def test_list_needs_a_product_the_user_can_read(self):
        for params, expected in (
            ({"product": self.theirs["product"].pk}, 403), ({"product": uuid.uuid4()}, 403), ({}, 400),
            ({"product": self.product.pk, "folder": "x"}, 400),
        ):
            with self.subTest(params=params):
                self.assertEqual(self.client.get(URL, params).status_code, expected)

    def test_a_higher_level_in_another_product_does_not_count(self):
        self.give_access(self.theirs["product"], test_case=1)
        self.assertEqual(self.client.get(URL, {"product": self.theirs["product"].pk}).status_code, 200)
        self.assertEqual(self.post(folder=self.theirs["folder"].pk).status_code, 403)
        self.assertEqual(self.client.patch(f"{URL}{self.theirs['test_case'].pk}/", {}, format="json").status_code, 403)

    def test_levels(self):
        for level, get, patch, post, delete in (
            (0, 403, 403, 403, 403), (1, 200, 403, 403, 403), (2, 200, 200, 403, 403), (3, 200, 200, 201, 403),
            (4, 200, 200, 201, 204),
        ):
            self.set_level(level)
            with self.subTest(level=level):
                self.assertEqual(self.client.get(self.url).status_code, get)
                self.assertEqual(self.client.get(f"{self.url}test_case_version/").status_code, get)
                self.assertEqual(self.client.get(URL, {"product": self.product.pk}).status_code, get)
                self.assertEqual(self.patch().status_code, patch)
                self.assertEqual(self.post().status_code, post)
                self.assertEqual(self.client.delete(self.url).status_code, delete)

    def test_other_products_are_refused(self):
        url = f"{URL}{self.theirs['test_case'].pk}/"
        their_version = self.theirs["test_case_version"].pk
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.patch(url, {}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.assertEqual(self.client.get(f"{url}test_case_version/").status_code, 403)
        self.assertEqual(self.client.get(f"{url}test_case_version/{their_version}/").status_code, 403)
        self.assertEqual(self.client.get(f"{self.url}test_case_version/{their_version}/").status_code, 404)

    def test_delete(self):
        self.client.delete(self.url)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.titles(), [])
        self.assertEqual(TestCaseStep.objects.filter(version__test_case=self.test_case).count(), 1)
