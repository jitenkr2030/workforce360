"""Generic module index pages + HTMX partials."""
from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def ping(request):
    return JsonResponse({"ok": True, "user": request.user.username if request.user.is_authenticated else None})
