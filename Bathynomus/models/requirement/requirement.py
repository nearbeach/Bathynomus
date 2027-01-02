"""Module providing Requirement tables for Bathynomus."""

from django.db import models
import uuid

from Bathynomus.models.abstraction.common_abstractions import CommonInfo
from Bathynomus.models.product import Product
from Bathynomus.utils.enums.priority_enum import ObjectPriority
from Bathynomus.utils.enums.status_enum import RequirementStatus


class Requirement(CommonInfo):
    """
    Class containing fields for Product Requirements.

    A requirement is what the product has to do. The test cases that cover it show whether it works, through the last
    result each of them has.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
    )
    title = models.CharField(max_length=255)
    description = models.TextField(
        blank=True,
        default="",
    )
    priority = models.IntegerField(
        choices=ObjectPriority,
        default=ObjectPriority.NORMAL,
    )
    status = models.IntegerField(
        choices=RequirementStatus,
        default=RequirementStatus.DRAFT,
    )

    def __str__(self) -> str:
        return str(self.title)


class RequirementTestCase(CommonInfo):
    """
    Class containing fields for the test cases that cover a requirement.

    A test case can only cover requirements of its own product. Removing it from a requirement marks the row as
    deleted, so there can only be one row that is not deleted for each pair.
    """

    id = models.BigAutoField(primary_key=True)
    requirement = models.ForeignKey(
        Requirement,
        on_delete=models.CASCADE,
    )
    test_case = models.ForeignKey(
        "TestCase",
        on_delete=models.CASCADE,
    )

    class Meta:
        """Meta-definition for RequirementTestCase table."""

        verbose_name_plural = "Requirement Test Cases"
        constraints = [
            models.UniqueConstraint(
                fields=["requirement", "test_case"],
                condition=models.Q(is_deleted=False),
                name="unique_live_requirement_test_case",
            ),
        ]
