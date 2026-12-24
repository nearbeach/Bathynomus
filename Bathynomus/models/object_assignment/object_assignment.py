"""Module providing object assignment tables for Bathynomus."""

from django.db import models
from django.conf import settings

from Bathynomus.models.abstraction.common_abstractions import CommonInfo
from Bathynomus.models.permission.group import Group
from Bathynomus.models.product import Product


class ObjectAssignment(CommonInfo):
    """
    Class containing fields for the Object Assignment table.

    Groups are assigned to products. Everything inside a product (folders, test cases, test runs and their results)
    takes its access from the product it belongs to.

    These permissions are only "ACCESS" permissions.
    The user/group's over-riding permissions determine if
    the user can add, edit etc.
    """

    id = models.BigAutoField(primary_key=True)
    assigned_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="%(class)s_assigned_user",
        null=True,
        blank=True,
    )
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
    )

    class Meta:
        """Meta-definitions for the object assignment table"""

        verbose_name_plural = "Object Assignment Tables"
