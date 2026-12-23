import time

from django.conf import settings
from django.contrib.auth import logout


class SessionPolicyMiddleware:
    """Idle and absolute expiry, stricter for staff."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated:
            idle, absolute = settings.STAFF_SESSION_LIMITS if user.is_staff_member else settings.PARTICIPANT_SESSION_LIMITS
            now = time.time()
            started = request.session.get("started", now)
            seen = request.session.get("seen", now)
            if not user.is_active or now - seen > idle or now - started > absolute:
                logout(request)
            else:
                request.session.setdefault("started", now)
                if now - seen > 60 or "seen" not in request.session:
                    request.session["seen"] = now
        return self.get_response(request)
