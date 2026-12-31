import csv
from datetime import UTC, datetime
from io import StringIO

from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from Bathynomus.models.test_case.test_case_result import TestCaseResult
from Bathynomus.models.test_case.test_case_version import TestCaseVersion
from Bathynomus.models.test_run.test_run import TestRun
from Bathynomus.services.ReportService import get_safe_text
from Bathynomus.tests.base import BathynomusData


class SafeTextTests(SimpleTestCase):
    def test_formulas_become_text(self):
        for text in ("=1+1", "+1", "-1", "@SUM(A1)", " =1+1", "\n=1+1", "\t=1+1", "\tx", "\rx"):
            with self.subTest(text=text):
                self.assertEqual(get_safe_text(text), f"'{text}")
        for text in ("", "Log in", "a=b", "5 - 3", "é"):
            with self.subTest(text=text):
                self.assertEqual(get_safe_text(text), text)


class ReportTests(BathynomusData, TestCase):
    client_class = APIClient

    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)
        self.test_run = self.create(TestRun, product=self.ours["product"], title="Sprint 1/é")
        self.url = f"/api/v1/product/{self.ours['product'].pk}/test_run/{self.test_run.pk}/"

    def add_result(self, title, **fields):
        version = self.create(
            TestCaseVersion, test_case=self.ours["test_case"], title=title,
            version_number=TestCaseVersion.objects.count() + 1,
        )
        return self.create(TestCaseResult, test_run=self.test_run, test_case_version=version, **fields)

    def get_rows(self):
        response = self.client.get(f"{self.url}csv/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        text = response.content.decode()
        self.assertTrue(text.startswith("\ufeff"))
        return list(csv.reader(StringIO(text[1:], newline="")))

    def test_figures_match_the_recorded_results(self):
        """What milestone 5 is about - counted by hand from the file, and compared with the figures"""
        for index, status in enumerate((2, 2, 2, 3, 4, 5, 1, 0)):
            self.add_result(f"case {index}", status=status)
        self.add_result("deleted", status=3, is_deleted=True)

        summary = self.client.get(self.url).data["summary"]
        statuses = [row[4] for row in self.get_rows()[1:]]
        self.assertEqual(
            list(summary["counts"].values()),
            [statuses.count(name) for name in ("Not Run", "In Progress", "Passed", "Failed", "Blocked", "Skipped")],
        )
        self.assertEqual((summary["total"], summary["finished"]), (8, 6))
        self.assertEqual((summary["progress"], summary["pass_rate"]), (75, 50))

        listed = self.client.get(f"/api/v1/product/{self.ours['product'].pk}/test_run/").data["results"]
        self.assertEqual(next(run["summary"] for run in listed if run["title"] == "Sprint 1/é"), summary)

    def test_empty_test_run(self):
        self.assertEqual(len(self.get_rows()), 1)
        summary = self.client.get(self.url).data["summary"]
        self.assertEqual((summary["total"], summary["progress"], summary["pass_rate"]), (0, None, None))

    def test_csv(self):
        self.add_result("b, \"quoted\"", status=0)
        self.add_result(
            "=1+1", status=3, notes="Line 1\nLine 2, é", executed_by=self.user,
            executed_at=datetime(2026, 12, 31, 9, 5, tzinfo=UTC),
        )
        rows = self.get_rows()
        self.assertEqual(rows[0][0], "Test case")
        self.assertEqual([row[0] for row in rows[1:]], ["'=1+1", 'b, "quoted"'])
        self.assertEqual(
            rows[1][2:], ["Normal", "Manual", "Failed", "Line 1\nLine 2, é", "tester", "2026-12-31 09:05:00"],
        )
        self.assertEqual(rows[2][4:], ["Not Run", "", "", ""])

    def test_file_name(self):
        for title, expected in (("Sprint 1/é", "Sprint-1-é"), ('a"\r\nb', "a---b"), ("///", "test-run")):
            with self.subTest(title=title):
                TestRun.objects.filter(pk=self.test_run.pk).update(title=title)
                header = self.client.get(f"{self.url}csv/")["Content-Disposition"]
                self.assertTrue(header.startswith("attachment"))
                if expected.isascii():
                    self.assertEqual(header, f'attachment; filename="{expected}.csv"')
                else:
                    self.assertIn("filename*=utf-8''Sprint-1-%C3%A9.csv", header)

    def test_permissions(self):
        their_url = f"/api/v1/product/{self.theirs['product'].pk}/test_run/{self.theirs['test_run'].pk}/csv/"
        self.assertEqual(self.client.get(their_url).status_code, 403)
        for level, expected in ((0, 403), (1, 200)):
            self.permission_set.test_run = level
            self.permission_set.save()
            self.assertEqual(self.client.get(f"{self.url}csv/").status_code, expected)
        self.assertEqual(self.client.post(f"{self.url}csv/").status_code, 405)
        self.client.logout()
        self.assertEqual(self.client.get(f"{self.url}csv/").status_code, 401)
