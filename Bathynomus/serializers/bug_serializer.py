from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from Bathynomus.models.bug.bug import Bug
from Bathynomus.utils.api.get_user_name import get_user_name
from Bathynomus.utils.enums.bug_enum import BugSeverity, BugStatus

# Everything a user can fill in. The workflow dates, verified_by and the number come from the server
_CONTENT_FIELDS = [
    "title", "description", "steps_to_reproduce", "expected_result", "actual_result", "reproducibility",
    "environment", "build_version", "platform", "bug_type", "severity", "priority", "target_release",
    "has_workaround", "workaround", "status", "resolution", "root_cause", "fix_description", "fix_link",
]


class BugListSerializer(serializers.ModelSerializer):
    """Class containing the serializer for a bug in the list of a product"""

    assigned_to_name = serializers.SerializerMethodField()

    class Meta:
        model = Bug
        fields = [
            "id", "product", "number", "title", "status", "resolution", "severity", "priority", "environment",
            "assigned_to", "assigned_to_name", "date_created", "date_modified",
        ]

    def get_assigned_to_name(self, bug) -> str | None:
        return get_user_name(bug.assigned_to)


class DuplicateOfSerializer(serializers.Serializer):
    """Class containing the serializer for the bug that another bug is a duplicate of. Only for the documentation"""

    id = serializers.UUIDField()
    number = serializers.IntegerField()
    title = serializers.CharField()


class BugSerializer(serializers.ModelSerializer):
    """Class containing the serializer for reading a bug"""

    assigned_to_name = serializers.SerializerMethodField()
    created_by = serializers.SerializerMethodField()
    duplicate_of = serializers.SerializerMethodField()
    verified_by = serializers.SerializerMethodField()

    class Meta:
        model = Bug
        fields = [
            "id", "product", "number", *_CONTENT_FIELDS, "assigned_to", "assigned_to_name", "duplicate_of",
            "resolved_at", "verified_by", "verified_at", "closed_at", "created_by", "date_created", "date_modified",
        ]

    def get_assigned_to_name(self, bug) -> str | None:
        return get_user_name(bug.assigned_to)

    def get_created_by(self, bug) -> str | None:
        return get_user_name(bug.creation_user)

    @extend_schema_field(DuplicateOfSerializer(allow_null=True))
    def get_duplicate_of(self, bug) -> dict | None:
        original = bug.duplicate_of
        if original is None or original.is_deleted:
            return None
        return {"id": original.pk, "number": original.number, "title": original.title}

    def get_verified_by(self, bug) -> str | None:
        return get_user_name(bug.verified_by)


class ChangeBugSerializer(serializers.ModelSerializer):
    """
    Class containing the serializer for creating or changing a bug

    - assigned_to is a user id, and duplicate_of the number of a bug in the same product. The service checks both.
    - test_case_results are the ids of every result where the bug was found. When it is left out of a change, the
      links stay as they are.
    - expected_status is the status the user saw. When the status changes and somebody else changed it first, the
      change is refused, so their work is not lost.
    """

    assigned_to = serializers.IntegerField(allow_null=True, required=False)
    duplicate_of = serializers.IntegerField(allow_null=True, required=False, min_value=1)
    test_case_results = serializers.ListField(child=serializers.UUIDField(), required=False)
    expected_status = serializers.ChoiceField(choices=BugStatus.choices, required=False)

    class Meta:
        model = Bug
        fields = [*_CONTENT_FIELDS, "assigned_to", "duplicate_of", "test_case_results", "expected_status"]


class BugQuerySerializer(serializers.Serializer):
    """
    Class containing the serializer for the query of the list of bugs

    status can also be "open", for every bug that is not resolved yet. assigned_to can be "none" for bugs that nobody
    has.
    """

    search = serializers.CharField(
        required=False, allow_blank=True, default="", help_text="Part of the title, or the number",
    )
    # All as text, as a query is text, and a list of choices can not mix numbers and text
    status = serializers.ChoiceField(
        choices=[*((str(value), label) for value, label in BugStatus.choices), ("open", "Open, not resolved yet")],
        required=False,
    )
    severity = serializers.ChoiceField(choices=BugSeverity.choices, required=False)
    assigned_to = serializers.RegexField(
        r"^(none|\d+)$", required=False, help_text='The id of a user, or "none" for bugs that nobody has',
    )
