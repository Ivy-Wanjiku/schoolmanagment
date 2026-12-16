from hashlib import sha256

from django.conf import settings
from django.contrib.auth.signals import user_login_failed
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse


MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 15 * 60
LOGIN_ERROR = "Unable to log in with provided credentials."


def login_kind(path_info):
    normalized = path_info.rstrip("/") + "/"
    if normalized == "/api/platform-admin/login/":
        return "platform_api"
    if normalized == "/api/login/":
        return "api"
    admin_login = f"/{settings.ADMIN_PATH.strip('/')}/login/"
    if normalized == admin_login:
        return "admin"
    return None


def _cache_key(request, kind):
    ip = request.META.get("REMOTE_ADDR", "unknown")
    digest = sha256(ip.encode("utf-8")).hexdigest()
    return f"failed-login:{kind}:{digest}"


def record_failed_login(request, kind=None):
    if request is None or request.method != "POST":
        return
    kind = kind or login_kind(getattr(request, "path_info", ""))
    if not kind:
        return
    key = _cache_key(request, kind)
    if not cache.add(key, 1, timeout=LOCKOUT_SECONDS):
        try:
            cache.incr(key)
        except ValueError:
            cache.set(key, 1, timeout=LOCKOUT_SECONDS)


def _on_login_failed(sender, request=None, **kwargs):
    record_failed_login(request)


user_login_failed.connect(_on_login_failed, dispatch_uid="school.failed_login_counter")


class FailedLoginThrottleMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        kind = login_kind(request.path_info)
        submitting = kind is not None and request.method == "POST"
        if submitting and cache.get(_cache_key(request, kind), 0) >= MAX_FAILED_ATTEMPTS:
            if kind in {"api", "platform_api"}:
                return JsonResponse({"non_field_errors": [LOGIN_ERROR]}, status=429)
            return HttpResponse("Too many failed login attempts. Try again later.", status=429)

        response = self.get_response(request)
        succeeded = response.status_code == 200 if kind in {"api", "platform_api"} else 300 <= response.status_code < 400
        if submitting and succeeded:
            cache.delete(_cache_key(request, kind))
        return response
