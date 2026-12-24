import logging

from Bathynomus.utils.api.object_to_permission_set_mapping import is_known_destination

_logger = logging.getLogger(__name__)

def get_destination_from_url(url : str) -> str | None:
    """
    Utility function get the destination from the url

    Notes
    ~~~~~
    Assuming the url will be in the following patterns;
    /api/v1/<destination>/
    /api/v1/<destination>/<location_id>/
    /api/v1/<destination>/<location_id/<child_destination>/
    /api/v1/<destination>/<location_id/<child_destination>/<child_location_id>/

    Method
    ~~~~~~
    1. Trim '/' character from the start of the url
    2. Split url by '/' character
    3. Return the 3rd position which will be the destination
    """
    try:
        parts = url.lstrip('/').rstrip('/').split('/')

        # Check to make sure we are correct
        if len(parts) < 3:
            return None

        # Destination only
        return parts[2]
    except ValueError:
        _logger.error("get_destination_from_url: %s | ValueError: %s", url, ValueError)
        return None


def get_objects_from_url(url: str) -> tuple[list[tuple[str, str]], str | None]:
    """
    Utility function to get every object in the url, and the child destination if the url ends with one

    Notes
    ~~~~~
    Assuming the url will be in the following patterns;
    /api/v1/<destination>/<location_id>/
    /api/v1/<destination>/<location_id>/<action>/
    /api/v1/<destination>/<location_id>/<child_destination>/
    /api/v1/<destination>/<location_id>/<child_destination>/<child_location_id>/

    Method
    ~~~~~~
    1. Trim '/' character from both ends of the url, split it, and drop the "api" and "v1"
    2. Walk through the rest in pairs of destination and location id
    3. Stop at anything that is not a known destination - that is an action on the last object
    4. A known destination without a location id is the child destination
    """
    parts = url.strip('/').split('/')[2:]
    objects: list[tuple[str, str]] = []

    for index in range(0, len(parts), 2):
        destination = parts[index]
        if not is_known_destination(destination):
            break

        if index + 1 == len(parts):
            return objects, destination

        objects.append((destination, parts[index + 1]))

    return objects, None
