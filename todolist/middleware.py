"""Run each signed-in request in the user's own time zone.

Days (Today, overdue, and when a repeating task starts over) roll over at the user's
midnight, not the server's. The browser sends its zone in the `tz` cookie (set by
app.js); without it we use the zone saved with the user's notification settings.
"""
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone


def _zone(name):
    if not name or len(name) > 64:
        return None
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return None


def user_zone(request):
    zone = _zone(request.COOKIES.get("tz"))
    if zone is None and getattr(request, "user", None) is not None and request.user.is_authenticated:
        from .models import NotificationSettings
        saved = NotificationSettings.objects.filter(user=request.user).values_list("timezone", flat=True).first()
        zone = _zone(saved)
    return zone


class UserTimezoneMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        zone = user_zone(request)
        if zone is not None:
            timezone.activate(zone)
        try:
            return self.get_response(request)
        finally:
            timezone.deactivate()
