from rest_framework import serializers

from Bathynomus.models.test_case.test_case_result import TestCaseResult
from Bathynomus.models.test_run.test_run import TestRun
from Bathynomus.serializers.test_case_serializer import TestCaseVersionSerializer
from Bathynomus.utils.api.get_user_name import get_user_name


class TestRunSerializer(serializers.ModelSerializer):
    """Class containing the serializer for reading and updating a test run"""

    created_by = serializers.SerializerMethodField()

    class Meta:
        model = TestRun
        fields = ["id", "product", "title", "description", "created_by", "date_created"]
        read_only_fields = ["product", "date_created"]

    def get_created_by(self, test_run) -> str:
        return get_user_name(test_run.creation_user)


class NewTestRunSerializer(TestRunSerializer):
    """Class containing the serializer for creating a test run from a list of test case ids"""

    test_cases = serializers.ListField(child=serializers.UUIDField(), allow_empty=False, write_only=True)

    class Meta(TestRunSerializer.Meta):
        fields = [*TestRunSerializer.Meta.fields, "test_cases"]


class TestCaseResultListSerializer(serializers.ModelSerializer):
    """Class containing the serializer for a result in the list of a test run"""

    title = serializers.CharField(source="test_case_version.title")
    priority = serializers.IntegerField(source="test_case_version.priority")
    automation_status = serializers.IntegerField(source="test_case_version.automation_status")
    version_number = serializers.IntegerField(source="test_case_version.version_number")
    executed_by = serializers.SerializerMethodField()

    class Meta:
        model = TestCaseResult
        fields = [
            "id", "title", "priority", "automation_status", "version_number", "status", "notes", "executed_by",
            "executed_at",
        ]

    def get_executed_by(self, result) -> str | None:
        return get_user_name(result.executed_by)


class TestCaseResultSerializer(serializers.ModelSerializer):
    """
    Class containing the serializer for one result, with everything the tester needs to run the test case

    Only the status and the notes can be changed.
    """

    test_case_version = TestCaseVersionSerializer(read_only=True)
    executed_by = serializers.SerializerMethodField()

    class Meta:
        model = TestCaseResult
        fields = ["id", "test_run", "test_case_version", "status", "notes", "executed_by", "executed_at"]
        read_only_fields = ["test_run", "executed_at"]

    def get_executed_by(self, result) -> str | None:
        return get_user_name(result.executed_by)
