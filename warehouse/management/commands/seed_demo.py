import os
from datetime import timedelta
from django.utils import timezone
from warehouse.services import record_today_snapshot
from django.core.management.base import BaseCommand, CommandError

from warehouse.models import User, Location, Shuttle, Pallet, DailyOccupancy

# (env key, default username, role)
DEMO_USERS = [
    ("ADMIN", "demo_admin", "admin"),
    ("AUDITOR", "demo_auditor", "auditor"),
    ("TECHNICIAN", "demo_technician", "technician"),
]


HISTORY = [1, 2, 4, 5, 3, 2, 3]

# (pallet_number, barcode, product, qty, location)
SAMPLE_PALLETS = [
    ("P-1001", "890100000001", "Steel Bolts", 120, "B2"),
    ("P-1002", "890100000002", "Copper Wire", 40, "C3"),
    ("P-1003", "890100000003", "LED Panels", 75, "E5"),
]


class Command(BaseCommand):
    help = "Seed demo users, the 25 locations, the shuttle, sample pallets and 7 days of history (safe to repeat)."

    def handle(self, *args, **options):
        # 1. Users
        for key, default_name, role in DEMO_USERS:
            username = os.environ.get(f"EVAL_{key}_USERNAME", default_name)
            password = os.environ.get(f"EVAL_{key}_PASSWORD")
            if not password:
                raise CommandError(f"EVAL_{key}_PASSWORD is not set")
            user, _ = User.objects.get_or_create(username=username)
            user.role = role
            user.is_staff = role == "admin"
            user.is_active = True  # a demo account that was removed through the UI comes back on re-seed
            user.set_password(password)
            user.save()

        # 2. 25 locations (A1 = transfer point)
        for col in "ABCDE":
            for row in range(1, 6):
                code = f"{col}{row}"
                Location.objects.get_or_create(
                    code=code, defaults={"is_transfer_point": code == "A1"}
                )

        # 3. Shuttle
        Shuttle.objects.get_or_create(
            identifier="SHUTTLE-01",
            defaults={"status": "idle", "battery_percent": 87},
        )

        # 4. Sample pallets (agar slot khaali ho tabhi)
        for number, barcode, product, qty, code in SAMPLE_PALLETS:
            loc = Location.objects.get(code=code)
            if Pallet.objects.filter(pallet_number=number).exists():
                continue
            if Pallet.objects.filter(location=loc).exists():
                continue
            Pallet.objects.create(
                pallet_number=number, barcode=barcode,
                product_name=product, quantity=qty, location=loc,
            )

        # 5. 7 din ki history
        today = timezone.localdate()
        for i, occupied in enumerate(HISTORY):
            day = today - timedelta(days=7 - i)
            DailyOccupancy.objects.update_or_create(
                date=day, defaults={"occupied": occupied, "free": 24 - occupied}
            )
        record_today_snapshot()
        self.stdout.write(self.style.SUCCESS("Seed complete"))