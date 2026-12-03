from pathlib import Path

from django.conf import settings
from django.db import DatabaseError, connection
from django.http import FileResponse, Http404, JsonResponse
from django.views.decorators.http import require_safe
from PIL import Image


@require_safe
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


@require_safe
def recipe_image(request, name):
    # Serve recipe images only, including files whose original suffix was changed.
    root = (Path(settings.MEDIA_ROOT) / "recipes").resolve()
    try:
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            raise Http404
        with Image.open(path) as image:
            content_type = image.get_format_mimetype()
        if not content_type or not content_type.startswith("image/"):
            raise Http404
        response = FileResponse(path.open("rb"), content_type=content_type)
    except (OSError, ValueError, Image.DecompressionBombError):
        raise Http404 from None
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response
