import logging

_logger = logging.getLogger(__name__)

# Which PermissionSet field decides what a user can do with each destination
_mapping = {
    'bug': 'bug',
    'folder': 'test_case',
    'product': 'product',
    'requirement': 'requirement',
    'test_case': 'test_case',
    'test_case_result': 'test_run',
    'test_case_step': 'test_case',
    'test_case_version': 'test_case',
    'test_run': 'test_run',
}


def is_known_destination(destination: str) -> bool:
    """Function to check if a part of the url is the name of a Bathynomus object"""
    return destination in _mapping


def get_object_permission_set(destination: str) -> str | None:
    try:
        return _mapping[destination]
    except KeyError:
        _logger.error(
            "get_object_permission_set: unknown destination: %s | KeyError: %s",
            destination,
            KeyError
        )
        return None
