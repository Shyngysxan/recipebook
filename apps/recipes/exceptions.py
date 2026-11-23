"""
13-апта: валидация қателерінің бірыңғай JSON форматы.

Барлық 400 (ValidationError) жауаптары бірдей көрінеді:
{
  "error": "validation_error",
  "message": "Деректер дұрыс емес.",
  "errors": {"cooking_time": ["..."], "title": ["..."]}      # өріс -> қателер тізімі
}
Өріске жатпайтын қателер "non_field_errors" кілтімен беріледі. 401/403/404 жауаптары өзгермейді ({"detail": ...}).
Қосылуы: settings.py -> REST_FRAMEWORK["EXCEPTION_HANDLER"] = "apps.recipes.exceptions.api_exception_handler"
"""
from rest_framework.exceptions import ValidationError
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)      # DRF-тің стандартты өңдеушісі
    if response is not None and isinstance(exc, ValidationError):
        data = response.data
        errors = data if isinstance(data, dict) else {"non_field_errors": data}
        response.data = {
            "error": "validation_error",
            "message": "Деректер дұрыс емес.",
            "errors": errors,
        }
    return response
