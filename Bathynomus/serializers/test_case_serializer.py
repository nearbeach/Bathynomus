from drf_spectacular.utils import extend_schema_field, extend_schema_serializer
from rest_framework import serializers

from Bathynomus.models.test_case.test_case import TestCase
from Bathynomus.models.test_case.test_case_step import TestCaseStep
from Bathynomus.models.test_case.test_case_version import TestCaseVersion
from Bathynomus.utils.api.get_user_name import get_user_name


class TestCaseStepSerializer(serializers.ModelSerializer):
    """Class containing the serializer for a step. The order of the steps is the order of the list"""

    class Meta:
        model = TestCaseStep
        fields = ["action", "expected_result"]
        extra_kwargs = {"action": {"required": True, "allow_blank": False}}


class TestCaseVersionSummarySerializer(serializers.ModelSerializer):
    """Class containing the serializer for a version in the history of a test case"""

    created_by = serializers.SerializerMethodField()

    class Meta:
        model = TestCaseVersion
        fields = ["id", "version_number", "title", "change_note", "created_by", "date_created"]

    def get_created_by(self, version) -> str:
        return get_user_name(version.creation_user)


class TestCaseVersionSerializer(TestCaseVersionSummarySerializer):
    """Class containing the serializer for reading everything in a version"""

    steps = serializers.SerializerMethodField()

    class Meta(TestCaseVersionSummarySerializer.Meta):
        fields = [
            *TestCaseVersionSummarySerializer.Meta.fields,
            "preconditions",
            "priority",
            "automation_status",
            "steps",
        ]

    @extend_schema_field(TestCaseStepSerializer(many=True))
    def get_steps(self, version) -> list[dict]:
        steps = version.testcasestep_set.filter(is_deleted=False).order_by("step_order")
        return TestCaseStepSerializer(steps, many=True).data


@extend_schema_serializer(component_name="TestCaseRow")
class TestCaseListSerializer(serializers.ModelSerializer):
    """Class containing the serializer for a test case in a list"""

    title = serializers.CharField(source="current_version.title")
    priority = serializers.IntegerField(source="current_version.priority")
    automation_status = serializers.IntegerField(source="current_version.automation_status")
    version_number = serializers.IntegerField(source="current_version.version_number")

    class Meta:
        model = TestCase
        fields = ["id", "folder", "title", "priority", "automation_status", "version_number"]


class TestCaseSerializer(serializers.ModelSerializer):
    """Class containing the serializer for reading a test case, with its current version"""

    current_version = TestCaseVersionSerializer()

    class Meta:
        model = TestCase
        fields = ["id", "product", "folder", "current_version"]


class NewTestCaseSerializer(serializers.ModelSerializer):
    """Class containing the serializer for creating a test case"""

    folder = serializers.UUIDField()
    steps = TestCaseStepSerializer(many=True, required=False, default=list)

    class Meta:
        model = TestCaseVersion
        fields = ["folder", "title", "preconditions", "priority", "automation_status", "steps"]


class UpdateTestCaseSerializer(serializers.ModelSerializer):
    """
    Class containing the serializer for changing a test case. Anything left out stays as it is

    version_number is the version the user was looking at when they made their changes.

    Do not use this with partial=True. That also applies to the steps, which would allow a step without an action.
    """

    folder = serializers.UUIDField(required=False)
    steps = TestCaseStepSerializer(many=True, required=False)
    version_number = serializers.IntegerField(required=False)

    class Meta:
        model = TestCaseVersion
        fields = [
            "folder", "title", "preconditions", "priority", "automation_status", "steps", "change_note",
            "version_number",
        ]
        extra_kwargs = {"title": {"required": False}}
