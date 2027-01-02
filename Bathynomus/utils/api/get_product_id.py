from uuid import UUID

from Bathynomus.models.bug.bug import Bug
from Bathynomus.models.product import Product
from Bathynomus.models.requirement.requirement import Requirement
from Bathynomus.models.test_case.folder import Folder
from Bathynomus.models.test_case.test_case import TestCase
from Bathynomus.models.test_case.test_case_result import TestCaseResult
from Bathynomus.models.test_case.test_case_step import TestCaseStep
from Bathynomus.models.test_case.test_case_version import TestCaseVersion
from Bathynomus.models.test_run.test_run import TestRun

# Each destination's model, and how to reach every object that owns it
_mapping = {
    'bug': (Bug, {
        'product': 'product',
    }),
    'folder': (Folder, {
        'product': 'product',
    }),
    'product': (Product, {}),
    'requirement': (Requirement, {
        'product': 'product',
    }),
    'test_case': (TestCase, {
        'folder': 'folder',
        'product': 'product',
    }),
    'test_case_result': (TestCaseResult, {
        'test_run': 'test_run',
        'product': 'test_run__product',
    }),
    'test_case_step': (TestCaseStep, {
        'test_case_version': 'version',
        'test_case': 'version__test_case',
        'product': 'version__test_case__product',
    }),
    'test_case_version': (TestCaseVersion, {
        'test_case': 'test_case',
        'product': 'test_case__product',
    }),
    'test_run': (TestRun, {
        'product': 'product',
    }),
}


def get_product_id(objects: list[tuple[str, UUID]]) -> UUID | None:
    """
    Get the id of the product that owns the last object in the list

    objects are the (destination, location id) pairs from the url, outermost first. Returns None when;
    - the object does not exist, or is deleted
    - anything that owns the object is deleted
    - the object does not belong to the objects before it, e.g. a test run under somebody else's product
    """
    *parents, (destination, location_id) = objects
    model, owners = _mapping[destination]

    filters = {f"{lookup}__is_deleted": False for lookup in owners.values()}
    for parent_destination, parent_id in parents:
        if parent_destination not in owners:
            return None
        filters[owners[parent_destination]] = parent_id

    return model.objects.filter(
        pk=location_id,
        is_deleted=False,
        **filters,
    ).values_list(
        owners.get('product', 'pk'),
        flat=True,
    ).first()
