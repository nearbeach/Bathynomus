from functools import wraps

from rest_framework.exceptions import NotAuthenticated, PermissionDenied

from Bathynomus.utils.api.get_destination import get_destination_from_url, get_objects_from_url
from Bathynomus.utils.api.get_user_level import get_user_level
from Bathynomus.utils.api.object_to_permission_set_mapping import get_object_permission_set


def destination_permission(min_permission_level):
    """
    Decorator for checking the user's permission when no location_id is supplied

    Method
    1. Obtain the destination from the URL
    2. Look up which permission decides the access to that destination
    3. Check the user's highest level for that permission, in any of their groups

    This does not know which product is involved. When the request body names one (e.g. creating a test case), the
    service must also check get_user_level() for that product. URLs that contain a location id are always refused -
    use object_permission for those.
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

            # Get the destination
            destination = get_destination_from_url(path)
            objects, _ = get_objects_from_url(path)
            if destination is None or objects:
                raise PermissionDenied

            # Get the permission for the destination
            permission = get_object_permission_set(destination)
            if permission is None:
                raise PermissionDenied

            # Check the user permissions
            user_level = get_user_level(user, permission)
            if user_level is None or user_level < min_permission_level:
                raise PermissionDenied

            return func(request, *args, **kwargs, user_level=user_level)
        return inner
    return decorator
