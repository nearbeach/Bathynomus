"""Module providing the answer for api urls that do not exist"""

from django.http import JsonResponse


def not_found(request, _=None):
    """Without this, the fallback to the frontend would answer with a web page"""
    return JsonResponse({"detail": "Not found."}, status=404)
