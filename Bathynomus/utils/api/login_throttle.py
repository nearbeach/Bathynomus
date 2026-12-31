from hashlib import sha256

from rest_framework.throttling import SimpleRateThrottle


class LoginThrottle(SimpleRateThrottle):
    """
    Slows down guessing the password of a user

    Counted per username. The address of the request can be faked, or shared by everybody behind the same proxy.
    """

    rate = "10/min"
    scope = "login"

    def get_cache_key(self, request, view):
        if request.method != "POST":
            return None

        username = request.data.get("username", "") if hasattr(request.data, "get") else ""
        return self.cache_format % {
            "scope": self.scope,
            "ident": sha256(str(username).strip().lower().encode()).hexdigest(),
        }
