import uuid

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from Bathynomus.models.bug.bug import Bug, BugTestCaseResult
from Bathynomus.models.requirement.requirement import RequirementTestCase
from Bathynomus.models.test_case.test_case_result import TestCaseResult
from Bathynomus.models.test_run.test_run import TestRun
from Bathynomus.models.user import UserGroup
from Bathynomus.tests.base import BathynomusData
from Bathynomus.utils.enums.bug_enum import BugResolution, BugStatus

REPORT = {
    "title": "Checkout fails with 50 items", "steps_to_reproduce": "1. Add 50 items\n2. Check out",
    "expected_result": "The order is placed", "actual_result": "Error 500", "environment": 1,
}


class BugApiTests(BathynomusData, TestCase):
    client_class = APIClient

    def setUp(self):
        super().setUp()
        self.set_level(4)
        self.client.force_login(self.user)
        self.product = self.ours["product"]
        self.bug = self.ours["bug"]
        self.result = self.ours["test_case_result"]
        self.list_url = f"/api/v1/product/{self.product.pk}/bug/"
        self.url = f"{self.list_url}{self.bug.pk}/"

    def set_level(self, level, **fields):
        for field, value in {"bug": level, **fields}.items():
            setattr(self.permission_set, field, value)
        self.permission_set.save()

    def add_bug(self, number, **fields):
        return self.create(Bug, product=self.product, number=number, **{**REPORT, "title": f"Bug {number}", **fields})

    def patch(self, body, url=None):
        return self.client.patch(url or self.url, body, format="json")

    def test_create(self):
        response = self.client.post(self.list_url, {
            **REPORT, "severity": 0, "priority": 1, "bug_type": 4, "platform": "Firefox 140", "build_version": "1.2",
            "has_workaround": True, "workaround": "Buy 49", "target_release": "1.3",
            "test_case_results": [str(self.result.pk)],
        }, format="json")
        self.assertEqual(response.status_code, 201)
        data = response.data
        # The product already has bug 1
        self.assertEqual((data["number"], data["title"], data["created_by"]), (2, REPORT["title"], "tester"))
        self.assertEqual(
            (data["severity"], data["priority"], data["bug_type"], data["environment"], data["has_workaround"]),
            (0, 1, 4, 1, True),
        )
        self.assertEqual((data["status"], data["resolution"], data["assigned_to"]), (BugStatus.NEW, None, None))
        self.assertEqual((data["product_title"], data["user_level"]), ("ours", 4))
        [found] = data["test_case_results"]
        self.assertEqual((found["id"], found["title"], found["test_run"]["title"]), (self.result.pk, "ours", "ours"))
        self.assertEqual([assignee["name"] for assignee in data["assignees"]], ["tester"])

    def test_defaults(self):
        response = self.client.post(self.list_url, REPORT, format="json")
        self.assertEqual(response.status_code, 201)
        data = response.data
        self.assertEqual(
            (data["severity"], data["priority"], data["reproducibility"], data["bug_type"], data["test_case_results"]),
            (2, 2, 3, 0, []),
        )

    def test_numbers_count_up_in_each_product(self):
        self.add_bug(7, is_deleted=True)
        self.assertEqual(self.client.post(self.list_url, REPORT, format="json").data["number"], 8)
        self.assertEqual(Bug.objects.filter(product=self.theirs["product"]).get().number, 1)

    def test_what_a_report_needs(self):
        for field in ("title", "steps_to_reproduce", "expected_result", "actual_result", "environment"):
            with self.subTest(field=field):
                body = {key: value for key, value in REPORT.items() if key != field}
                response = self.client.post(self.list_url, body, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)

        for change in ({"title": " "}, {"title": "x" * 256}, {"environment": 9}, {"severity": 4}, {"fix_link": "no"}):
            with self.subTest(change=change):
                self.assertEqual(self.client.post(self.list_url, {**REPORT, **change}, format="json").status_code, 400)

    def test_list(self):
        self.add_bug(2, status=BugStatus.RESOLVED, resolution=0, severity=0)
        self.add_bug(3, status=BugStatus.IN_PROGRESS, assigned_to=self.user)
        self.add_bug(4, is_deleted=True)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["number"] for row in response.data["results"]], [3, 2, 1])
        self.assertEqual(response.data["results"][0]["assigned_to_name"], "tester")
        self.assertEqual((response.data["product"]["title"], response.data["user_level"]), ("ours", 4))
        self.assertEqual(response.data["assignees"], [{"id": self.user.pk, "name": "tester"}])

        for query, numbers in (
            ("?search=BUG 2", [2]),
            ("?search=3", [3]),
            ("?search=%233", [3]),
            ("?status=open", [3, 1]),
            ("?status=4", [2]),
            ("?severity=0", [2]),
            (f"?assigned_to={self.user.pk}", [3]),
            ("?assigned_to=none", [2, 1]),
        ):
            with self.subTest(query=query):
                response = self.client.get(self.list_url + query)
                self.assertEqual([row["number"] for row in response.data["results"]], numbers)
        for query in ("?status=9", "?status=closed", "?severity=5", "?assigned_to=me"):
            with self.subTest(query=query):
                self.assertEqual(self.client.get(self.list_url + query).status_code, 400)

    def test_resolving_needs_a_resolution(self):
        response = self.patch({"status": BugStatus.RESOLVED})
        self.assertEqual(response.status_code, 400)
        self.assertIn("resolution", response.data)

        response = self.patch({"status": BugStatus.RESOLVED, "resolution": BugResolution.FIXED, "root_cause": "typo"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.data["resolution"], response.data["root_cause"]), (0, "typo"))
        self.assertIsNotNone(response.data["resolved_at"])

        # Reopening clears the resolution and when it was resolved
        response = self.patch({"status": BugStatus.TRIAGED})
        self.assertEqual((response.data["resolution"], response.data["resolved_at"]), (None, None))
        # A resolution on an open bug is dropped
        self.assertIsNone(self.patch({"resolution": BugResolution.FIXED}).data["resolution"])

    def test_duplicate(self):
        original = self.add_bug(2)
        duplicate = {"status": BugStatus.RESOLVED, "resolution": BugResolution.DUPLICATE}
        self.assertIn("duplicate_of", self.patch(duplicate).data)
        for number in (1, 99, self.theirs["bug"].number + 100):
            with self.subTest(number=number):
                self.assertIn("duplicate_of", self.patch({**duplicate, "duplicate_of": number}).data)

        response = self.patch({**duplicate, "duplicate_of": 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["duplicate_of"], {"id": original.pk, "number": 2, "title": "Bug 2"})

        # Another resolution is not a duplicate of anything
        response = self.patch({"resolution": BugResolution.WONT_FIX})
        self.assertIsNone(response.data["duplicate_of"])

    def test_verified_and_closed(self):
        resolved = {"status": BugStatus.RESOLVED, "resolution": BugResolution.FIXED}
        self.patch(resolved)
        response = self.patch({"status": BugStatus.VERIFIED})
        self.assertEqual(response.data["verified_by"], "tester")
        verified_at = response.data["verified_at"]
        self.assertIsNotNone(verified_at)

        response = self.patch({"status": BugStatus.CLOSED})
        self.assertEqual((response.data["verified_at"], response.data["verified_by"]), (verified_at, "tester"))
        self.assertIsNotNone(response.data["closed_at"])

        response = self.patch({"status": BugStatus.RESOLVED})
        self.assertEqual((response.data["verified_by"], response.data["closed_at"]), (None, None))

        # Closing straight away is not verifying
        response = self.patch({"status": BugStatus.CLOSED, "resolution": BugResolution.WONT_FIX})
        self.assertEqual((response.data["verified_by"], response.data["resolution"]), (None, 2))
        self.assertIsNotNone(response.data["closed_at"])

    def test_the_status_somebody_else_changed_is_not_overwritten(self):
        self.patch({"status": BugStatus.IN_PROGRESS})
        response = self.patch({"status": BugStatus.TRIAGED, "expected_status": BugStatus.NEW})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Bug.objects.get(pk=self.bug.pk).status, BugStatus.IN_PROGRESS)

        # Other changes still work, as does a status change from what is saved
        self.assertEqual(self.patch({"title": "new", "expected_status": BugStatus.NEW}).status_code, 200)
        response = self.patch({"status": BugStatus.TRIAGED, "expected_status": BugStatus.IN_PROGRESS})
        self.assertEqual(response.status_code, 200)

    def test_assignee_must_be_able_to_change_bugs(self):
        other = User.objects.create_user("other", first_name="Olive", last_name="Other")
        self.assertIn("assigned_to", self.patch({"assigned_to": other.pk}).data)
        self.assertIn("assigned_to", self.patch({"assigned_to": 999}).data)

        membership = self.create(UserGroup, username=other, group=self.group, permission_set=self.permission_set)
        response = self.patch({"assigned_to": other.pk})
        self.assertEqual((response.data["assigned_to"], response.data["assigned_to_name"]), (other.pk, "Olive Other"))
        self.assertEqual([assignee["name"] for assignee in response.data["assignees"]], ["Olive Other", "tester"])
        membership.is_deleted = True
        membership.save()
        self.assertEqual([assignee["name"] for assignee in self.client.get(self.url).data["assignees"]], ["tester"])
        # They keep the bug, and the details can still be saved. Giving it to them again is refused
        response = self.patch({"assigned_to": other.pk, "title": "still theirs"})
        self.assertEqual((response.status_code, response.data["assigned_to"]), (200, other.pk))
        self.assertIsNone(self.patch({"assigned_to": None}).data["assigned_to"])
        self.assertIn("assigned_to", self.patch({"assigned_to": other.pk}).data)
        self.set_level(1)
        self.assertEqual(self.client.get(self.url).data["assignees"], [])

    def test_results_of_the_same_product_the_user_can_read(self):
        other_run = self.create(TestRun, product=self.product, title="second")
        second = self.create(
            TestCaseResult, test_run=other_run, test_case_version=self.ours["test_case_version"], status=3,
        )
        response = self.patch({"test_case_results": [str(self.result.pk), str(second.pk)]})
        self.assertEqual([row["test_run"]["title"] for row in response.data["test_case_results"]], ["ours", "second"])

        response = self.patch({"test_case_results": [str(second.pk)]})
        self.assertEqual(len(response.data["test_case_results"]), 1)
        self.assertEqual(BugTestCaseResult.objects.filter(is_deleted=True).count(), 1)

        other_run.is_deleted = True
        other_run.save()
        self.assertEqual(self.client.get(self.url).data["test_case_results"], [])

        in_deleted_run = self.create(
            TestCaseResult, test_run=other_run, test_case_version=self.ours["test_case_version"],
        )
        for result in (self.theirs["test_case_result"], in_deleted_run, uuid.uuid4()):
            with self.subTest(result=result):
                response = self.patch({"test_case_results": [str(getattr(result, "pk", result))]})
                self.assertEqual(response.status_code, 400)
                self.assertIn("test_case_results", response.data)

        self.set_level(4, test_run=0)
        self.assertEqual(self.patch({"test_case_results": [str(self.result.pk)]}).status_code, 400)

    def test_a_result_shows_its_bugs(self):
        self.patch({"test_case_results": [str(self.result.pk)]})
        self.add_bug(2, is_deleted=True)
        url = f"/api/v1/product/{self.product.pk}/test_run/{self.ours['test_run'].pk}/test_case_result/{self.result.pk}/"

        response = self.client.get(url)
        self.assertEqual(response.data["bug_level"], 4)
        self.assertEqual([(bug["number"], bug["title"]) for bug in response.data["bugs"]], [(1, "ours")])
        # Saving a result gives the same, so the page can keep showing them
        response = self.client.patch(url, {"notes": "new"}, format="json")
        self.assertEqual([bug["number"] for bug in response.data["bugs"]], [1])

        self.set_level(0)
        response = self.client.get(url)
        self.assertEqual((response.data["bugs"], response.data["bug_level"]), ([], 0))

    def test_a_requirement_shows_the_bugs_of_its_test_cases(self):
        requirement = self.ours["requirement"]
        self.create(RequirementTestCase, requirement=requirement, test_case=self.ours["test_case"])
        url = f"/api/v1/product/{self.product.pk}/requirement/{requirement.pk}/"
        self.assertEqual(self.client.get(url).data["bugs"], [])

        self.patch({"test_case_results": [str(self.result.pk)]})
        self.assertEqual([bug["number"] for bug in self.client.get(url).data["bugs"]], [1])

        self.set_level(0)
        self.assertEqual(self.client.get(url).data["bugs"], [])

    def test_levels(self):
        for level, allowed in ((0, set()), (1, {"get"}), (2, {"get", "patch"}), (3, {"get", "patch", "post"})):
            self.set_level(level)
            with self.subTest(level=level):
                self.assertEqual(self.client.get(self.url).status_code == 200, "get" in allowed)
                self.assertEqual(self.client.get(self.list_url).status_code == 200, "get" in allowed)
                self.assertEqual(self.patch({"title": "new"}).status_code == 200, "patch" in allowed)
                post = self.client.post(self.list_url, REPORT, format="json")
                self.assertEqual(post.status_code == 201, "post" in allowed)
                self.assertEqual(self.client.delete(self.url).status_code, 403)

    def test_delete(self):
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertTrue(Bug.objects.get(pk=self.bug.pk).is_deleted)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_other_products_are_refused(self):
        theirs = f"/api/v1/product/{self.theirs['product'].pk}/bug/"
        self.assertEqual(self.client.get(theirs).status_code, 403)
        self.assertEqual(self.client.get(f"{theirs}{self.theirs['bug'].pk}/").status_code, 403)
        self.assertEqual(self.client.get(f"{self.list_url}{self.theirs['bug'].pk}/").status_code, 404)

    def test_logged_out(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.list_url).status_code, 401)
