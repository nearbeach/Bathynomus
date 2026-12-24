from django.db import models
from Bathynomus.models.abstraction.common_abstractions import CommonInfo
import uuid


class Product(CommonInfo):
    """Class containing fields for the Product model."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    title = models.CharField(max_length=255)
    description = models.TextField(
        blank=True,
        default="",
    )

    def __str__(self) -> str:
        return str(self.title)
