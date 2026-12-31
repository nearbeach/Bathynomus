from uuid import UUID

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count, Q, QuerySet
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from Bathynomus.models.product import Product
from Bathynomus.models.test_case.test_case import TestCase
from Bathynomus.models.test_case.test_case_result import TestCaseResult
from Bathynomus.models.test_run.test_run import TestRun
from Bathynomus.serializers.test_run_serializer import (
    NewTestRunSerializer,
    TestCaseResultListSerializer,
    TestCaseResultSerializer,
    TestRunSerializer,
)
from Bathynomus.utils.api.get_summary import FINISHED_STATUSES, get_summary
from Bathynomus.utils.api.get_user_level import get_user_level
from Bathynomus.utils.enums.permission_enum import PermissionLevel
from Bathynomus.utils.enums.status_enum import TestRunStatus


class TestRunService:
    """
    Service to help create, read, update, and delete test runs, and record their results

    A test run points at the version each test case had when the run was created. Versions never change, so later
    edits to a test case can not change what a test run says was tested.

    The views check the user's permission on the product of the test run. Everybody who can read a test run can also
    read the versions in it, including those from another product.
    """

    def __init__(self, user: User):
        self.user = user

    @staticmethod
    def get_product(product_id: UUID | str) -> dict:
        return Product.objects.values("id", "title").get(pk=product_id)

    @staticmethod
    def get_list(product_id: UUID | str) -> QuerySet[TestRun]:
        """Get the test runs of a product, newest first, with the number of test cases for each status"""
        return TestRun.objects.filter(
            product_id=product_id,
            is_deleted=False,
        ).select_related("creation_user").annotate(**{
            f"status_{status.value}": Count(
                "testcaseresult",
                filter=Q(testcaseresult__is_deleted=False, testcaseresult__status=status),
            )
            for status in TestRunStatus
        }).order_by("-date_created", "pk")

    @staticmethod
    def serialize_list(test_runs: list[TestRun]) -> list[dict]:
        """Turn the test runs from get_list into data, with their figures"""
        return [
            {
                **TestRunSerializer(test_run).data,
                "summary": get_summary({
                    status.value: getattr(test_run, f"status_{status.value}") for status in TestRunStatus
                }),
            }
            for test_run in test_runs
        ]

    @staticmethod
    def get_results(test_run_id: UUID | str) -> QuerySet[TestCaseResult]:
        """Get the results of a test run, in the order they are worked through"""
        return TestCaseResult.objects.filter(
            test_run_id=test_run_id,
            is_deleted=False,
        ).select_related(
            "executed_by", "test_case_version",
        ).order_by("test_case_version__title", "pk")

    def retrieve(self, test_run_id: UUID | str) -> dict:
        """Get a test run with its results and figures"""
        test_run = TestRun.objects.select_related("creation_user", "product").get(pk=test_run_id, is_deleted=False)
        results = list(self.get_results(test_run_id))
        counts = {}
        for result in results:
            counts[result.status] = counts.get(result.status, 0) + 1

        return {
            **TestRunSerializer(test_run).data,
            "product_title": test_run.product.title,
            "summary": get_summary(counts),
            "results": TestCaseResultListSerializer(results, many=True).data,
        }

    def create(self, product_id: UUID | str, data: dict) -> dict:
        """Create a test run with the current version of each test case"""
        serializer = NewTestRunSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        test_case_ids = set(serializer.validated_data.pop("test_cases"))
        users = {"creation_user": self.user, "change_user": self.user}

        with transaction.atomic():
            test_cases = list(TestCase.objects.filter(
                pk__in=test_case_ids,
                is_deleted=False,
                folder__is_deleted=False,
                product__is_deleted=False,
                current_version__isnull=False,
            ))
            self._check_test_cases(test_cases, test_case_ids)

            test_run = serializer.save(product_id=product_id, **users)
            TestCaseResult.objects.bulk_create([
                TestCaseResult(test_run=test_run, test_case_version_id=test_case.current_version_id, **users)
                for test_case in test_cases
            ])

        return self.retrieve(test_run.pk)

    def update(self, test_run_id: UUID | str, data: dict) -> dict:
        serializer = TestRunSerializer(
            TestRun.objects.get(pk=test_run_id, is_deleted=False),
            data=data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(change_user=self.user)
        return self.retrieve(test_run_id)

    def delete(self, test_run_id: UUID | str) -> None:
        TestRun.objects.filter(pk=test_run_id).update(
            is_deleted=True,
            change_user=self.user,
            date_modified=timezone.now(),
        )

    @staticmethod
    def retrieve_result(result_id: UUID | str) -> dict:
        result = TestCaseResult.objects.select_related(
            "executed_by", "test_case_version__creation_user",
        ).get(pk=result_id, is_deleted=False)
        return TestCaseResultSerializer(result).data

    def update_result(self, result_id: UUID | str, data: dict, user_level: int) -> dict:
        """Record the status and the notes. Anything left out stays as it is"""
        with transaction.atomic():
            result = TestCaseResult.objects.select_for_update().get(pk=result_id, is_deleted=False)
            serializer = TestCaseResultSerializer(result, data=data, partial=True)
            serializer.is_valid(raise_exception=True)

            changes = {"change_user": self.user}
            new_status = serializer.validated_data.get("status", result.status)
            if new_status != result.status:
                # A user who is only here for the notes, see test_run_note in the permission set
                if user_level < PermissionLevel.EDIT_ONLY:
                    raise PermissionDenied
                is_finished = new_status in FINISHED_STATUSES
                changes["executed_by"] = self.user if is_finished else None
                changes["executed_at"] = timezone.now() if is_finished else None

            serializer.save(**changes)

        return self.retrieve_result(result_id)

    def _check_test_cases(self, test_cases: list[TestCase], test_case_ids: set[UUID]) -> None:
        """Check that every test case exists, and is in a product where the user can read the test cases"""
        readable = {
            product_id
            for product_id in {test_case.product_id for test_case in test_cases}
            if (get_user_level(self.user, "test_case", product_id) or 0) >= PermissionLevel.READ_ONLY
        }
        if len(test_cases) != len(test_case_ids) or any(
            test_case.product_id not in readable for test_case in test_cases
        ):
            raise ValidationError({
                "test_cases": ["One or more of these test cases do not exist anymore, or you can not read them."],
            })
