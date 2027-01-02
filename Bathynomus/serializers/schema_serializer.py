"""
Serializers that only describe answers, for the api documentation

The services build most answers as dicts, from a serializer and some more fields. These say what is in them. Nothing
uses them to read or write data, so a change to an answer has to be made here too. test_schema.py checks the most
important ones against real answers.
"""

from drf_spectacular.utils import OpenApiResponse, extend_schema_serializer
from rest_framework import serializers

from Bathynomus.serializers.bug_serializer import BugListSerializer, BugSerializer
from Bathynomus.serializers.folder_serializer import FolderSerializer
from Bathynomus.serializers.product_serializer import ProductSerializer
from Bathynomus.serializers.requirement_serializer import RequirementSerializer
from Bathynomus.serializers.test_case_serializer import TestCaseSerializer, TestCaseVersionSummarySerializer
from Bathynomus.serializers.test_run_serializer import (
    TestCaseResultListSerializer,
    TestCaseResultSerializer,
    TestRunSerializer,
)
from Bathynomus.utils.enums.automation_enum import AutomationStatus
from Bathynomus.utils.enums.bug_enum import BugSeverity, BugStatus
from Bathynomus.utils.enums.permission_enum import PermissionLevel
from Bathynomus.utils.enums.priority_enum import ObjectPriority
from Bathynomus.utils.enums.status_enum import TestRunStatus


class ErrorSerializer(serializers.Serializer):
    detail = serializers.CharField(help_text="What went wrong")


def conflict(description: str) -> OpenApiResponse:
    """The answer 409, when something clashes with what is saved"""
    return OpenApiResponse(ErrorSerializer, description=description)


def _user_level(help_text="Your permission level for this object, so you know what you can do with it"):
    return serializers.ChoiceField(choices=PermissionLevel.choices, help_text=help_text)


# Already a whole page, so drf-spectacular must not put it in a page of its own
@extend_schema_serializer(many=False)
class _PageSerializer(serializers.Serializer):
    """The fields every page of a list has"""

    count = serializers.IntegerField(help_text="How many there are in all the pages")
    next = serializers.URLField(allow_null=True, help_text="The next page, or null on the last page")
    previous = serializers.URLField(allow_null=True, help_text="The page before, or null on the first page")


class ProductTitleSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()


class SummarySerializer(serializers.Serializer):
    """The figures of a test run, or of the test cases that cover a requirement"""

    counts = serializers.DictField(
        child=serializers.IntegerField(),
        help_text="How many test cases have each result status. The keys are the statuses, as text",
    )
    total = serializers.IntegerField()
    finished = serializers.IntegerField(help_text="How many are passed, failed, blocked or skipped")
    progress = serializers.FloatField(
        allow_null=True, help_text="Finished out of total, as a percentage rounded down. Null when there are none",
    )
    pass_rate = serializers.FloatField(
        allow_null=True, help_text="Passed out of finished, as a percentage rounded down. Null when none are finished",
    )


class BugLinkSerializer(serializers.Serializer):
    """A bug, as a result or a requirement shows it"""

    id = serializers.UUIDField()
    product = serializers.UUIDField()
    number = serializers.IntegerField()
    title = serializers.CharField()
    status = serializers.ChoiceField(choices=BugStatus.choices)
    severity = serializers.ChoiceField(choices=BugSeverity.choices)


class AssigneeSerializer(serializers.Serializer):
    """Somebody who can change the bugs of the product, so a bug can be given to them"""

    id = serializers.IntegerField()
    name = serializers.CharField()


# -- Session --

class GroupOptionSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class SessionSerializer(serializers.Serializer):
    username = serializers.CharField()
    name = serializers.CharField(help_text="The full name, or the username when there is none")
    admin_url = serializers.CharField(
        allow_null=True, help_text="The administration pages, for administrators. Null for everybody else",
    )
    product_creation_groups = GroupOptionSerializer(
        many=True, help_text="The groups you can create products for",
    )


# -- Products --

class ProductDetailSerializer(ProductSerializer):
    user_level = _user_level()

    class Meta(ProductSerializer.Meta):
        fields = [*ProductSerializer.Meta.fields, "user_level"]


# -- Folders --

@extend_schema_serializer(many=False)
class FolderListSerializer(serializers.Serializer):
    product = ProductTitleSerializer()
    user_level = _user_level("Your permission level for the test cases of this product")
    results = FolderSerializer(many=True, help_text="Every folder of the product, without pages")


# -- Test cases --

class TestCaseDetailSerializer(TestCaseSerializer):
    user_level = _user_level()

    class Meta(TestCaseSerializer.Meta):
        fields = [*TestCaseSerializer.Meta.fields, "user_level"]


@extend_schema_serializer(many=False)
class TestCaseVersionListSerializer(serializers.Serializer):
    results = TestCaseVersionSummarySerializer(many=True, help_text="Every version, newest first")


# -- Requirements --

class RequirementRowSerializer(RequirementSerializer):
    coverage = SummarySerializer(help_text="The last result of each test case that covers the requirement")

    class Meta(RequirementSerializer.Meta):
        fields = [*RequirementSerializer.Meta.fields, "coverage"]


class RequirementPageSerializer(_PageSerializer):
    product = ProductTitleSerializer()
    user_level = _user_level("Your permission level for the requirements of this product")
    results = RequirementRowSerializer(many=True)


class TestRunLinkSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    product = serializers.UUIDField()
    title = serializers.CharField()


class LastResultSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=TestRunStatus.choices)
    executed_by = serializers.CharField(allow_null=True)
    executed_at = serializers.DateTimeField()
    version_number = serializers.IntegerField(help_text="The version of the test case that was tested")
    test_run = TestRunLinkSerializer()


class CoveringTestCaseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    priority = serializers.ChoiceField(choices=ObjectPriority.choices)
    automation_status = serializers.ChoiceField(choices=AutomationStatus.choices)
    version_number = serializers.IntegerField()
    last_result = LastResultSerializer(
        allow_null=True, help_text="The last finished result, from any test run you can read. Null when there is none",
    )


class RequirementDetailSerializer(RequirementRowSerializer):
    product_title = serializers.CharField()
    test_cases = CoveringTestCaseSerializer(many=True)
    bugs = BugLinkSerializer(
        many=True, help_text="The bugs found in the results of these test cases, in products where you can read bugs",
    )
    user_level = _user_level()

    class Meta(RequirementRowSerializer.Meta):
        fields = [*RequirementRowSerializer.Meta.fields, "product_title", "test_cases", "bugs", "user_level"]


# -- Test runs and results --

class TestRunRowSerializer(TestRunSerializer):
    summary = SummarySerializer()

    class Meta(TestRunSerializer.Meta):
        fields = [*TestRunSerializer.Meta.fields, "summary"]


class TestRunPageSerializer(_PageSerializer):
    product = ProductTitleSerializer()
    user_level = _user_level("Your permission level for the test runs of this product")
    results = TestRunRowSerializer(many=True)


class TestRunDetailSerializer(TestRunRowSerializer):
    product_title = serializers.CharField()
    results = TestCaseResultListSerializer(many=True, help_text="Every result, in the order they are worked through")
    user_level = _user_level()

    class Meta(TestRunRowSerializer.Meta):
        fields = [*TestRunRowSerializer.Meta.fields, "product_title", "results", "user_level"]


class ResultDetailSerializer(TestCaseResultSerializer):
    can_write_notes = serializers.BooleanField(
        help_text="Whether you can change the notes. Some people can write notes without setting the status",
    )
    bugs = BugLinkSerializer(many=True, help_text="The bugs found in this result. Empty when you can not read bugs")
    bug_level = _user_level("Your permission level for the bugs of this product, e.g. to offer to report a bug")
    user_level = _user_level()

    class Meta(TestCaseResultSerializer.Meta):
        fields = [*TestCaseResultSerializer.Meta.fields, "can_write_notes", "bugs", "bug_level", "user_level"]


# -- Bugs --

class BugPageSerializer(_PageSerializer):
    product = ProductTitleSerializer()
    assignees = AssigneeSerializer(many=True)
    user_level = _user_level("Your permission level for the bugs of this product")
    results = BugListSerializer(many=True)


class FoundInTestRunSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()


class FoundInSerializer(serializers.Serializer):
    """A result where a bug was found"""

    id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=TestRunStatus.choices)
    executed_at = serializers.DateTimeField(allow_null=True)
    test_case = serializers.UUIDField()
    title = serializers.CharField(help_text="The title of the test case version that was tested")
    version_number = serializers.IntegerField()
    test_run = FoundInTestRunSerializer()


class BugDetailSerializer(BugSerializer):
    product_title = serializers.CharField()
    assignees = AssigneeSerializer(many=True)
    test_case_results = FoundInSerializer(many=True)
    user_level = _user_level()

    class Meta(BugSerializer.Meta):
        fields = [*BugSerializer.Meta.fields, "product_title", "assignees", "test_case_results", "user_level"]
