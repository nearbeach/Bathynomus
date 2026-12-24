from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from Bathynomus.models.permission.group import Group
from Bathynomus.tests.base import BathynomusData


class AdminTests(BathynomusData, TestCase):
    def setUp(self):
        super().setUp()
        self.admin = User.objects.create_superuser("admin")
        self.client.force_login(self.admin)

    def test_pages_load(self):
        for name, pk in (
            ("group", self.group.pk),
            ("permissionset", self.permission_set.pk),
            ("product", self.ours["product"].pk),
            ("usergroup", self.membership.pk),
            ("objectassignment", self.assignment.pk),
        ):
            for url in (
                reverse(f"admin:Bathynomus_{name}_changelist"),
                reverse(f"admin:Bathynomus_{name}_add"),
                reverse(f"admin:Bathynomus_{name}_change", args=[pk]),
            ):
                with self.subTest(url=url):
                    self.assertEqual(self.client.get(url).status_code, 200)

    def test_saving_records_the_users(self):
        self.client.post(reverse("admin:Bathynomus_group_add"), {"name": "new"})
        group = Group.objects.get(name="new")
        self.assertEqual((group.creation_user, group.change_user), (self.admin, self.admin))

        # Changing somebody else's group keeps the creator
        self.client.post(
            reverse("admin:Bathynomus_group_change", args=[self.group.pk]),
            {"name": "renamed", "is_deleted": "on"},
        )
        self.group.refresh_from_db()
        self.assertEqual((self.group.name, self.group.is_deleted), ("renamed", True))
        self.assertEqual((self.group.creation_user, self.group.change_user), (self.owner, self.admin))

    def test_nothing_can_be_really_deleted(self):
        url = reverse("admin:Bathynomus_group_delete", args=[self.group.pk])
        self.assertEqual(self.client.post(url, {"post": "yes"}).status_code, 403)
        self.assertTrue(Group.objects.filter(pk=self.group.pk).exists())
