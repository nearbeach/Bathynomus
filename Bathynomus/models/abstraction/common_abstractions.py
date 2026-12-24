"""Module providing abstracted class containing common fields for Bathynomus's Models"""

from django.db import models
from django.conf import settings


# ABSTRACTED CLASS
class CommonInfo(models.Model):
    """
    Class containing common fields for Bathynomus's Models

    The users are protected, so deleting a user can never delete the data they created or changed. Deactivate the
    user instead.
    """

    date_created = models.DateTimeField(auto_now_add=True)
    date_modified = models.DateTimeField(auto_now=True)
    change_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="%(class)s_change_user",
    )
    creation_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="%(class)s_creation_user",
    )
    is_deleted = models.BooleanField(
        default=False,
    )

    # Explicit default manager, so IDE static analysis can resolve `objects`
    objects = models.Manager()

    class Meta:
        """Meta information for CommonInfo model"""

        abstract = True
