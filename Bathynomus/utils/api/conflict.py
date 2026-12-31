from rest_framework.exceptions import APIException


class Conflict(APIException):
    """The request is valid, but does not fit with what is currently saved"""

    status_code = 409
    default_code = "conflict"
