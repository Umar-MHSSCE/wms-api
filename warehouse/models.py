from django.db import models

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ("admin", "Admin"),
        ("auditor", "Auditor"),
        ("technician", "Technician"),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="technician")


class Location(models.Model):
    code = models.CharField(max_length=2, unique=True)   # "A1", "B2", ...
    is_transfer_point = models.BooleanField(default=False)  # sirf A1 pe True

    def __str__(self):
        return self.code


class Pallet(models.Model):
    pallet_number = models.CharField(max_length=50, unique=True)
    barcode = models.CharField(max_length=50, unique=True)
    product_name = models.CharField(max_length=100)
    quantity = models.PositiveIntegerField()
    location = models.OneToOneField(Location, on_delete=models.PROTECT, related_name="pallet")
    loaded_at = models.DateTimeField(auto_now_add=True)
    loaded_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"{self.pallet_number} @ {self.location.code}"


class Shuttle(models.Model):
    identifier = models.CharField(max_length=50, unique=True)
    status = models.CharField(max_length=30, default="idle")
    battery_percent = models.PositiveSmallIntegerField(default=100)

    def __str__(self):
        return self.identifier


class DailyOccupancy(models.Model):
    date = models.DateField(unique=True)
    occupied = models.PositiveIntegerField()
    free = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.date}: {self.occupied} occupied"
