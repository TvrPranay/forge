import ipaddress

from django.conf import settings


def client_ip(request):
    """X-Forwarded-For is trusted only for the number of proxies we are actually behind."""
    addr = request.META.get("REMOTE_ADDR", "")
    hops = [h.strip() for h in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if h.strip()]
    if settings.TRUSTED_PROXY_COUNT and len(hops) >= settings.TRUSTED_PROXY_COUNT:
        addr = hops[-settings.TRUSTED_PROXY_COUNT]
    try:
        return str(ipaddress.ip_address(addr))
    except ValueError:
        return None
