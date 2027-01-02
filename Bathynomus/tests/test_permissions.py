import uuid
from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from rest_framework import viewsets
from rest_framework.exceptions import NotAuthenticated, NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from Bathynomus.decorators.check_user_permissions.destination_permission import destination_permission
from Bathynomus.decorators.check_user_permissions.object_permission import object_permission
from Bathynomus.models.object_assignment.object_assignment import ObjectAssignment
from Bathynomus.models.permission.group import Group
from Bathynomus.models.permission.permission_set import PermissionSet
from Bathynomus.models.user import UserGroup
from Bathynomus.tests.base import BathynomusData


class PermissionTestBase(BathynomusData):
    def url(self, *parts):
        """Build an api url - objects from create_product are turned into their ids"""
        return "/api/v1/" + "/".join(str(getattr(part, "pk", part)) for part in parts) + "/"

    def check(self, decorator, url, user=None):
        """Run the decorator against the url and return the user level it passes on"""
        request = SimpleNamespace(path=url, user=user or self.user)
        return decorator(lambda _, user_level: user_level)(request)


class ObjectPermissionTests(PermissionTestBase, TestCase):
    def test_level_comes_from_the_objects_own_permission(self):
        for destination, level in (
            ("product", 1),
            ("bug", 3),
            ("requirement", 2),
            ("folder", 2),
            ("test_case", 2),
            ("test_case_version", 2),
            ("test_case_step", 2),
            ("test_run", 3),
            ("test_case_result", 3),
        ):
            url = self.url(destination, self.ours[destination])
            with self.subTest(destination=destination):
                self.assertEqual(self.check(object_permission(level), url), level)
                with self.assertRaises(PermissionDenied):
                    self.check(object_permission(level + 1), url)

    def test_everything_in_a_product_without_group_access_is_refused(self):
        for destination, theirs in self.theirs.items():
            with self.subTest(destination=destination), self.assertRaises(PermissionDenied):
                self.check(object_permission(1), self.url(destination, theirs))

    def test_nested_url_uses_the_child_level(self):
        product, test_run = self.ours["product"], self.ours["test_run"]
        result = self.ours["test_case_result"]

        for url in (
            self.url("product", product, "test_run"),
            self.url("product", product, "test_run", test_run),
            self.url("product", product, "test_run", test_run, "test_case_result", result),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.check(object_permission(3), url), 3)

    def test_action_uses_the_level_of_the_object_before_it(self):
        self.assertEqual(self.check(object_permission(1), self.url("product", self.ours["product"], "audit")), 1)

    def test_object_under_the_wrong_parent_is_not_found(self):
        other_run = self.create_product("other")["test_run"]
        for url in (
            self.url("product", self.ours["product"], "test_run", self.theirs["test_run"]),
            self.url("product", self.theirs["product"], "test_run", self.ours["test_run"]),
            self.url("test_run", other_run, "test_case_result", self.ours["test_case_result"]),
            self.url("test_run", self.ours["test_run"], "product", self.ours["product"]),
        ):
            with self.subTest(url=url), self.assertRaises(NotFound):
                self.check(object_permission(1), url)

    def test_unknown_and_invalid_ids_are_not_found(self):
        for location_id in (uuid.uuid4(), "1", "not-a-uuid"):
            with self.subTest(location_id=location_id), self.assertRaises(NotFound):
                self.check(object_permission(1), self.url("product", location_id))

    def test_url_without_an_object_is_refused(self):
        for url in (self.url("product"), self.url("unknown", uuid.uuid4()), "/"):
            with self.subTest(url=url), self.assertRaises(PermissionDenied):
                self.check(object_permission(1), url)

    def test_deleted_objects_and_owners_are_not_found(self):
        for deleted, destination in (
            ("test_case_result", "test_case_result"),
            ("test_run", "test_case_result"),
            ("test_case", "test_case_step"),
            ("product", "test_case_step"),
            ("product", "product"),
        ):
            with self.subTest(deleted=deleted, destination=destination):
                self.ours[deleted].is_deleted = True
                self.ours[deleted].save()
                with self.assertRaises(NotFound):
                    self.check(object_permission(1), self.url(destination, self.ours[destination]))
                self.ours[deleted].is_deleted = False
                self.ours[deleted].save()

    def test_any_deleted_link_removes_access(self):
        url = self.url("product", self.ours["product"])
        for link in (self.membership, self.group, self.permission_set, self.assignment):
            with self.subTest(link=type(link).__name__):
                link.is_deleted = True
                link.save()
                with self.assertRaises(PermissionDenied):
                    self.check(object_permission(1), url)
                link.is_deleted = False
                link.save()
        self.assertEqual(self.check(object_permission(1), url), 1)

    def test_highest_level_wins_between_groups_with_access(self):
        group = self.create(Group, name="second")
        permission_set = self.create(PermissionSet, name="second", product=4)
        self.create(UserGroup, username=self.user, group=group, permission_set=permission_set)
        url = self.url("product", self.ours["product"])

        # No access to the product yet, so the higher level must not count
        with self.assertRaises(PermissionDenied):
            self.check(object_permission(4), url)

        self.create(ObjectAssignment, group=group, product=self.ours["product"])
        self.assertEqual(self.check(object_permission(4), url), 4)

    def test_additive_permission(self):
        url = self.url("test_run", self.ours["test_run"])
        decorator = object_permission(2, additive_permission="test_run_note")

        for level, note, allowed in ((1, 0, False), (1, 1, True), (0, 1, False), (2, 0, True)):
            self.permission_set.test_run = level
            self.permission_set.test_run_note = note
            self.permission_set.save()
            with self.subTest(level=level, note=note):
                if allowed:
                    self.assertEqual(self.check(decorator, url), level)
                else:
                    with self.assertRaises(PermissionDenied):
                        self.check(decorator, url)

    def test_logged_out_user_is_refused(self):
        with self.assertRaises(NotAuthenticated):
            self.check(object_permission(1), self.url("product", self.ours["product"]), AnonymousUser())


class DestinationPermissionTests(PermissionTestBase, TestCase):
    def test_level_is_checked(self):
        for destination, level in (("product", 1), ("folder", 2), ("test_case", 2), ("test_run", 3)):
            with self.subTest(destination=destination):
                self.assertEqual(self.check(destination_permission(level), self.url(destination)), level)
                with self.assertRaises(PermissionDenied):
                    self.check(destination_permission(level + 1), self.url(destination))

    def test_url_with_an_object_is_refused(self):
        """The level could come from a group without access to the object"""
        for url in (
            self.url("test_run", self.ours["test_run"]),
            self.url("product", self.theirs["product"], "test_run"),
        ):
            with self.subTest(url=url), self.assertRaises(PermissionDenied):
                self.check(destination_permission(1), url)

    def test_unknown_destination_is_refused(self):
        with self.assertRaises(PermissionDenied):
            self.check(destination_permission(1), self.url("unknown"))

    def test_deleted_group_and_permission_set_do_not_count(self):
        for link in (self.membership, self.group, self.permission_set):
            with self.subTest(link=type(link).__name__):
                link.is_deleted = True
                link.save()
                with self.assertRaises(PermissionDenied):
                    self.check(destination_permission(1), self.url("product"))
                link.is_deleted = False
                link.save()

    def test_logged_out_user_is_refused(self):
        with self.assertRaises(NotAuthenticated):
            self.check(destination_permission(1), self.url("product"), AnonymousUser())


class ViewSetTests(PermissionTestBase, TestCase):
    """The decorators inside a real view, on both a normal and a static method"""

    class ProductViewSet(viewsets.ViewSet):
        @object_permission(1)
        def retrieve(self, request, pk, user_level):
            return Response({"pk": pk, "user_level": user_level})

        @staticmethod
        @destination_permission(3)
        def create(request, user_level):
            return Response({"user_level": user_level})

    def call(self, method, action, url, user, **kwargs):
        request = getattr(APIRequestFactory(), method)(url)
        if user is not None:
            force_authenticate(request, user)
        return self.ProductViewSet.as_view({method: action})(request, **kwargs)

    def test_retrieve(self):
        for product, user, expected in (
            (self.ours["product"], self.user, 200),
            (self.theirs["product"], self.user, 403),
            (self.ours["product"], self.owner, 403),
            (self.ours["product"], None, 403),
        ):
            with self.subTest(product=product.title, user=str(user)):
                response = self.call("get", "retrieve", self.url("product", product), user, pk=str(product.pk))
                self.assertEqual(response.status_code, expected)

    def test_create(self):
        self.assertEqual(self.call("post", "create", self.url("product"), self.user).status_code, 403)

        self.permission_set.product = 3
        self.permission_set.save()
        response = self.call("post", "create", self.url("product"), self.user)
        self.assertEqual((response.status_code, response.data), (200, {"user_level": 3}))
