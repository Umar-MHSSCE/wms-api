from datetime import timedelta

from django.utils import timezone

from .models import DailyOccupancy, Pallet

STORAGE_TOTAL = 24
HISTORY_DAYS = 7


def record_today_snapshot():
    """Store today's occupied/free counts. Called after every load and unload."""
    occupied = Pallet.objects.count()
    DailyOccupancy.objects.update_or_create(
        date=timezone.localdate(),
        defaults={"occupied": occupied, "free": STORAGE_TOTAL - occupied},
    )
    return occupied


def build_history(today, live_occupied, stored, before, days=HISTORY_DAYS):
    """Occupancy for each of the last `days` days, oldest first.

    Daily value = occupied storage locations at the END of that day, which is
    the count saved by the last load/unload of that day.
    - stored: {date: occupied} for days inside the window, before today
    - before: the latest stored value older than the window (or None)
    - today always uses the live count, so reading the dashboard never writes.
    - a day with no load/unload keeps the previous day's end-of-day count
      (nothing changed), instead of leaving a hole in the chart.
    """
    start = today - timedelta(days=days - 1)
    last = before
    points = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        if day == today:
            occupied = live_occupied
        elif day in stored:
            occupied = stored[day]
        elif last is not None:
            occupied = last
        else:
            continue  # no data at all before this day
        last = occupied
        points.append(
            {"date": day.isoformat(), "occupied": occupied, "free": STORAGE_TOTAL - occupied}
        )
    return points


def occupancy_history(live_occupied):
    today = timezone.localdate()
    start = today - timedelta(days=HISTORY_DAYS - 1)
    stored = {
        row.date: row.occupied
        for row in DailyOccupancy.objects.filter(date__gte=start, date__lt=today)
    }
    earlier = DailyOccupancy.objects.filter(date__lt=start).order_by("-date").first()
    return build_history(today, live_occupied, stored, earlier.occupied if earlier else None)