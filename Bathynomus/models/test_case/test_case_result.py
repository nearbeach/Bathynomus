from django.db import models
from django.conf import settings

from Bathynomus.models.abstraction.common_abstractions import CommonInfo
from Bathynomus.utils.enums.status_enum import TestRunStatus

import uuid


class TestCaseResult(CommonInfo):
    """
    Class containing fields for Test Case Results.

    executed_by and executed_at stay empty until the test case has been run.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    test_run = models.ForeignKey(
        "TestRun",
        on_delete=models.CASCADE,
    )
    test_case_version = models.ForeignKey(
        "TestCaseVersion",
        on_delete=models.CASCADE,
    )
    status = models.IntegerField(
        choices=TestRunStatus,
        default=TestRunStatus.NOT_RUN,
    )
    notes = models.TextField(
        blank=True,
        default="",
    )
    executed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="%(class)s_executed_by",
        null=True,
        blank=True,
    )
    executed_at = models.DateTimeField(
        null=True,
        blank=True,
    )
