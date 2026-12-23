from rest_framework.permissions import BasePermission

from .roles import capabilities


def staff_session_ok(request):
    """Staff capabilities count only in a session that completed MFA."""
    return request.user.is_staff_member and request.session.get("mfa") is True


class HasPlatformPermission(BasePermission):
    """Deny unless the view names a capability and the user's role holds it."""

    def has_permission(self, request, view):
        required = getattr(view, "required_permission", None)
        user = request.user
        if not (required and user and user.is_authenticated and required in capabilities(user)):
            return False
        return required == "participant.portal" or staff_session_ok(request)


class IsParticipant(HasPlatformPermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and "participant.portal" in capabilities(user))
