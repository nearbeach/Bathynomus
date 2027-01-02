from rest_framework import serializers

from Bathynomus.models.requirement.requirement import Requirement
from Bathynomus.utils.api.get_user_name import get_user_name


class RequirementSerializer(serializers.ModelSerializer):
    """Class containing the serializer for reading and updating a requirement"""

    created_by = serializers.SerializerMethodField()

    class Meta:
        model = Requirement
        fields = [
            "id", "product", "title", "description", "priority", "status", "created_by", "date_created",
            "date_modified",
        ]
        read_only_fields = ["product", "date_created", "date_modified"]

    def get_created_by(self, requirement) -> str:
        return get_user_name(requirement.creation_user)


class ChangeRequirementSerializer(RequirementSerializer):
    """
    Class containing the serializer for creating or changing a requirement

    test_cases are the ids of every test case that covers the requirement. When it is left out of a change, the
    coverage stays as it is.
    """

    test_cases = serializers.ListField(child=serializers.UUIDField(), required=False, write_only=True)

    class Meta(RequirementSerializer.Meta):
        fields = [*RequirementSerializer.Meta.fields, "test_cases"]


class RequirementQuerySerializer(serializers.Serializer):
    """Class containing the serializer for the query of the list of requirements"""

    search = serializers.CharField(required=False, allow_blank=True, default="", help_text="Part of the title")
    status = serializers.ChoiceField(choices=Requirement._meta.get_field("status").choices, required=False)
