from rest_framework import serializers

from Bathynomus.models.permission.group import Group
from Bathynomus.models.product import Product


class ProductSerializer(serializers.ModelSerializer):
    """Class containing the serializer for reading and updating a product"""

    class Meta:
        model = Product
        fields = ["id", "title", "description", "date_created", "date_modified"]
        read_only_fields = ["date_created", "date_modified"]


class NewProductSerializer(ProductSerializer):
    """Class containing the serializer for creating a product, together with the groups that get access to it"""

    group_list = serializers.PrimaryKeyRelatedField(
        allow_empty=False,
        many=True,
        queryset=Group.objects.filter(is_deleted=False),
        write_only=True,
    )

    class Meta(ProductSerializer.Meta):
        fields = [*ProductSerializer.Meta.fields, "group_list"]
