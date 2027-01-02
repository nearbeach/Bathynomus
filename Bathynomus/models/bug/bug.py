"""Module providing Bug tables for Bathynomus."""

from django.conf import settings
from django.db import models
import uuid

from Bathynomus.models.abstraction.common_abstractions import CommonInfo
from Bathynomus.models.product import Product
from Bathynomus.utils.enums.bug_enum import (
    BugEnvironment,
    BugReproducibility,
    BugResolution,
    BugSeverity,
    BugStatus,
    BugType,
)
from Bathynomus.utils.enums.priority_enum import ObjectPriority


class Bug(CommonInfo):
    """
    Class containing fields for the bugs of a product.

    Only the title, the steps, the expected and actual result, and the environment are needed to report a bug. The
    rest is filled in later, while the bug is triaged and fixed.

    number is short, so people can talk about "bug 12". It counts up inside each product.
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
    number = models.PositiveIntegerField()
    title = models.CharField(max_length=255)
    description = models.TextField(
        blank=True,
        default="",
    )
    steps_to_reproduce = models.TextField()
    expected_result = models.TextField()
    actual_result = models.TextField()
    reproducibility = models.IntegerField(
        choices=BugReproducibility,
        default=BugReproducibility.NOT_TRIED,
    )

    # Where it was found
    environment = models.IntegerField(
        choices=BugEnvironment,
    )
    build_version = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )
    platform = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )

    # Triage
    bug_type = models.IntegerField(
        choices=BugType,
        default=BugType.FUNCTIONAL,
    )
    severity = models.IntegerField(
        choices=BugSeverity,
        default=BugSeverity.MINOR,
    )
    priority = models.IntegerField(
        choices=ObjectPriority,
        default=ObjectPriority.NORMAL,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="%(class)s_assigned_to",
        null=True,
        blank=True,
    )
    target_release = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )
    has_workaround = models.BooleanField(default=False)
    workaround = models.TextField(
        blank=True,
        default="",
    )

    # Workflow
    status = models.IntegerField(
        choices=BugStatus,
        default=BugStatus.NEW,
    )
    resolution = models.IntegerField(
        choices=BugResolution,
        null=True,
        blank=True,
    )
    duplicate_of = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        related_name="duplicates",
        null=True,
        blank=True,
    )
    root_cause = models.TextField(
        blank=True,
        default="",
    )
    fix_description = models.TextField(
        blank=True,
        default="",
    )
    fix_link = models.URLField(
        max_length=500,
        blank=True,
        default="",
    )

    # Filled in by the server when the status changes, so reports can show how long bugs take
    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="%(class)s_verified_by",
        null=True,
        blank=True,
    )
    verified_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    closed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    def __str__(self) -> str:
        return f"{self.number}: {self.title}"

    class Meta:
        """Meta-definition for Bug table."""

        constraints = [
            models.UniqueConstraint(
                fields=["product", "number"],
                name="unique_bug_number_in_product",
            ),
        ]


class BugTestCaseResult(CommonInfo):
    """
    Class containing fields for the results where a bug was found.

    The result has to be in a test run of the bug's product. Through it, the bug is linked to the test run, the test
    case and the requirements it covers. Removing a link marks the row as deleted, so there can only be one row that
    is not deleted for each pair.
    """

    id = models.BigAutoField(primary_key=True)
    bug = models.ForeignKey(
        Bug,
        on_delete=models.CASCADE,
    )
    test_case_result = models.ForeignKey(
        "TestCaseResult",
        on_delete=models.CASCADE,
    )

    class Meta:
        """Meta-definition for BugTestCaseResult table."""

        verbose_name_plural = "Bug Test Case Results"
        constraints = [
            models.UniqueConstraint(
                fields=["bug", "test_case_result"],
                condition=models.Q(is_deleted=False),
                name="unique_live_bug_test_case_result",
            ),
        ]
