from uuid import UUID

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from Bathynomus.models.test_case.folder import Folder
from Bathynomus.models.test_case.test_case import TestCase
from Bathynomus.models.test_case.test_case_step import TestCaseStep
from Bathynomus.models.test_case.test_case_version import TestCaseVersion
from Bathynomus.serializers.test_case_serializer import (
    NewTestCaseSerializer,
    TestCaseSerializer,
    TestCaseStepSerializer,
    TestCaseVersionSerializer,
    TestCaseVersionSummarySerializer,
    UpdateTestCaseSerializer,
)
from Bathynomus.utils.api.check_product_level import check_product_level
from Bathynomus.utils.api.conflict import Conflict
from Bathynomus.utils.enums.permission_enum import PermissionLevel

# What makes up a version, together with the steps. Changing any of these creates a new version
VERSION_FIELDS = ("title", "preconditions", "priority", "automation_status")


class TestCaseService:
    """
    Service to help create, read, update, and delete test cases

    A version is never changed after it has been created. Test results point at the version that was run, so they
    keep showing what was really tested.
    """

    def __init__(self, user: User):
        self.user = user

    def get_list(self, product_id: UUID, folder_id: UUID | None = None, search: str = "") -> QuerySet[TestCase]:
        """Get the test cases of a product, or only the ones directly inside a folder"""
        check_product_level(self.user, "test_case", ("product", product_id), PermissionLevel.READ_ONLY)

        test_cases = TestCase.objects.filter(
            product_id=product_id,
            is_deleted=False,
        ).select_related(
            "current_version",
        ).order_by("current_version__title", "pk")
        if folder_id is not None:
            test_cases = test_cases.filter(folder_id=folder_id)
        if search:
            test_cases = test_cases.filter(current_version__title__icontains=search)
        return test_cases

    def retrieve(self, test_case_id: UUID | str) -> dict:
        test_case = TestCase.objects.select_related(
            "current_version__creation_user",
        ).get(pk=test_case_id, is_deleted=False)
        return TestCaseSerializer(test_case).data

    def create(self, data: dict) -> dict:
        serializer = NewTestCaseSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        content = serializer.validated_data
        folder_id = content.pop("folder")
        product_id, _ = check_product_level(
            self.user, "test_case", ("folder", folder_id), PermissionLevel.ADD_AND_EDIT,
        )

        with transaction.atomic():
            test_case = TestCase.objects.create(
                product_id=product_id,
                folder=self._get_folder(folder_id, product_id),
                creation_user=self.user,
                change_user=self.user,
            )
            self._create_version(test_case, 1, content.pop("steps"), content)

        return self.retrieve(test_case.pk)

    def update(self, test_case_id: UUID | str, data: dict) -> dict:
        """Move a test case, or change what is in it - which creates a new version"""
        serializer = UpdateTestCaseSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        changes = serializer.validated_data
        change_note = changes.pop("change_note", "")
        version_number = changes.pop("version_number", None)
        folder_id = changes.pop("folder", None)
        if changes and version_number is None:
            raise ValidationError({"version_number": ["This field is required."]})

        with transaction.atomic():
            test_case = TestCase.objects.select_for_update().get(pk=test_case_id, is_deleted=False)
            if folder_id is not None:
                test_case.folder = self._get_folder(folder_id, test_case.product_id)

            if changes:
                self._update_content(test_case, version_number, changes, change_note)

            test_case.change_user = self.user
            test_case.save()

        return self.retrieve(test_case_id)

    def delete(self, test_case_id: UUID | str) -> None:
        TestCase.objects.filter(pk=test_case_id).update(
            is_deleted=True,
            change_user=self.user,
            date_modified=timezone.now(),
        )

    @staticmethod
    def get_versions(test_case_id: UUID | str) -> list[dict]:
        """Get the history of a test case, newest first"""
        versions = TestCaseVersion.objects.filter(
            test_case_id=test_case_id,
            is_deleted=False,
        ).select_related("creation_user").order_by("-version_number")
        return TestCaseVersionSummarySerializer(versions, many=True).data

    @staticmethod
    def get_version(test_case_id: UUID | str, version_id: UUID | str) -> dict:
        version = TestCaseVersion.objects.filter(
            pk=version_id,
            test_case_id=test_case_id,
            is_deleted=False,
        ).select_related("creation_user").first()
        if version is None:
            raise NotFound
        return TestCaseVersionSerializer(version).data

    @staticmethod
    def _get_folder(folder_id: UUID, product_id: UUID) -> Folder:
        """Get the folder for a test case, and lock it so it can not be deleted at the same time"""
        folder = Folder.objects.select_for_update().filter(
            pk=folder_id,
            product_id=product_id,
            is_deleted=False,
        ).first()
        if folder is None:
            raise ValidationError({"folder": ["This folder is not in the same product."]})
        return folder

    def _update_content(self, test_case: TestCase, version_number: int, changes: dict, change_note: str) -> None:
        """Create a new version, unless everything is still the same"""
        current = test_case.current_version
        if version_number != current.version_number:
            raise Conflict("Somebody else has changed this test case.")

        old_content = {field: getattr(current, field) for field in VERSION_FIELDS}
        old_steps = [
            dict(step) for step in TestCaseStepSerializer(
                current.testcasestep_set.filter(is_deleted=False).order_by("step_order"), many=True,
            ).data
        ]
        # A step without an expected result is the same as one with an empty one
        steps = [{"expected_result": "", **step} for step in changes.pop("steps", old_steps)]
        content = {**old_content, **changes}
        if content == old_content and steps == old_steps:
            return

        try:
            self._create_version(
                test_case, current.version_number + 1, steps, {**content, "change_note": change_note},
            )
        except IntegrityError as exc:
            # Not every database can lock the test case, but none can have the same version number twice
            raise Conflict("Somebody else has changed this test case.") from exc

    def _create_version(self, test_case: TestCase, version_number: int, steps: list[dict], content: dict) -> None:
        users = {"creation_user": self.user, "change_user": self.user}
        with transaction.atomic():
            version = TestCaseVersion.objects.create(
                test_case=test_case,
                version_number=version_number,
                **content,
                **users,
            )
            TestCaseStep.objects.bulk_create([
                TestCaseStep(version=version, step_order=order, **step, **users)
                for order, step in enumerate(steps, start=1)
            ])
            test_case.current_version = version
            test_case.save()
