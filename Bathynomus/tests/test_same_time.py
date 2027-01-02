from threading import Barrier, Thread

from django.db import connection
from django.test import TransactionTestCase, skipUnlessDBFeature
from rest_framework.test import APIClient

from Bathynomus.models.bug.bug import Bug
from Bathynomus.models.test_case.folder import Folder
from Bathynomus.models.test_case.test_case import TestCase
from Bathynomus.models.test_case.test_case_version import TestCaseVersion
from Bathynomus.tests.base import BathynomusData


@skipUnlessDBFeature("has_select_for_update")
class SameTimeTests(BathynomusData, TransactionTestCase):
    """
    What happens when users change the same thing at the same time

    SQLite can not lock rows, so these only run on a database like PostgreSQL.
    """

    def setUp(self):
        super().setUp()
        self.permission_set.test_case = 4
        self.permission_set.bug = 4
        self.permission_set.save()
        self.product = self.ours["product"]
        self.folder = self.ours["folder"]

    def call_together(self, *calls):
        """Do every (method, url, data) at the same time, and get the status codes"""
        barrier = Barrier(len(calls))
        statuses = [None] * len(calls)

        def call(index, method, url, data):
            try:
                client = APIClient(raise_request_exception=False)
                client.force_login(self.user)
                barrier.wait()
                statuses[index] = getattr(client, method)(url, data, format="json").status_code
            finally:
                connection.close()

        threads = [Thread(target=call, args=(index, *args)) for index, args in enumerate(calls)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return statuses

    def test_only_one_edit_wins(self):
        url = f"/api/v1/test_case/{self.ours['test_case'].pk}/"
        statuses = self.call_together(*[
            ("patch", url, {"version_number": 1, "title": f"title {index}"}) for index in range(6)
        ])
        self.assertEqual(sorted(statuses), [200, 409, 409, 409, 409, 409])
        self.assertEqual(TestCaseVersion.objects.filter(test_case=self.ours["test_case"]).count(), 2)

    def test_folders_never_end_up_inside_each_other(self):
        for index in range(5):
            first, second = [
                self.create(Folder, product=self.product, folder_name=f"{name} {index}") for name in ("a", "b")
            ]
            statuses = self.call_together(
                ("patch", f"/api/v1/folder/{first.pk}/", {"parent_folder": second.pk}),
                ("patch", f"/api/v1/folder/{second.pk}/", {"parent_folder": first.pk}),
            )
            self.assertEqual(sorted(statuses), [200, 400])

    def test_nothing_is_left_inside_a_deleted_folder(self):
        for index in range(5):
            folder = self.create(Folder, product=self.product, folder_name=f"folder {index}")
            statuses = self.call_together(
                ("delete", f"/api/v1/folder/{folder.pk}/", None),
                ("post", "/api/v1/test_case/", {"folder": folder.pk, "title": "new"}),
                ("post", "/api/v1/folder/", {
                    "product": self.product.pk, "folder_name": "new", "parent_folder": folder.pk,
                }),
            )
            self.assertNotIn(500, statuses)
            folder.refresh_from_db()
            is_used = (
                TestCase.objects.filter(folder=folder).exists() or Folder.objects.filter(parent_folder=folder).exists()
            )
            self.assertEqual((folder.is_deleted, statuses[0]), (not is_used, 409 if is_used else 204))

    def test_new_bugs_never_get_the_same_number(self):
        report = {
            "title": "new", "steps_to_reproduce": "open", "expected_result": "works", "actual_result": "fails",
            "environment": 0,
        }
        statuses = self.call_together(*[("post", f"/api/v1/product/{self.product.pk}/bug/", report)] * 6)
        self.assertEqual(statuses, [201] * 6)
        numbers = Bug.objects.filter(product=self.product).values_list("number", flat=True)
        self.assertEqual(sorted(numbers), [1, 2, 3, 4, 5, 6, 7])

    def test_only_one_status_change_wins(self):
        url = f"/api/v1/product/{self.product.pk}/bug/{self.ours['bug'].pk}/"
        statuses = self.call_together(*[
            ("patch", url, {"status": status, "expected_status": 0}) for status in (1, 2, 3)
        ])
        self.assertEqual(sorted(statuses), [200, 409, 409])
