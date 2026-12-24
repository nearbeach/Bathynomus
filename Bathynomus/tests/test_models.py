import importlib
import pkgutil

from django.db.models import ProtectedError
from django.test import SimpleTestCase, TestCase

import Bathynomus
from Bathynomus.models.product import Product
from Bathynomus.models.user import UserGroup
from Bathynomus.tests.base import BathynomusData


class ImportTests(SimpleTestCase):
    def test_every_module_imports(self):
        for module in pkgutil.walk_packages(Bathynomus.__path__, "Bathynomus."):
            with self.subTest(module=module.name):
                importlib.import_module(module.name)


class DeleteTests(BathynomusData, TestCase):
    def test_deleting_a_user_can_not_delete_their_data(self):
        with self.assertRaises(ProtectedError):
            self.owner.delete()
        self.assertEqual(Product.objects.count(), 2)

    def test_user_who_recorded_a_result_is_protected(self):
        result = self.ours["test_case_result"]
        self.assertIsNone(result.executed_by)
        self.assertIsNone(result.executed_at)

        result.executed_by = self.user
        result.save()
        with self.assertRaises(ProtectedError):
            self.user.delete()

    def test_deleting_a_manager_keeps_their_teams_memberships(self):
        self.membership.username = self.owner
        self.membership.report_to = self.user
        self.membership.save()
        self.user.delete()

        self.assertIsNone(UserGroup.objects.get(pk=self.membership.pk).report_to)

    def test_deleting_the_current_version_keeps_the_test_case(self):
        test_case = self.ours["test_case"]
        test_case.current_version = self.ours["test_case_version"]
        test_case.save()
        self.ours["test_case_version"].delete()

        test_case.refresh_from_db()
        self.assertIsNone(test_case.current_version)
