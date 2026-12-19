from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler as drf_exception_handler


class Conflict(APIException):
    status_code = 409
    default_code = "conflict"
    default_detail = "La operación entra en conflicto con el estado actual."


class NotConfigured(APIException):
    status_code = 503
    default_code = "not_configured"
    default_detail = "La integración real SRI no está implementada."


def exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is not None:
        details = response.data
        code = getattr(exc, "default_code", "error")
        if hasattr(exc, "get_codes") and isinstance(exc.get_codes(), str):
            code = exc.get_codes()
        response.data = {
            "code": code,
            "message": str(details.get("detail", "Revise los campos de la solicitud."))
            if isinstance(details, dict)
            else "Solicitud inválida.",
            "fields": details
            if isinstance(details, (dict, list)) and "detail" not in details
            else {},
            "request_id": getattr(context.get("request"), "request_id", None),
        }
    return response
