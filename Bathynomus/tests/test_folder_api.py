import uuid

from django.test import TestCase
from rest_framework.test import APIClient

from Bathynomus.models.test_case.folder import Folder
from Bathynomus.tests.base import BathynomusData

URL = "/api/v1/folder/"


class FolderApiTests(BathynomusData, TestCase):
    client_class = APIClient

    def setUp(self):
        super().setUp()
        self.set_level(4)
        self.client.force_login(self.user)
        self.product = self.ours["product"]
        self.folder = self.ours["folder"]

    def set_level(self, level):
        self.permission_set.test_case = level
        self.permission_set.save()

    def url(self, folder=None):
        return f"{URL}{(folder or self.folder).pk}/"

    def post(self, product=None, **data):
        product = product or self.product
        return self.client.post(URL, {"product": product.pk, "folder_name": "new", **data}, format="json")

    def patch(self, folder, **data):
        return self.client.patch(self.url(folder), data, format="json")

    def create_folder(self, name, parent=None, product=None):
        return self.create(Folder, folder_name=name, parent_folder=parent, product=product or self.product)

    def test_list(self):
        self.create_folder("child", self.folder)
        self.create(Folder, folder_name="deleted", product=self.product, is_deleted=True)
        response = self.client.get(URL, {"product": self.product.pk})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["product"], {"id": self.product.pk, "title": "ours"})
        self.assertEqual(response.data["user_level"], 4)
        self.assertEqual(
            [(folder["folder_name"], folder["parent_folder"]) for folder in response.data["results"]],
            [("child", self.folder.pk), ("ours", None)],
        )

    def test_list_needs_a_product_the_user_can_read(self):
        for product, expected in (
            (self.theirs["product"].pk, 403), (uuid.uuid4(), 403), ("x", 400), ("", 400),
        ):
            with self.subTest(product=product):
                self.assertEqual(self.client.get(URL, {"product": product}).status_code, expected)
        self.assertEqual(self.client.get(URL).status_code, 400)

        self.product.is_deleted = True
        self.product.save()
        self.assertEqual(self.client.get(URL, {"product": self.product.pk}).status_code, 403)

    def test_create(self):
        response = self.post(parent_folder=self.folder.pk)
        self.assertEqual(response.status_code, 201)
        folder = Folder.objects.get(pk=response.data["id"])
        self.assertEqual((folder.product, folder.parent_folder, folder.creation_user), (self.product, self.folder, self.user))

    def test_create_is_refused_in_other_products(self):
        self.assertEqual(self.post(self.theirs["product"]).status_code, 403)
        self.assertEqual(self.post(parent_folder=self.theirs["folder"].pk).status_code, 400)
        self.assertEqual(Folder.objects.count(), 2)

    def test_a_higher_level_in_another_product_does_not_count(self):
        self.give_access(self.theirs["product"], test_case=1)
        response = self.client.get(URL, {"product": self.theirs["product"].pk})
        self.assertEqual((response.status_code, response.data["user_level"]), (200, 1))
        self.assertEqual(self.post(self.theirs["product"]).status_code, 403)
        self.assertEqual(self.patch(self.theirs["folder"], folder_name="x").status_code, 403)

    def test_levels(self):
        for level, get, post, patch, delete in (
            (0, 403, 403, 403, 403), (1, 200, 403, 403, 403), (2, 200, 403, 200, 403), (3, 200, 201, 200, 403),
            (4, 200, 201, 200, 204),
        ):
            self.set_level(level)
            empty = self.create_folder("empty")
            with self.subTest(level=level):
                self.assertEqual(self.client.get(URL, {"product": self.product.pk}).status_code, get)
                self.assertEqual(self.post().status_code, post)
                self.assertEqual(self.patch(empty, folder_name="renamed").status_code, patch)
                self.assertEqual(self.client.delete(self.url(empty)).status_code, delete)

    def test_move(self):
        other = self.create_folder("other")
        self.assertEqual(self.patch(other, parent_folder=self.folder.pk).status_code, 200)
        other.refresh_from_db()
        self.assertEqual((other.parent_folder, other.folder_name), (self.folder, "other"))

        self.assertEqual(self.patch(other, parent_folder=None).status_code, 200)
        other.refresh_from_db()
        self.assertIsNone(other.parent_folder)

    def test_a_folder_can_not_end_up_inside_itself(self):
        child = self.create_folder("child", self.folder)
        grandchild = self.create_folder("grandchild", child)
        for parent in (self.folder, child, grandchild):
            with self.subTest(parent=parent.folder_name):
                self.assertEqual(self.patch(self.folder, parent_folder=parent.pk).status_code, 400)

    def test_a_folder_stays_in_its_product(self):
        response = self.patch(self.folder, product=self.theirs["product"].pk, folder_name="renamed")
        self.assertEqual(response.status_code, 200)
        self.folder.refresh_from_db()
        self.assertEqual((self.folder.product, self.folder.folder_name), (self.product, "renamed"))
        self.assertEqual(self.patch(self.folder, parent_folder=self.theirs["folder"].pk).status_code, 400)

    def test_only_an_empty_folder_can_be_deleted(self):
        parent = self.create_folder("parent")
        child = self.create_folder("child", parent)
        for folder in (self.folder, parent):
            with self.subTest(folder=folder.folder_name):
                self.assertEqual(self.client.delete(self.url(folder)).status_code, 409)

        self.assertEqual(self.client.delete(self.url(child)).status_code, 204)
        self.assertEqual(self.client.delete(self.url(parent)).status_code, 204)

        self.ours["test_case"].is_deleted = True
        self.ours["test_case"].save()
        self.assertEqual(self.client.delete(self.url()).status_code, 204)
        self.folder.refresh_from_db()
        self.assertTrue(self.folder.is_deleted)

    def test_name_is_checked(self):
        for name in ("", "  ", None, "x" * 256):
            with self.subTest(name=name):
                self.assertEqual(self.post(folder_name=name).status_code, 400)
                self.assertEqual(self.patch(self.folder, folder_name=name).status_code, 400)
