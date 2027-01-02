"""
The OpenAPI description of the api, shown to users at /api/v1/docs/

The settings are given to the views here, instead of in the site's settings, so an installed copy only has to add
drf_spectacular and drf_spectacular_sidecar to INSTALLED_APPS.
"""

from drf_spectacular.authentication import SessionScheme
from drf_spectacular.generators import SchemaGenerator
from drf_spectacular.openapi import AutoSchema
from drf_spectacular.plumbing import build_basic_type, build_parameter_type, get_doc
from drf_spectacular.settings import patched_settings
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema

from Bathynomus.utils.api.object_to_permission_set_mapping import is_known_destination

# The name each group of endpoints has in the documentation, in the order they are shown
_TAGS = {
    "session": ("Session", "Log in and out, see who is logged in, and change your own password."),
    "product": ("Products", "Everything else belongs to a product."),
    "requirement": ("Requirements", "What a product has to do, and the test cases that show it works."),
    "folder": ("Folders", "The folders that hold the test cases of a product."),
    "test_case": ("Test cases", "Test cases. Every change creates a new version."),
    "test_case_version": ("Test case versions", "The history of a test case. Versions can not be changed."),
    "test_run": ("Test runs", "A set of test case versions to work through, with a result for each one."),
    "test_case_result": ("Results", "The result of one test case in a test run."),
    "bug": ("Bugs", "Bugs of a product, and the results where they were found."),
}

_DESCRIPTION = """
The api that the Bathynomus website uses. Everything the website can do, you can do here too.

## Logging in

The api uses the same session as the website. If you are logged in, the **Try it out** buttons on this page work
straight away. They act as you, so they really change things.

Other programs log in with `POST /api/v1/session/`. They have to keep the `sessionid` and `csrftoken` cookies, and send
the `csrftoken` as an `X-CSRFToken` header with everything except `GET`.

## Permissions

What you can do depends on the groups you are in. A group gives you a level for each area of a product:

| Level | Name | What it allows |
|---|---|---|
| 0 | No Permission | Nothing |
| 1 | Read Only | Reading |
| 2 | Edit Only | Changing |
| 3 | Add and Edit | Creating |
| 4 | Full Permission | Deleting |

A single object comes with `user_level`, your level for it, so a program knows what to offer.

## Answers

| Status | Meaning |
|---|---|
| 400 | Something in the request is wrong. The answer has a list of messages for each field. |
| 401 | You are not logged in. |
| 403 | You do not have permission. |
| 404 | It does not exist, was deleted, or belongs to another parent than the url says. |
| 409 | It clashes with what is saved, for example because somebody else changed it first. |

Nothing is ever really deleted. A deleted object is hidden, and answers 404.

## Lists

Most lists come in pages of 25. Use `page` to choose the page, and `page_size` (up to 1000) to change the size.
"""

SETTINGS = {
    "TITLE": "Bathynomus API",
    "DESCRIPTION": _DESCRIPTION.strip(),
    "VERSION": "1",
    "SCHEMA_PATH_PREFIX": "/api/v1",
    # Fields that are only read, like id, are left out of what is sent
    "COMPONENT_SPLIT_REQUEST": True,
    # Served by Bathynomus itself, so the page also works without internet access
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "SWAGGER_UI_SETTINGS": {"deepLinking": True, "docExpansion": "none", "defaultModelsExpandDepth": 0},
    "TAGS": [{"name": name, "description": description} for name, description in _TAGS.values()],
    # Several fields are called "status" or "priority". These give each list of choices its own clear name
    "ENUM_NAME_OVERRIDES": {
        "AutomationStatusEnum": "Bathynomus.utils.enums.automation_enum.AutomationStatus",
        "BugEnvironmentEnum": "Bathynomus.utils.enums.bug_enum.BugEnvironment",
        "BugReproducibilityEnum": "Bathynomus.utils.enums.bug_enum.BugReproducibility",
        "BugResolutionEnum": "Bathynomus.utils.enums.bug_enum.BugResolution",
        "BugSeverityEnum": "Bathynomus.utils.enums.bug_enum.BugSeverity",
        "BugStatusEnum": "Bathynomus.utils.enums.bug_enum.BugStatus",
        "BugTypeEnum": "Bathynomus.utils.enums.bug_enum.BugType",
        "PermissionLevelEnum": "Bathynomus.utils.enums.permission_enum.PermissionLevel",
        "PriorityEnum": "Bathynomus.utils.enums.priority_enum.ObjectPriority",
        "RequirementStatusEnum": "Bathynomus.utils.enums.status_enum.RequirementStatus",
        "ResultStatusEnum": "Bathynomus.utils.enums.status_enum.TestRunStatus",
    },
    "PREPROCESSING_HOOKS": ["Bathynomus.utils.api.schema.leave_out_documentation"],
    "POSTPROCESSING_HOOKS": [
        "drf_spectacular.hooks.postprocess_schema_enums",
        "Bathynomus.utils.api.schema.add_error_answers",
    ],
}


class BathynomusSessionScheme(SessionScheme):
    """Tells drf-spectacular that the api is used with the session cookie, like Django REST framework's own"""

    target_class = "Bathynomus.views.api_v1.base.BathynomusSessionAuthentication"


def get_schema() -> dict:
    """The OpenAPI description, the same as /api/v1/schema/ gives. For the tests"""
    with patched_settings(SETTINGS):
        return SchemaGenerator().get_schema(request=None, public=True)


class BathynomusAutoSchema(AutoSchema):
    """Describes the views the way the urls of Bathynomus are built"""

    def get_tags(self) -> list[str]:
        """
        Group by the last object in the url, so /product/<id>/bug/ is with the bugs, not the products

        An action at the end, like /test_run/<id>/csv/, stays with the object before it. Urls without an object,
        like /session/password/, go by their first part.
        """
        parts = [part for part in self._tokenize_path() if not part.startswith("{")]
        destinations = [part for part in parts if is_known_destination(part)]
        tag = destinations[-1] if destinations else (parts or [""])[0]
        return [_TAGS[tag][0] if tag in _TAGS else tag]

    def get_description(self) -> str:
        """Only the docstring of the action. The docstring of the class is written for developers"""
        action = getattr(self.view, getattr(self.view, "action", None) or self.method.lower(), None)
        return get_doc(action) if action is not None else ""

    def _resolve_path_parameters(self, variables):
        """Every id in a url is a UUID. The views have no queryset, so drf-spectacular can not find that out itself"""
        return [
            build_parameter_type(
                name=variable,
                location=OpenApiParameter.PATH,
                schema=build_basic_type(OpenApiTypes.UUID),
                description="The id of the product" if variable == "product_id" else "",
            )
            for variable in variables
        ]


def leave_out_documentation(endpoints):
    """The documentation does not describe itself"""
    return [endpoint for endpoint in endpoints if not endpoint[0].endswith(("/docs/", "/schema/"))]


def describe(**kwargs):
    """
    extend_schema, for the views of Bathynomus. Use it inside extend_schema_view

    extend_schema builds on DEFAULT_SCHEMA_CLASS of Django REST framework, which a site would have to set. This builds
    on BathynomusAutoSchema instead, so it works without that setting.
    """
    annotate = extend_schema(**kwargs)

    def decorator(method):
        method.schema = BathynomusAutoSchema
        return annotate(method)

    return decorator


_ERRORS = {
    "400": ("Something in the request is wrong", "ValidationError"),
    "401": ("You are not logged in", "Error"),
    "403": ("You do not have permission", "Error"),
    "404": ("It does not exist, or was deleted", "Error"),
}


def add_error_answers(result, generator, request, public):
    """
    Add the answers that every endpoint can give, so they do not have to be written on each one

    - 401 and 403 everywhere
    - 404 when the url has an id
    - 400 when something is sent, in the body or the query
    """
    schemas = result.setdefault("components", {}).setdefault("schemas", {})
    # Also made by ErrorSerializer, when an endpoint names it itself
    schemas.setdefault("Error", {
        "type": "object",
        "properties": {"detail": {"type": "string", "description": "What went wrong"}},
        "required": ["detail"],
    })
    schemas["ValidationError"] = {
        "type": "object",
        "description": "A list of messages for each field that is wrong. Problems with more than one field are in "
                       "non_field_errors.",
        "additionalProperties": {"type": "array", "items": {"type": "string"}},
        "example": {"title": ["This field may not be blank."]},
    }

    for path, operations in result["paths"].items():
        for method, operation in operations.items():
            has_query = any(parameter["in"] == "query" for parameter in operation.get("parameters", []))
            needed = ["401", "403"]
            if "{" in path:
                needed.append("404")
            if "requestBody" in operation or (has_query and not _has_no_wrong_query(operation)):
                needed.append("400")

            responses = operation.setdefault("responses", {})
            for status in sorted(needed):
                if status not in responses:
                    description, component = _ERRORS[status]
                    responses[status] = {
                        "description": description,
                        "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{component}"}}},
                    }
            operation["responses"] = dict(sorted(responses.items()))

    return result


def _has_no_wrong_query(operation) -> bool:
    """A list that only takes a page and a search can not have a wrong query. A page past the end is a 404"""
    names = {parameter["name"] for parameter in operation.get("parameters", []) if parameter["in"] == "query"}
    return names <= {"page", "page_size", "search"}
