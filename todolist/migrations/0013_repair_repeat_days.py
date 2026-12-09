"""Repeating tasks used to roll over at midnight UTC. A task ticked off in the user's
evening was counted for the next day and so stayed done (hidden from Today) all of that
day. Put last_reset back to the user's local day of completion so it starts over."""
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.db import migrations


def repair(apps, schema_editor):
    Item = apps.get_model("todolist", "Item")
    Settings = apps.get_model("todolist", "NotificationSettings")
    zones = {}
    for user_id, name in Settings.objects.values_list("user_id", "timezone"):
        try:
            zones[user_id] = ZoneInfo(name or "UTC")
        except (ZoneInfoNotFoundError, ValueError):
            pass
    for item in Item.objects.exclude(recurrence="none").filter(status=True, completed_at__isnull=False,
                                                               last_reset__isnull=False):
        zone = zones.get(item.user_id)
        if zone is None:
            continue
        local_day = item.completed_at.astimezone(zone).date()
        if local_day < item.last_reset:
            Item.objects.filter(pk=item.pk).update(last_reset=local_day)


class Migration(migrations.Migration):
    dependencies = [("todolist", "0012_timer_alarm")]
    operations = [migrations.RunPython(repair, migrations.RunPython.noop)]
