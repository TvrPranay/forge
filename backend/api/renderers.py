from rest_framework.renderers import JSONRenderer


class EnvelopeRenderer(JSONRenderer):
    """Success: {"data", "meta"}. Errors are already shaped by the exception handler."""

    def render(self, data, accepted_media_type=None, renderer_context=None):
        response = (renderer_context or {}).get("response")
        if response is not None and response.status_code < 400 and response.status_code != 204:
            request = renderer_context["request"]
            data = {"data": data, "meta": {"request_id": getattr(request, "request_id", "-")}}
        return super().render(data, accepted_media_type, renderer_context)
