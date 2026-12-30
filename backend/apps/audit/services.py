from common.net import client_ip

from .models import AuditLog

SENSITIVE = ("password", "token", "otp", "secret", "code", "signature", "key_secret")


def _clean(value):
    if isinstance(value, dict):
        return {k: "[redacted]" if any(s in k.lower() for s in SENSITIVE) else _clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_clean(v) for v in value]
    return value if isinstance(value, (bool, int, float, type(None))) else str(value)[:500]


def record(action, request=None, actor=None, target="", **metadata):
    if actor is None and request is not None and getattr(request, "user", None) and request.user.is_authenticated:
        actor = request.user
    return AuditLog.objects.create(
        action=action, actor=actor, target=str(target)[:120], metadata=_clean(metadata),
        ip=client_ip(request) if request else None,
        request_id=getattr(request, "request_id", "") if request else "",
    )
