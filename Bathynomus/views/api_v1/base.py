"""Module providing the settings every api view shares"""

from rest_framework.authentication import SessionAuthentication
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer

from Bathynomus.utils.api.schema import BathynomusAutoSchema


class BathynomusSessionAuthentication(SessionAuthentication):
    """
    Session authentication that answers 401 when nobody is logged in

    Django REST framework answers 403 by default, which the frontend could not tell apart from "no permission".
    """

    def authenticate_header(self, request):
        return "Session"


class BathynomusPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 1000


class ApiMixin:
    """Set on the views, instead of in the settings, so an installed copy is secure without any set up"""

    authentication_classes = [BathynomusSessionAuthentication]
    pagination_class = BathynomusPagination
    permission_classes = [IsAuthenticated]
    renderer_classes = [JSONRenderer]
    schema = BathynomusAutoSchema()
