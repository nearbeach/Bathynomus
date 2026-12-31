import uuid

from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from Bathynomus.models.test_case.folder import Folder
from Bathynomus.models.test_case.test_case import TestCase as TestCaseModel
from Bathynomus.models.test_case.test_case_result import TestCaseResult
from Bathynomus.models.test_run.test_run import TestRun
from Bathynomus.tests.base import BathynomusData
from Bathynomus.utils.api.get_summary import get_summary


class SummaryTests(SimpleTestCase):
    def test_figures(self):
        for counts, expected in (
            # Status: 0 not run, 1 in progress, 2 passed, 3 failed, 4 blocked, 5 skipped
            ({}, (0, 0, None, None)),
            ({0: 3}, (3, 0, 0, None)),
            ({0: 1, 1: 1}, (2, 0, 0, None)),
            ({0: 1, 2: 1}, (2, 1, 50, 100)),
            ({2: 2, 3: 1}, (3, 3, 100, 66.6)),
            ({2: 1, 3: 1, 4: 1, 5: 1}, (4, 4, 100, 25)),
            ({3: 2}, (2, 2, 100, 0)),
            ({2: 9999, 3: 1}, (10000, 10000, 100, 99.9)),
            ({0: 1, 2: 9999}, (10000, 9999, 99.9, 100)),
        ):
            with self.subTest(counts=counts):
                summary = get_summary(counts)
                self.assertEqual(
                    (summary["total"], summary["finished"], summary["progress"], summary["pass_rate"]), expected,
                )


class TestRunApiTests(BathynomusData, TestCase):
    client_class = APIClient

    def setUp(self):
        super().setUp()
        self.set_level(4)
        self.client.force_login(self.user)
        self.product = self.ours["product"]
        self.test_case = self.ours["test_case"]
        self.result = self.ours["test_case_result"]
        self.list_url = f"/api/v1/product/{self.product.pk}/test_run/"
        self.url = f"{self.list_url}{self.ours['test_run'].pk}/"
        self.result_url = f"{self.url}test_case_result/{self.result.pk}/"

    def set_level(self, level, **fields):
        for field, value in {"test_run": level, **fields}.items():
            setattr(self.permission_set, field, value)
        self.permission_set.save()

    def post(self, *test_cases, url=None, **data):
        body = {"title": "new", "test_cases": [str(getattr(case, "pk", case)) for case in test_cases], **data}
        return self.client.post(url or self.list_url, body, format="json")

    def record(self, url=None, **data):
        return self.client.patch(url or self.result_url, data, format="json")

    def edit_test_case(self, title, version_number=1):
        response = self.client.patch(
            f"/api/v1/test_case/{self.test_case.pk}/",
            {"title": title, "version_number": version_number, "steps": [{"action": "changed"}]},
            format="json",
        )
        self.assertEqual(response.status_code, 200)

    def test_create(self):
        self.edit_test_case("second")
        response = self.post(self.test_case, self.test_case, description="sprint 1")
        self.assertEqual(response.status_code, 201)
        self.assertEqual((response.data["title"], response.data["description"]), ("new", "sprint 1"))
        self.assertEqual((response.data["created_by"], response.data["product_title"]), ("tester", "ours"))

        # The current version, and only once
        [result] = response.data["results"]
        self.assertEqual((result["title"], result["version_number"], result["status"]), ("second", 2, 0))
        self.assertIsNone(result["executed_by"])
        self.assertIsNone(result["executed_at"])
        self.assertEqual(response.data["summary"]["total"], 1)

    def test_a_full_run_is_not_affected_by_later_edits(self):
        """What milestone 4 is about"""
        self.set_level(4, test_case=4)
        others = [
            self.client.post(
                "/api/v1/test_case/",
                {"folder": self.ours["folder"].pk, "title": title, "steps": [{"action": title}]},
                format="json",
            ).data["id"]
            for title in ("a", "b")
        ]
        run = self.post(self.test_case, *others).data
        url = f"{self.list_url}{run['id']}/"
        self.assertEqual([result["title"] for result in run["results"]], ["a", "b", "ours"])

        for result, status in zip(run["results"], (2, 3, 2)):
            self.assertEqual(
                self.record(f"{url}test_case_result/{result['id']}/", status=status, notes="done").status_code, 200,
            )
        finished = self.client.get(url).data
        self.assertEqual((finished["summary"]["progress"], finished["summary"]["pass_rate"]), (100, 66.6))
        result_url = f"{url}test_case_result/{run['results'][2]['id']}/"
        before = self.client.get(result_url).data

        self.edit_test_case("changed")
        self.client.delete(f"/api/v1/test_case/{self.test_case.pk}/")
        self.assertEqual(self.client.get(url).data, finished)
        self.assertEqual(self.client.get(result_url).data, before)
        self.assertEqual(before["test_case_version"]["steps"], [{"action": "open", "expected_result": ""}])

    def test_create_can_use_every_product_the_user_can_read(self):
        theirs = self.theirs["test_case"]
        self.assertEqual(self.post(self.test_case, theirs).status_code, 400)

        self.give_access(self.theirs["product"], test_run=4)
        self.assertEqual(self.post(self.test_case, theirs).status_code, 400)

        self.give_access(self.theirs["product"], test_case=1)
        self.assertEqual(len(self.post(self.test_case, theirs).data["results"]), 2)

    def test_create_is_checked(self):
        for test_cases, data in (
            ((), {}), ((uuid.uuid4(),), {}), (("x",), {}), ((self.test_case,), {"title": " "}),
            ((self.test_case,), {"title": "x" * 256}), ((self.test_case,), {"test_cases": None}),
        ):
            with self.subTest(test_cases=test_cases, data=data):
                self.assertEqual(self.post(*test_cases, **data).status_code, 400)

        for model, pk in ((TestCaseModel, self.test_case.pk), (Folder, self.ours["folder"].pk)):
            with self.subTest(deleted=model):
                model.objects.filter(pk=pk).update(is_deleted=True)
                self.assertEqual(self.post(self.test_case).status_code, 400)
                model.objects.filter(pk=pk).update(is_deleted=False)
        self.assertEqual(TestRun.objects.count(), 2)

    def test_create_needs_to_read_test_cases(self):
        self.set_level(4, test_case=0)
        self.assertEqual(self.post(self.test_case).status_code, 400)

    def test_list(self):
        self.record(status=2)
        new = self.post(self.test_case).data["id"]
        response = self.client.get(self.list_url)
        self.assertEqual([run["id"] for run in response.data["results"]], [new, str(self.ours["test_run"].pk)])
        self.assertEqual([run["summary"]["progress"] for run in response.data["results"]], [0, 100])
        self.assertEqual((response.data["count"], response.data["user_level"]), (2, 4))
        self.assertEqual(response.data["product"], {"id": self.product.pk, "title": "ours"})

        TestCaseResult.objects.update(is_deleted=True)
        self.assertEqual([run["summary"]["total"] for run in self.client.get(self.list_url).data["results"]], [0, 0])
        TestRun.objects.filter(pk=new).update(is_deleted=True)
        self.assertEqual(self.client.get(self.list_url).data["count"], 1)

    def test_the_list_does_not_get_slower_with_more_runs(self):
        self.post(self.test_case)
        with self.assertNumQueries(7):
            self.client.get(self.list_url)
        for _ in range(3):
            self.post(self.test_case)
        with self.assertNumQueries(7):
            self.client.get(self.list_url)

    def test_record_a_result(self):
        response = self.record(status=3, notes="It crashed")
        self.assertEqual((response.data["status"], response.data["notes"]), (3, "It crashed"))
        self.assertEqual(response.data["executed_by"], "tester")
        self.assertIsNotNone(response.data["executed_at"])

        # Starting over
        for status in (1, 0):
            with self.subTest(status=status):
                self.record(status=2)
                response = self.record(status=status)
                self.assertEqual((response.data["executed_by"], response.data["executed_at"]), (None, None))
                self.assertEqual(response.data["notes"], "It crashed")

    def test_only_a_new_status_changes_who_ran_it(self):
        TestCaseResult.objects.filter(pk=self.result.pk).update(status=2, executed_by=self.owner)
        self.assertEqual(self.record(notes="typo").data["executed_by"], "owner")
        self.assertEqual(self.record(status=2, notes="typo").data["executed_by"], "owner")
        self.assertEqual(self.record(status=3).data["executed_by"], "tester")

    def test_only_status_and_notes_can_be_changed(self):
        other = self.theirs["test_case_version"].pk
        self.record(test_run=self.theirs["test_run"].pk, test_case_version=other, executed_by=self.owner.pk)
        self.result.refresh_from_db()
        self.assertEqual(self.result.test_run, self.ours["test_run"])
        self.assertEqual(self.result.test_case_version, self.ours["test_case_version"])
        self.assertIsNone(self.result.executed_by)
        for data in ({"status": 6}, {"status": -1}, {"status": None}, {"status": "x"}, {"notes": None}):
            with self.subTest(data=data):
                self.assertEqual(self.record(**data).status_code, 400)

    def test_levels(self):
        for level, get, record, post, delete in (
            (0, 403, 403, 403, 403), (1, 200, 403, 403, 403), (2, 200, 200, 403, 403), (3, 200, 200, 201, 403),
            (4, 200, 200, 201, 204),
        ):
            self.set_level(level)
            with self.subTest(level=level):
                self.assertEqual(self.client.get(self.list_url).status_code, get)
                self.assertEqual(self.client.get(self.url).status_code, get)
                self.assertEqual(self.client.get(self.result_url).status_code, get)
                self.assertEqual(self.record(status=2).status_code, record)
                self.assertEqual(self.client.patch(self.url, {"title": "x"}, format="json").status_code, record)
                self.assertEqual(self.post(self.test_case).status_code, post)
                self.assertEqual(self.client.delete(self.url).status_code, delete)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.get(self.result_url).status_code, 404)

    def test_notes_permission(self):
        self.set_level(1)
        self.assertFalse(self.client.get(self.result_url).data["can_write_notes"])
        self.assertEqual(self.record(notes="hello").status_code, 403)
        self.set_level(1, test_run_note=1)
        self.assertTrue(self.client.get(self.result_url).data["can_write_notes"])
        self.assertEqual(self.record(notes="hello").data["notes"], "hello")
        self.assertEqual(self.record(notes="bye", status=2).status_code, 403)
        self.result.refresh_from_db()
        self.assertEqual((self.result.notes, self.result.status), ("hello", 0))
        self.assertEqual(self.client.patch(self.url, {"title": "x"}, format="json").status_code, 403)

    def test_other_products_are_refused(self):
        their_product, their_run = self.theirs["product"].pk, self.theirs["test_run"].pk
        their_result = self.theirs["test_case_result"].pk
        their_list = f"/api/v1/product/{their_product}/test_run/"
        for url, expected in (
            (their_list, 403),
            (f"{their_list}{their_run}/", 403),
            (f"{their_list}{their_run}/test_case_result/{their_result}/", 403),
            (f"{self.list_url}{their_run}/", 404),
            (f"{self.url}test_case_result/{their_result}/", 404),
            (f"{self.list_url}{their_run}/test_case_result/{their_result}/", 404),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, expected)
        self.assertEqual(self.post(self.test_case, url=their_list).status_code, 403)

    def test_a_higher_level_in_another_product_does_not_count(self):
        self.give_access(self.theirs["product"], test_run=1)
        their_run = f"/api/v1/product/{self.theirs['product'].pk}/test_run/{self.theirs['test_run'].pk}/"
        self.assertEqual(self.client.get(their_run).data["user_level"], 1)
        result = f"{their_run}test_case_result/{self.theirs['test_case_result'].pk}/"
        self.assertEqual(self.record(result, status=2).status_code, 403)
