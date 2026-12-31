from uuid import UUID

from django.contrib.auth.models import User
from rest_framework.exceptions import PermissionDenied

from Bathynomus.utils.api.get_product_id import get_product_id
from Bathynomus.utils.api.get_user_level import get_user_level
from Bathynomus.utils.api.object_to_permission_set_mapping import get_object_permission_set


def check_product_level(
    user: User,
    destination: str,
    parent: tuple[str, UUID],
    min_permission_level: int,
) -> tuple[UUID, int]:
    """
    Check the user's permission when the product is not in the url, but comes from the request body or query

    destination is what the user wants to use, and parent is the (destination, id) of the object it belongs to. Returns
    the id of the product and the user's level there. An object that does not exist is refused in the same way as one
    the user has no access to.
    """
    product_id = get_product_id([parent])
    permission = get_object_permission_set(destination)
    if product_id is None or permission is None:
        raise PermissionDenied

    user_level = get_user_level(user, permission, product_id)
    if user_level is None or user_level < min_permission_level:
        raise PermissionDenied

    return product_id, user_level
