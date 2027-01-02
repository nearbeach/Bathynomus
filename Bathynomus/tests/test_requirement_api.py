import uuid

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from Bathynomus.models.requirement.requirement import Requirement, RequirementTestCase
from Bathynomus.models.test_case.test_case_result import TestCaseResult
from Bathynomus.models.test_case.test_case_version import TestCaseVersion
from Bathynomus.models.test_case.test_case import TestCase as TestCaseModel
from Bathynomus.models.test_run.test_run import TestRun
from Bathynomus.tests.base import BathynomusData
from Bathynomus.utils.enums.status_enum import TestRunStatus


class RequirementApiTests(BathynomusData, TestCase):
    client_class = APIClient

    def setUp(self):
        super().setUp()
        self.set_level(4)
        self.client.force_login(self.user)
        self.product = self.ours["product"]
        self.requirement = self.ours["requirement"]
        self.test_case = self.ours["test_case"]
        self.list_url = f"/api/v1/product/{self.product.pk}/requirement/"
        self.url = f"{self.list_url}{self.requirement.pk}/"

    def set_level(self, level, **fields):
        for field, value in {"requirement": level, **fields}.items():
            setattr(self.permission_set, field, value)
        self.permission_set.save()

    def cover(self, *test_cases, url=None):
        return self.client.patch(
            url or self.url, {"test_cases": [str(getattr(case, "pk", case)) for case in test_cases]}, format="json",
        )

    def add_test_case(self, title):
        test_case = self.create(TestCaseModel, product=self.product, folder=self.ours["folder"])
        version = self.create(TestCaseVersion, test_case=test_case, version_number=1, title=title)
        test_case.current_version = version
        test_case.save()
        return test_case

    def record(self, test_case, status, minutes_ago=0, test_run=None):
        """Give the test case a finished result in a test run"""
        return self.create(
            TestCaseResult,
            test_run=test_run or self.ours["test_run"],
            test_case_version=test_case.current_version,
            status=status,
            executed_by=self.user,
            executed_at=timezone.now() - timezone.timedelta(minutes=minutes_ago),
        )

    def test_create_with_coverage(self):
        response = self.client.post(self.list_url, {
            "title": "Log in", "description": "With a password", "priority": 1, "status": 2,
            "test_cases": [str(self.test_case.pk)],
        }, format="json")
        self.assertEqual(response.status_code, 201)
        data = response.data
        self.assertEqual(
            (data["title"], data["description"], data["priority"], data["status"], data["created_by"]),
            ("Log in", "With a password", 1, 2, "tester"),
        )
        self.assertEqual((data["product_title"], data["user_level"]), ("ours", 4))
        [covered] = data["test_cases"]
        self.assertEqual((covered["id"], covered["title"], covered["last_result"]), (self.test_case.pk, "ours", None))
        self.assertEqual((data["coverage"]["total"], data["coverage"]["counts"][0]), (1, 1))

    def test_defaults(self):
        response = self.client.post(self.list_url, {"title": "Minimal"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual((response.data["priority"], response.data["status"], response.data["test_cases"]), (2, 0, []))
        self.assertEqual(response.data["coverage"]["total"], 0)

    def test_invalid_details(self):
        for body in ({}, {"title": ""}, {"title": "x" * 256}, {"title": "a", "status": 9}, {"title": "a", "priority": 7}):
            with self.subTest(body=body):
                self.assertEqual(self.client.post(self.list_url, body, format="json").status_code, 400)

    def test_list(self):
        self.create(Requirement, product=self.product, title="Another", status=2)
        self.create(Requirement, product=self.product, title="Deleted", is_deleted=True)
        self.create(Requirement, product=self.theirs["product"], title="Theirs")

        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["title"] for row in response.data["results"]], ["Another", "ours"])
        self.assertEqual((response.data["product"]["title"], response.data["user_level"]), ("ours", 4))

        for query, titles in (("?search=ANOTH", ["Another"]), ("?status=2", ["Another"]), ("?status=0", ["ours"])):
            with self.subTest(query=query):
                response = self.client.get(self.list_url + query)
                self.assertEqual([row["title"] for row in response.data["results"]], titles)
        self.assertEqual(self.client.get(self.list_url + "?status=9").status_code, 400)

    def test_coverage_uses_the_last_result_of_each_test_case(self):
        second = self.add_test_case("second")
        third = self.add_test_case("third")
        self.assertEqual(self.cover(self.test_case, second, third).status_code, 200)

        self.record(self.test_case, TestRunStatus.FAILED, minutes_ago=10)
        self.record(self.test_case, TestRunStatus.PASSED, minutes_ago=5)
        self.record(second, TestRunStatus.FAILED)
        # Not finished yet, so it does not count
        self.create(TestCaseResult, test_run=self.ours["test_run"], test_case_version=third.current_version, status=1)

        response = self.client.get(self.url)
        self.assertEqual(
            [(row["title"], row["last_result"] and row["last_result"]["status"]) for row in response.data["test_cases"]],
            [("ours", 2), ("second", 3), ("third", None)],
        )
        self.assertEqual(response.data["test_cases"][0]["last_result"]["test_run"]["title"], "ours")
        coverage = response.data["coverage"]
        self.assertEqual((coverage["total"], coverage["finished"], coverage["pass_rate"]), (3, 2, 50))

        listed = self.client.get(self.list_url).data["results"][0]["coverage"]
        self.assertEqual(listed, coverage)

    def test_results_of_deleted_or_unreadable_test_runs_do_not_count(self):
        self.cover(self.test_case)
        deleted_run = self.create(TestRun, product=self.product, title="deleted", is_deleted=True)
        self.record(self.test_case, TestRunStatus.FAILED, test_run=deleted_run)
        # A test run in a product the user has no access to
        self.record(self.test_case, TestRunStatus.BLOCKED, test_run=self.theirs["test_run"])
        self.assertIsNone(self.client.get(self.url).data["test_cases"][0]["last_result"])

        self.set_level(4, test_run=0)
        self.record(self.test_case, TestRunStatus.PASSED)
        self.assertIsNone(self.client.get(self.url).data["test_cases"][0]["last_result"])

    def test_change_coverage(self):
        second = self.add_test_case("second")
        self.cover(self.test_case, second)
        response = self.cover(second)
        self.assertEqual([row["title"] for row in response.data["test_cases"]], ["second"])
        # Removed links are kept as deleted, and a test case can be added again
        self.assertEqual(RequirementTestCase.objects.filter(is_deleted=True).count(), 1)
        response = self.cover(self.test_case, second)
        self.assertEqual(len(response.data["test_cases"]), 2)

        # Leaving the test cases out keeps them
        response = self.client.patch(self.url, {"title": "renamed"}, format="json")
        self.assertEqual((response.data["title"], len(response.data["test_cases"])), ("renamed", 2))

    def test_deleted_test_cases_are_not_shown(self):
        self.cover(self.test_case)
        self.test_case.is_deleted = True
        self.test_case.save()
        response = self.client.get(self.url)
        self.assertEqual((response.data["test_cases"], response.data["coverage"]["total"]), ([], 0))

    def test_only_test_cases_of_the_same_product_the_user_can_read(self):
        deleted = self.add_test_case("deleted")
        deleted.is_deleted = True
        deleted.save()
        for test_case in (self.theirs["test_case"], deleted, uuid.uuid4()):
            with self.subTest(test_case=test_case):
                response = self.cover(test_case)
                self.assertEqual(response.status_code, 400)
                self.assertIn("test_cases", response.data)

        self.set_level(4, test_case=0)
        self.assertEqual(self.cover(self.test_case).status_code, 400)
        # Removing them needs no access to the test cases
        self.set_level(4, test_case=1)
        self.cover(self.test_case)
        self.set_level(4, test_case=0)
        self.assertEqual(self.cover().status_code, 200)

    def test_levels(self):
        for level, allowed in ((0, set()), (1, {"get"}), (2, {"get", "patch"}), (3, {"get", "patch", "post"})):
            self.set_level(level)
            with self.subTest(level=level):
                self.assertEqual(self.client.get(self.url).status_code == 200, "get" in allowed)
                self.assertEqual(self.client.get(self.list_url).status_code == 200, "get" in allowed)
                patch = self.client.patch(self.url, {"title": "new"}, format="json")
                self.assertEqual(patch.status_code == 200, "patch" in allowed)
                post = self.client.post(self.list_url, {"title": "new"}, format="json")
                self.assertEqual(post.status_code == 201, "post" in allowed)
                self.assertEqual(self.client.delete(self.url).status_code, 403)

    def test_delete(self):
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertTrue(Requirement.objects.get(pk=self.requirement.pk).is_deleted)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_other_products_are_refused(self):
        theirs = f"/api/v1/product/{self.theirs['product'].pk}/requirement/"
        self.assertEqual(self.client.get(theirs).status_code, 403)
        self.assertEqual(self.client.get(f"{theirs}{self.theirs['requirement'].pk}/").status_code, 403)
        # A requirement under the wrong product
        self.assertEqual(self.client.get(f"{self.list_url}{self.theirs['requirement'].pk}/").status_code, 404)

    def test_logged_out(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.list_url).status_code, 401)

