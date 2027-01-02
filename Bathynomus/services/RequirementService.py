from uuid import UUID

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import OuterRef, Q, QuerySet, Subquery
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from Bathynomus.models.object_assignment.object_assignment import ObjectAssignment
from Bathynomus.models.product import Product
from Bathynomus.models.requirement.requirement import Requirement, RequirementTestCase
from Bathynomus.models.test_case.test_case import TestCase
from Bathynomus.models.test_case.test_case_result import TestCaseResult
from Bathynomus.serializers.requirement_serializer import ChangeRequirementSerializer, RequirementSerializer
from Bathynomus.services.BugService import BugService
from Bathynomus.utils.api.get_summary import get_summary
from Bathynomus.utils.api.get_user_level import get_user_groups, get_user_level
from Bathynomus.utils.api.get_user_name import get_user_name
from Bathynomus.utils.enums.permission_enum import PermissionLevel
from Bathynomus.utils.enums.status_enum import TestRunStatus


class RequirementService:
    """
    Service to help create, read, update, and delete the requirements of a product

    A requirement is covered by test cases of the same product. How well it works comes from the last result of each
    of those test cases, in any test run the user can read. A test case that has no result there counts as not run.

    The views check the user's permission on the requirement. Everybody who can read a requirement can also read the
    titles of the test cases that cover it.
    """

    def __init__(self, user: User):
        self.user = user

    @staticmethod
    def get_product(product_id: UUID | str) -> dict:
        return Product.objects.values("id", "title").get(pk=product_id)

    @staticmethod
    def get_list(product_id: UUID | str, search: str = "", status: int | None = None) -> QuerySet[Requirement]:
        requirements = Requirement.objects.filter(
            product_id=product_id,
            is_deleted=False,
        ).select_related("creation_user").order_by("title", "pk")
        if search:
            requirements = requirements.filter(title__icontains=search)
        if status is not None:
            requirements = requirements.filter(status=status)
        return requirements

    def serialize_list(self, requirements: list[Requirement]) -> list[dict]:
        """Turn the requirements from get_list into data, with how well each one is covered"""
        test_cases = self._get_test_cases([requirement.pk for requirement in requirements])
        last_results = self._get_last_results([test_case.pk for cases in test_cases.values() for test_case in cases])

        return [
            {
                **RequirementSerializer(requirement).data,
                "coverage": self._get_coverage(test_cases.get(requirement.pk, []), last_results),
            }
            for requirement in requirements
        ]

    def retrieve(self, requirement_id: UUID | str) -> dict:
        """Get a requirement with the test cases that cover it, and the last result of each one"""
        requirement = Requirement.objects.select_related("creation_user", "product").get(
            pk=requirement_id, is_deleted=False,
        )
        test_cases = self._get_test_cases([requirement.pk]).get(requirement.pk, [])
        last_results = self._get_last_results([test_case.pk for test_case in test_cases])

        return {
            **RequirementSerializer(requirement).data,
            "product_title": requirement.product.title,
            "coverage": self._get_coverage(test_cases, last_results),
            "bugs": BugService(self.user).get_for_test_cases([test_case.pk for test_case in test_cases]),
            "test_cases": [
                {
                    "id": test_case.pk,
                    "title": test_case.current_version.title,
                    "priority": test_case.current_version.priority,
                    "automation_status": test_case.current_version.automation_status,
                    "version_number": test_case.current_version.version_number,
                    "last_result": self._serialize_result(last_results.get(test_case.pk)),
                }
                for test_case in test_cases
            ],
        }

    def create(self, product_id: UUID | str, data: dict) -> dict:
        serializer = ChangeRequirementSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        test_case_ids = set(serializer.validated_data.pop("test_cases", []))

        with transaction.atomic():
            requirement = serializer.save(product_id=product_id, creation_user=self.user, change_user=self.user)
            self._set_test_cases(requirement, test_case_ids)

        return self.retrieve(requirement.pk)

    def update(self, requirement_id: UUID | str, data: dict) -> dict:
        """Change the details, and the test cases that cover the requirement when they are sent"""
        with transaction.atomic():
            # Locked, so two changes to the coverage at the same time can not both add the same test case
            requirement = Requirement.objects.select_for_update().get(pk=requirement_id, is_deleted=False)
            serializer = ChangeRequirementSerializer(requirement, data=data, partial=True)
            serializer.is_valid(raise_exception=True)
            test_case_ids = serializer.validated_data.pop("test_cases", None)

            serializer.save(change_user=self.user)
            if test_case_ids is not None:
                self._set_test_cases(requirement, set(test_case_ids))

        return self.retrieve(requirement_id)

    def delete(self, requirement_id: UUID | str) -> None:
        Requirement.objects.filter(pk=requirement_id).update(
            is_deleted=True,
            change_user=self.user,
            date_modified=timezone.now(),
        )

    @staticmethod
    def _get_test_cases(requirement_ids: list[UUID]) -> dict[UUID, list[TestCase]]:
        """Get the live test cases that cover each requirement, by title"""
        links = RequirementTestCase.objects.filter(
            requirement_id__in=requirement_ids,
            is_deleted=False,
            test_case__is_deleted=False,
            test_case__folder__is_deleted=False,
            test_case__current_version__isnull=False,
        ).select_related("test_case__current_version").order_by("test_case__current_version__title", "test_case_id")

        test_cases: dict[UUID, list[TestCase]] = {}
        for link in links:
            test_cases.setdefault(link.requirement_id, []).append(link.test_case)
        return test_cases

    def _get_last_results(self, test_case_ids: list[UUID]) -> dict[UUID, TestCaseResult]:
        """Get the last finished result of each test case, from the test runs the user can read"""
        if not test_case_ids:
            return {}

        readable_products = ObjectAssignment.objects.filter(
            is_deleted=False,
            group_id__in=get_user_groups(self.user).filter(
                permission_set__test_run__gte=PermissionLevel.READ_ONLY,
            ).values("group_id"),
        ).values("product_id")
        last_result = TestCaseResult.objects.filter(
            test_case_version__test_case=OuterRef("pk"),
            is_deleted=False,
            executed_at__isnull=False,
            test_run__is_deleted=False,
            test_run__product__is_deleted=False,
            test_run__product_id__in=readable_products,
        ).order_by("-executed_at", "-pk").values("pk")[:1]

        result_ids = TestCase.objects.filter(pk__in=test_case_ids).annotate(
            last_result=Subquery(last_result),
        ).filter(last_result__isnull=False).values_list("last_result", flat=True)

        return {
            result.test_case_version.test_case_id: result
            for result in TestCaseResult.objects.filter(pk__in=list(result_ids)).select_related(
                "executed_by", "test_case_version", "test_run",
            )
        }

    @staticmethod
    def _get_coverage(test_cases: list[TestCase], last_results: dict[UUID, TestCaseResult]) -> dict:
        """The figures of a requirement, the same as for a test run, with the last result of each test case"""
        counts: dict[int, int] = {}
        for test_case in test_cases:
            result = last_results.get(test_case.pk)
            status = TestRunStatus.NOT_RUN if result is None else result.status
            counts[status] = counts.get(status, 0) + 1
        return get_summary(counts)

    @staticmethod
    def _serialize_result(result: TestCaseResult | None) -> dict | None:
        if result is None:
            return None

        return {
            "id": result.pk,
            "status": result.status,
            "executed_by": get_user_name(result.executed_by),
            "executed_at": result.executed_at,
            "version_number": result.test_case_version.version_number,
            "test_run": {
                "id": result.test_run.pk,
                "product": result.test_run.product_id,
                "title": result.test_run.title,
            },
        }

    def _set_test_cases(self, requirement: Requirement, test_case_ids: set[UUID]) -> None:
        """Make these test cases, and only these, cover the requirement"""
        current = set(RequirementTestCase.objects.filter(
            requirement=requirement,
            is_deleted=False,
        ).values_list("test_case_id", flat=True))
        added = test_case_ids - current
        self._check_test_cases(requirement.product_id, added)

        RequirementTestCase.objects.filter(
            Q(test_case_id__in=current - test_case_ids),
            requirement=requirement,
            is_deleted=False,
        ).update(is_deleted=True, change_user=self.user, date_modified=timezone.now())
        RequirementTestCase.objects.bulk_create([
            RequirementTestCase(
                requirement=requirement,
                test_case_id=test_case_id,
                creation_user=self.user,
                change_user=self.user,
            )
            for test_case_id in added
        ])

    def _check_test_cases(self, product_id: UUID, test_case_ids: set[UUID]) -> None:
        """Check that every new test case exists in the same product, and that the user can read it"""
        if not test_case_ids:
            return

        found = TestCase.objects.filter(
            pk__in=test_case_ids,
            product_id=product_id,
            is_deleted=False,
            folder__is_deleted=False,
            current_version__isnull=False,
        ).count()
        can_read = (get_user_level(self.user, "test_case", product_id) or 0) >= PermissionLevel.READ_ONLY
        if found != len(test_case_ids) or not can_read:
            raise ValidationError({
                "test_cases": [
                    "One or more of these test cases do not exist anymore, are in another product, or you can not "
                    "read them.",
                ],
            })
