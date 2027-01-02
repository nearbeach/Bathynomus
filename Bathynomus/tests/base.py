"""Shared set up for the Bathynomus tests"""

from django.contrib.auth.models import User

from Bathynomus.models.bug.bug import Bug
from Bathynomus.models.object_assignment.object_assignment import ObjectAssignment
from Bathynomus.models.permission.group import Group
from Bathynomus.models.permission.permission_set import PermissionSet
from Bathynomus.models.product import Product
from Bathynomus.models.requirement.requirement import Requirement
from Bathynomus.models.test_case.folder import Folder
from Bathynomus.models.test_case.test_case import TestCase as TestCaseModel
from Bathynomus.models.test_case.test_case_result import TestCaseResult
from Bathynomus.models.test_case.test_case_step import TestCaseStep
from Bathynomus.models.test_case.test_case_version import TestCaseVersion
from Bathynomus.models.test_run.test_run import TestRun
from Bathynomus.models.user import UserGroup


class BathynomusData:
    """
    Mixin that builds two products, each with one of every object

    self.user is only in the "ours" group, which only has access to the "ours" product.
    """

    def setUp(self):
        super().setUp()
        self.owner = User.objects.create_user("owner")
        self.user = User.objects.create_user("tester")
        self.audit = {"creation_user": self.owner, "change_user": self.owner}

        self.group = self.create(Group, name="ours")
        self.permission_set = self.create(PermissionSet, name="ours", product=1, bug=3, requirement=2, test_case=2, test_run=3)
        self.membership = self.create(
            UserGroup, username=self.user, group=self.group, permission_set=self.permission_set,
        )

        self.ours = self.create_product("ours")
        self.theirs = self.create_product("theirs")
        self.assignment = self.create(ObjectAssignment, group=self.group, product=self.ours["product"])

    def create(self, model, **fields):
        return model.objects.create(**self.audit, **fields)

    def give_access(self, product, **levels):
        """Give self.user access to another product, through a group of its own"""
        group = self.create(Group, name="extra")
        permission_set = self.create(PermissionSet, name="extra", **levels)
        self.create(UserGroup, username=self.user, group=group, permission_set=permission_set)
        self.create(ObjectAssignment, group=group, product=product)

    def create_product(self, title):
        """Create a product with one of every object inside it, keyed by destination"""
        product = self.create(Product, title=title)
        folder = self.create(Folder, product=product, folder_name=title)
        test_case = self.create(TestCaseModel, product=product, folder=folder)
        version = self.create(TestCaseVersion, test_case=test_case, version_number=1, title=title)
        test_case.current_version = version
        test_case.save()
        step = self.create(TestCaseStep, version=version, step_order=1, action="open")
        test_run = self.create(TestRun, product=product, title=title)
        result = self.create(TestCaseResult, test_run=test_run, test_case_version=version)
        requirement = self.create(Requirement, product=product, title=title)
        bug = self.create(
            Bug, product=product, number=1, title=title, steps_to_reproduce="open", expected_result="works",
            actual_result="fails", environment=0,
        )

        return {
            "product": product,
            "folder": folder,
            "test_case": test_case,
            "test_case_version": version,
            "test_case_step": step,
            "test_run": test_run,
            "test_case_result": result,
            "requirement": requirement,
            "bug": bug,
        }
