import uuid

from django.test import TestCase
from rest_framework.test import APIClient

from Bathynomus.models.object_assignment.object_assignment import ObjectAssignment
from Bathynomus.models.permission.group import Group
from Bathynomus.models.permission.permission_set import PermissionSet
from Bathynomus.models.product import Product
from Bathynomus.models.user import UserGroup
from Bathynomus.tests.base import BathynomusData

URL = "/api/v1/product/"


class ProductApiTests(BathynomusData, TestCase):
    client_class = APIClient

    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def set_level(self, level):
        self.permission_set.product = level
        self.permission_set.save()

    def product_url(self, product="ours"):
        return f"{URL}{getattr(self, product)['product'].pk}/"

    def join_group(self, name, level):
        """Put the user in another group"""
        group = self.create(Group, name=name)
        permission_set = self.create(PermissionSet, name=name, product=level)
        self.create(UserGroup, username=self.user, group=group, permission_set=permission_set)
        return group

    def titles(self, **params):
        response = self.client.get(URL, params)
        self.assertEqual(response.status_code, 200)
        return [product["title"] for product in response.data["results"]]

    def test_list_only_has_the_products_of_the_users_groups(self):
        self.assertEqual(self.titles(), ["ours"])

    def test_list_matches_what_can_be_opened(self):
        """A group with access to a product does not help when the permission set can not read products"""
        self.join_group("no access to theirs", 4)
        reader = self.join_group("level 0 on theirs", 0)
        self.create(ObjectAssignment, group=reader, product=self.theirs["product"])

        self.assertEqual(self.titles(), ["ours"])
        self.assertEqual(self.client.get(self.product_url("theirs")).status_code, 403)

    def test_list_leaves_out_anything_deleted(self):
        for link in (self.membership, self.group, self.permission_set, self.assignment, self.ours["product"]):
            with self.subTest(link=type(link).__name__):
                link.is_deleted = True
                link.save()
                self.assertEqual(self.titles(), [])
                link.is_deleted = False
                link.save()

    def test_list_has_each_product_once(self):
        self.create(ObjectAssignment, group=self.join_group("second", 4), product=self.ours["product"])
        self.assertEqual(self.titles(), ["ours"])

    def test_search(self):
        self.assertEqual(self.titles(search="OUR"), ["ours"])
        self.assertEqual(self.titles(search="theirs"), [])

    def test_pages(self):
        for index in range(25):
            product = self.create(Product, title=f"product {index:02}")
            self.create(ObjectAssignment, group=self.group, product=product)

        response = self.client.get(URL)
        self.assertEqual((response.data["count"], len(response.data["results"])), (26, 25))
        self.assertEqual(self.titles(page=2), ["product 24"])
        with self.assertNumQueries(4):  # session, user, count, page
            self.client.get(URL)

    def test_retrieve(self):
        response = self.client.get(self.product_url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.data["title"], response.data["user_level"]), ("ours", 1))

        self.assertEqual(self.client.get(self.product_url("theirs")).status_code, 403)
        self.assertEqual(self.client.get(f"{URL}{uuid.uuid4()}/").status_code, 404)

    def test_levels(self):
        for level, patch, post, delete in ((1, 403, 403, 403), (2, 200, 403, 403), (3, 200, 201, 403), (4, 200, 201, 204)):
            self.set_level(level)
            with self.subTest(level=level):
                self.assertEqual(
                    self.client.patch(self.product_url(), {"title": "ours"}, format="json").status_code, patch,
                )
                self.assertEqual(
                    self.client.post(URL, {"title": "new", "group_list": [self.group.pk]}, format="json").status_code,
                    post,
                )
                self.assertEqual(self.client.delete(self.product_url()).status_code, delete)

    def test_highest_level_does_nothing_for_other_products(self):
        self.set_level(4)
        for method in ("get", "patch", "delete"):
            with self.subTest(method=method):
                self.assertEqual(getattr(self.client, method)(self.product_url("theirs")).status_code, 403)

    def test_create(self):
        self.set_level(3)
        response = self.client.post(
            URL, {"title": " new ", "description": "text", "group_list": [self.group.pk]}, format="json",
        )
        self.assertEqual(response.status_code, 201)

        product = Product.objects.get(pk=response.data["id"])
        self.assertEqual((product.title, product.description), ("new", "text"))
        self.assertEqual((product.creation_user, product.change_user), (self.user, self.user))
        self.assertEqual(ObjectAssignment.objects.get(product=product).group, self.group)
        self.assertEqual(self.titles(), ["new", "ours"])

    def test_create_is_refused_for_other_groups(self):
        self.set_level(3)
        stranger = self.create(Group, name="stranger")
        read_only = self.join_group("read only", 1)
        deleted = self.create(Group, name="deleted", is_deleted=True)

        for group_list in ([], [stranger.pk], [read_only.pk], [deleted.pk], [self.group.pk, stranger.pk], [0], ["x"]):
            with self.subTest(group_list=group_list):
                response = self.client.post(URL, {"title": "new", "group_list": group_list}, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertIn("group_list", response.data)
        self.assertEqual(Product.objects.count(), 2)

    def test_title_is_checked(self):
        self.set_level(3)
        for title in ("", "   ", None, "x" * 256):
            with self.subTest(title=title):
                new = self.client.post(URL, {"title": title, "group_list": [self.group.pk]}, format="json")
                changed = self.client.patch(self.product_url(), {"title": title}, format="json")
                self.assertEqual((new.status_code, changed.status_code), (400, 400))

    def test_update(self):
        self.set_level(2)
        response = self.client.patch(
            self.product_url(), {"title": "changed", "id": str(uuid.uuid4()), "is_deleted": True}, format="json",
        )
        self.assertEqual((response.status_code, response.data["user_level"]), (200, 2))

        product = Product.objects.get(pk=self.ours["product"].pk)
        self.assertEqual((product.title, product.is_deleted), ("changed", False))
        self.assertEqual((product.creation_user, product.change_user), (self.owner, self.user))

    def test_delete_only_marks_the_product(self):
        self.set_level(4)
        self.client.delete(self.product_url())

        self.assertEqual(self.client.get(self.product_url()).status_code, 404)
        product = Product.objects.get(pk=self.ours["product"].pk)
        self.assertEqual((product.is_deleted, product.change_user), (True, self.user))

    def test_logged_out(self):
        self.client.logout()
        for url in (URL, self.product_url()):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.client.post(URL).status_code, 401)
