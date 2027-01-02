from uuid import UUID

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Max, Q, QuerySet
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from Bathynomus.models.bug.bug import Bug, BugTestCaseResult
from Bathynomus.models.object_assignment.object_assignment import ObjectAssignment
from Bathynomus.models.product import Product
from Bathynomus.models.test_case.test_case_result import TestCaseResult
from Bathynomus.models.user import UserGroup
from Bathynomus.serializers.bug_serializer import BugListSerializer, BugSerializer, ChangeBugSerializer
from Bathynomus.utils.api.conflict import Conflict
from Bathynomus.utils.api.get_user_level import get_user_groups, get_user_level
from Bathynomus.utils.api.get_user_name import get_user_name
from Bathynomus.utils.enums.bug_enum import BugResolution, BugStatus
from Bathynomus.utils.enums.permission_enum import PermissionLevel


class BugService:
    """
    Service to help create, read, update, and delete the bugs of a product

    A bug can be linked to the results where it was found. Those have to be in test runs of the same product. Through
    them, requirements and test runs can show their bugs.

    The workflow has a few rules, checked here:
    - From Resolved on, a bug needs a resolution. Before that it has none.
    - A duplicate needs the bug it is a duplicate of.
    - The server fills in when a bug was resolved, verified and closed, and who verified it. Moving a bug back clears
      them again.

    The views check the user's permission on the bug.
    """

    def __init__(self, user: User):
        self.user = user

    @staticmethod
    def get_product(product_id: UUID | str) -> dict:
        return Product.objects.values("id", "title").get(pk=product_id)

    @staticmethod
    def get_assignees(product_id: UUID | str) -> list[dict]:
        """The people a bug of this product can be given to: everybody who can change its bugs"""
        memberships = UserGroup.objects.filter(
            is_deleted=False,
            group__is_deleted=False,
            permission_set__is_deleted=False,
            permission_set__bug__gte=PermissionLevel.EDIT_ONLY,
            username__is_active=True,
            group_id__in=ObjectAssignment.objects.filter(
                is_deleted=False,
                group_id__isnull=False,
                product_id=product_id,
            ).values("group_id"),
        ).select_related("username")

        users = {membership.username.pk: membership.username for membership in memberships}
        return sorted(
            ({"id": user.pk, "name": get_user_name(user)} for user in users.values()),
            key=lambda assignee: (assignee["name"].lower(), assignee["id"]),
        )

    @staticmethod
    def get_list(
        product_id: UUID | str,
        search: str = "",
        status: int | str | None = None,
        severity: int | None = None,
        assigned_to: str | None = None,
    ) -> QuerySet[Bug]:
        """Get the bugs of a product, newest first. The search looks at the title, and the number"""
        bugs = Bug.objects.filter(
            product_id=product_id,
            is_deleted=False,
        ).select_related("assigned_to").order_by("-number")
        if search:
            by_number = Q(number=int(search.lstrip("#"))) if search.lstrip("#").isdigit() else Q()
            bugs = bugs.filter(Q(title__icontains=search) | by_number)
        if status == "open":
            bugs = bugs.filter(status__lt=BugStatus.RESOLVED)
        elif status is not None:
            bugs = bugs.filter(status=status)
        if severity is not None:
            bugs = bugs.filter(severity=severity)
        if assigned_to == "none":
            bugs = bugs.filter(assigned_to__isnull=True)
        elif assigned_to is not None:
            bugs = bugs.filter(assigned_to_id=int(assigned_to))
        return bugs

    @staticmethod
    def serialize_list(bugs: list[Bug]) -> list[dict]:
        return BugListSerializer(bugs, many=True).data

    def retrieve(self, bug_id: UUID | str) -> dict:
        """Get a bug with the results where it was found, and the people it can be given to"""
        bug = Bug.objects.select_related(
            "assigned_to", "creation_user", "duplicate_of", "product", "verified_by",
        ).get(pk=bug_id, is_deleted=False)
        links = BugTestCaseResult.objects.filter(
            bug=bug,
            is_deleted=False,
            test_case_result__is_deleted=False,
            test_case_result__test_run__is_deleted=False,
        ).select_related(
            "test_case_result__test_case_version", "test_case_result__test_run",
        ).order_by("test_case_result__test_run__date_created", "test_case_result__test_case_version__title", "pk")

        return {
            **BugSerializer(bug).data,
            "product_title": bug.product.title,
            "assignees": self.get_assignees(bug.product_id),
            "test_case_results": [
                {
                    "id": link.test_case_result.pk,
                    "status": link.test_case_result.status,
                    "executed_at": link.test_case_result.executed_at,
                    "test_case": link.test_case_result.test_case_version.test_case_id,
                    "title": link.test_case_result.test_case_version.title,
                    "version_number": link.test_case_result.test_case_version.version_number,
                    "test_run": {
                        "id": link.test_case_result.test_run.pk,
                        "title": link.test_case_result.test_run.title,
                    },
                }
                for link in links
            ],
        }

    def create(self, product_id: UUID | str, data: dict) -> dict:
        serializer = ChangeBugSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        changes = dict(serializer.validated_data)
        result_ids = changes.pop("test_case_results", [])
        changes.pop("expected_status", None)

        with transaction.atomic():
            # Locked, so two bugs created at the same time can not get the same number
            product = Product.objects.select_for_update().get(pk=product_id)
            last_number = Bug.objects.filter(product=product).aggregate(number=Max("number"))["number"] or 0
            bug = Bug(product=product, number=last_number + 1, creation_user=self.user, change_user=self.user)
            self._apply(bug, changes, None)
            bug.save()
            self._set_results(bug, set(result_ids))

        return self.retrieve(bug.pk)

    def update(self, bug_id: UUID | str, data: dict) -> dict:
        """Change the bug. Anything left out stays as it is"""
        with transaction.atomic():
            bug = Bug.objects.select_for_update().get(pk=bug_id, is_deleted=False)
            serializer = ChangeBugSerializer(bug, data=data, partial=True)
            serializer.is_valid(raise_exception=True)
            changes = dict(serializer.validated_data)
            result_ids = changes.pop("test_case_results", None)
            expected_status = changes.pop("expected_status", None)

            if (
                "status" in changes and changes["status"] != bug.status
                and expected_status is not None and expected_status != bug.status
            ):
                raise Conflict("Somebody else has changed the status of this bug.")

            self._apply(bug, changes, bug.status)
            bug.change_user = self.user
            bug.save()
            if result_ids is not None:
                self._set_results(bug, set(result_ids))

        return self.retrieve(bug_id)

    def delete(self, bug_id: UUID | str) -> None:
        Bug.objects.filter(pk=bug_id).update(
            is_deleted=True,
            change_user=self.user,
            date_modified=timezone.now(),
        )

    def get_for_result(self, result_id: UUID | str, product_id: UUID | str) -> dict:
        """The bugs found in a result, and the user's level for bugs, so the result page knows what to offer"""
        bug_level = get_user_level(self.user, "bug", product_id) or 0
        if bug_level < PermissionLevel.READ_ONLY:
            return {"bugs": [], "bug_level": bug_level}

        bugs = Bug.objects.filter(
            is_deleted=False,
            bugtestcaseresult__is_deleted=False,
            bugtestcaseresult__test_case_result_id=result_id,
        ).order_by("number")
        return {"bugs": [self._serialize_short(bug) for bug in bugs], "bug_level": bug_level}

    def get_for_test_cases(self, test_case_ids: list[UUID]) -> list[dict]:
        """The bugs found in any result of these test cases, from the products where the user can read bugs"""
        if not test_case_ids:
            return []

        readable_products = ObjectAssignment.objects.filter(
            is_deleted=False,
            group_id__in=get_user_groups(self.user).filter(
                permission_set__bug__gte=PermissionLevel.READ_ONLY,
            ).values("group_id"),
        ).values("product_id")
        links = BugTestCaseResult.objects.filter(
            is_deleted=False,
            bug__is_deleted=False,
            bug__product__is_deleted=False,
            bug__product_id__in=readable_products,
            test_case_result__is_deleted=False,
            test_case_result__test_run__is_deleted=False,
            test_case_result__test_case_version__test_case_id__in=test_case_ids,
        ).select_related("bug").order_by("bug__status", "-bug__number", "bug_id")

        bugs = {link.bug_id: link.bug for link in links}
        return [self._serialize_short(bug) for bug in bugs.values()]

    @staticmethod
    def _serialize_short(bug: Bug) -> dict:
        return {
            "id": bug.pk,
            "product": bug.product_id,
            "number": bug.number,
            "title": bug.title,
            "status": bug.status,
            "severity": bug.severity,
        }

    def _apply(self, bug: Bug, changes: dict, old_status: int | None) -> None:
        """Put the changes on the bug, and follow the rules of the workflow"""
        assigned_to = changes.pop("assigned_to", ...)
        duplicate_of = changes.pop("duplicate_of", ...)
        for field, value in changes.items():
            setattr(bug, field, value)

        # Only a new person is checked, so the details can still be saved after the assignee lost access
        if assigned_to is not ... and assigned_to != bug.assigned_to_id:
            self._check_assignee(bug.product_id, assigned_to)
            bug.assigned_to_id = assigned_to
        if duplicate_of is not ...:
            bug.duplicate_of = None if duplicate_of is None else self._get_original(bug, duplicate_of)

        if bug.status < BugStatus.RESOLVED:
            bug.resolution = None
        elif bug.resolution is None:
            raise ValidationError({"resolution": ["Say why the bug is resolved."]})

        if bug.resolution != BugResolution.DUPLICATE:
            bug.duplicate_of = None
        elif bug.duplicate_of is None:
            raise ValidationError({"duplicate_of": ["Give the number of the bug this one is a duplicate of."]})

        self._set_dates(bug, old_status)

    def _set_dates(self, bug: Bug, old_status: int | None) -> None:
        """When the bug was resolved, verified and closed. Each one is cleared when the bug moves back"""
        now = timezone.now()
        was = BugStatus.NEW if old_status is None else old_status

        if bug.status < BugStatus.RESOLVED:
            bug.resolved_at = None
        elif was < BugStatus.RESOLVED or bug.resolved_at is None:
            bug.resolved_at = now

        # Closing a bug straight away, e.g. as Won't Fix, does not make it verified
        if bug.status < BugStatus.VERIFIED:
            bug.verified_by, bug.verified_at = None, None
        elif bug.status == BugStatus.VERIFIED and was != BugStatus.VERIFIED:
            bug.verified_by, bug.verified_at = self.user, now

        if bug.status != BugStatus.CLOSED:
            bug.closed_at = None
        elif was != BugStatus.CLOSED or bug.closed_at is None:
            bug.closed_at = now

    def _check_assignee(self, product_id: UUID, user_id: int | None) -> None:
        if user_id is not None and user_id not in {assignee["id"] for assignee in self.get_assignees(product_id)}:
            raise ValidationError({"assigned_to": ["This person can not change the bugs of this product."]})

    @staticmethod
    def _get_original(bug: Bug, number: int) -> Bug:
        """Get the bug with this number in the same product, which this one is a duplicate of"""
        original = Bug.objects.filter(product_id=bug.product_id, number=number, is_deleted=False).first()
        if original is None or original.pk == bug.pk:
            raise ValidationError({"duplicate_of": ["There is no other bug with this number in this product."]})
        return original

    def _set_results(self, bug: Bug, result_ids: set[UUID]) -> None:
        """Link the bug to these results, and only these"""
        current = set(BugTestCaseResult.objects.filter(
            bug=bug,
            is_deleted=False,
        ).values_list("test_case_result_id", flat=True))
        added = result_ids - current
        self._check_results(bug.product_id, added)

        BugTestCaseResult.objects.filter(
            test_case_result_id__in=current - result_ids,
            bug=bug,
            is_deleted=False,
        ).update(is_deleted=True, change_user=self.user, date_modified=timezone.now())
        BugTestCaseResult.objects.bulk_create([
            BugTestCaseResult(bug=bug, test_case_result_id=result_id, creation_user=self.user, change_user=self.user)
            for result_id in added
        ])

    def _check_results(self, product_id: UUID, result_ids: set[UUID]) -> None:
        """Check that every new result is in a test run of the same product, and that the user can read it"""
        if not result_ids:
            return

        found = TestCaseResult.objects.filter(
            pk__in=result_ids,
            is_deleted=False,
            test_run__is_deleted=False,
            test_run__product_id=product_id,
        ).count()
        can_read = (get_user_level(self.user, "test_run", product_id) or 0) >= PermissionLevel.READ_ONLY
        if found != len(result_ids) or not can_read:
            raise ValidationError({
                "test_case_results": [
                    "One or more of these results do not exist anymore, are in another product, or you can not read "
                    "them.",
                ],
            })
