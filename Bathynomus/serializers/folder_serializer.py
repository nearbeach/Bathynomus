from rest_framework import serializers

from Bathynomus.models.test_case.folder import Folder


class FolderSerializer(serializers.ModelSerializer):
    """Class containing the serializer for folders. The product can only be set on a new folder"""

    parent_folder = serializers.PrimaryKeyRelatedField(
        allow_null=True,
        queryset=Folder.objects.filter(is_deleted=False),
        required=False,
    )

    class Meta:
        model = Folder
        fields = ["id", "product", "folder_name", "parent_folder"]

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:
            fields["product"].read_only = True
        return fields


class ProductQuerySerializer(serializers.Serializer):
    """Class containing the serializer for the query of lists that belong to a product"""

    product = serializers.UUIDField(help_text="The id of the product")
    folder = serializers.UUIDField(required=False, help_text="Only what is directly inside this folder")
    search = serializers.CharField(required=False, allow_blank=True, default="", help_text="Part of the title")
