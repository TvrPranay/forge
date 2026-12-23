"""The only place the backend talks to the AI agent. Uses the standard library only."""
import json
from urllib import request as urlrequest

from django.conf import settings


def agent_get(path: str, *, request_id: str, timeout: float = 5.0) -> dict:
    """Authenticated read. Callers handle URLError/HTTPError and decide whether to retry."""
    if not settings.AI_AGENT_SERVICE_TOKEN:
        raise RuntimeError("AI_AGENT_SERVICE_TOKEN is not configured")
    req = urlrequest.Request(
        f"{settings.AI_AGENT_URL.rstrip('/')}{path}",
        headers={"Authorization": f"Bearer {settings.AI_AGENT_SERVICE_TOKEN}", "X-Request-ID": request_id},
    )
    with urlrequest.urlopen(req, timeout=timeout) as response:  # noqa: S310 - URL comes from settings
        return json.load(response)
