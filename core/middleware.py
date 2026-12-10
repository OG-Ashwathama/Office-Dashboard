import zoneinfo

from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone

from . import config


class SecurityHeadersMiddleware:
    """Content Security Policy: all scripts and styles are served locally."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; "
            "form-action 'self'",
        )
        response.setdefault("Permissions-Policy", "geolocation=(), camera=(), microphone=()")
        if getattr(request, "user", None) is not None and request.user.is_authenticated:
            response.setdefault("Cache-Control", "no-store")
        return response


class OfficeTimezoneMiddleware:
    """Render and interpret times in the configured office timezone."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/health/":
            return self.get_response(request)
        timezone.activate(zoneinfo.ZoneInfo(config.get("timezone")))
        try:
            return self.get_response(request)
        finally:
            timezone.deactivate()


class SessionPolicyMiddleware:
    """Idle timeout, forced password change and mandatory MFA enrolment."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated:
            request.session.set_expiry(config.get("session_timeout_minutes") * 60)
            allowed = {reverse("logout"), reverse("password_change"), reverse("mfa_setup")}
            if request.path not in allowed and not request.path.startswith("/static/"):
                if user.must_change_password:
                    return redirect("password_change")
                if user.role_code in config.get("mfa_required_roles") and not user.mfa_enabled:
                    return redirect("mfa_setup")
        return self.get_response(request)
