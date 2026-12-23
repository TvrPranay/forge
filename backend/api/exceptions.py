import logging

from django.http import JsonResponse
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_handler

logger = logging.getLogger("forge.api")


def _body(code, message, request, details=None):
    error = {"code": code, "message": message, "request_id": getattr(request, "request_id", "-")}
    if details is not None:
        error["details"] = details
    return {"error": error}


def exception_handler(exc, context):
    request = context.get("request")
    response = drf_handler(exc, context)
    if response is None:
        logger.exception("Unhandled error", exc_info=exc)
        return Response(_body("server_error", "Something went wrong.", request), status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    if isinstance(exc, exceptions.ValidationError):
        response.data = _body("validation_error", "Check the highlighted fields.", request, response.data)
    else:
        detail = response.data.get("detail", "Request failed.")
        code = getattr(detail, "code", "error")
        response.data = _body(code, str(detail), request)
    return response


def not_found(request, exception=None):
    return JsonResponse(_body("not_found", "Not found.", request), status=404)


def server_error(request):
    return JsonResponse(_body("server_error", "Something went wrong.", request), status=500)
