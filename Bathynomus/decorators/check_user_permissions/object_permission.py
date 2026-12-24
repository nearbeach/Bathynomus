from functools import wraps
from uuid import UUID

from rest_framework.exceptions import NotAuthenticated, NotFound, PermissionDenied

from Bathynomus.utils.api.get_destination import get_objects_from_url
from Bathynomus.utils.api.get_product_id import get_product_id
from Bathynomus.utils.api.get_user_level import get_user_level, has_additive_permission
from Bathynomus.utils.api.object_to_permission_set_mapping import get_object_permission_set


def object_permission(min_permission_level, additive_permission=None):
    """
    Decorator for checking the user's permission on an object where location id is known

    Method
    1. Obtain the objects from the URL, and make sure they exist and belong to each other
    2. Get the product that owns the last object - the user needs a group with access to that product
    3. Check the user's level for the last destination in the URL, using only the groups from step 2

    For example, /api/v1/product/<product_id>/test_run/ needs access to the product, and the test_run level.

    additive_permission is the name of an additive permission-set field (e.g. "test_run_note"). Those exist for users
    who only have READ ONLY on an object: a read-only user whose permission set also has that field switched on is let
    in even though their level is below min_permission_level. They still need level 1 - the extra permission adds an
    ability, it does not replace being able to see the object.
    """
    def decorator(func):
        @wraps(func)
        def inner(request, *args, **kwargs):
            # Get the path
            path = getattr(request, "path", None)
            path = request.request.path if path is None else path

            # Get the user
            user = getattr(request, "user", None)
            user = request.request.user if user is None else user
            if not user.is_authenticated:
                raise NotAuthenticated

            # Get the objects from the url
            url_objects, child_destination = get_objects_from_url(path)
            if not url_objects:
                raise PermissionDenied

            # Check to make sure the location ids are UUIDs
            try:
                objects = [(destination, UUID(location_id)) for destination, location_id in url_objects]
            except ValueError as exc:
                raise NotFound from exc

            # Get the product - there is none if the object does not exist
            product_id = get_product_id(objects)
            if product_id is None:
                raise NotFound

            # Get the permission for the last destination in the url
            permission = get_object_permission_set(child_destination or objects[-1][0])
            if permission is None:
                raise PermissionDenied

            # Check the user permissions - the level is None when the user has no matching group
            user_level = get_user_level(user, permission, product_id)
            if user_level is None:
                raise PermissionDenied

            # Below the level needed - the additive permission can still let a read-only user in
            if user_level < min_permission_level and not (
                additive_permission is not None
                and has_additive_permission(user, permission, additive_permission, product_id)
            ):
                raise PermissionDenied

            return func(request, *args, **kwargs, user_level=user_level)
        return inner
    return decorator
