from rest_framework import serializers

from .models import Location, Pallet, Shuttle, User


class PalletSerializer(serializers.ModelSerializer):
    location = serializers.CharField(source="location.code", read_only=True)
    loaded_by = serializers.CharField(source="loaded_by.username", read_only=True, default=None)

    class Meta:
        model = Pallet
        fields = ["pallet_number", "barcode", "product_name", "quantity",
                  "location", "loaded_at", "loaded_by"]


class LocationSerializer(serializers.ModelSerializer):
    occupied = serializers.SerializerMethodField()
    pallet = serializers.SerializerMethodField()

    class Meta:
        model = Location
        fields = ["code", "is_transfer_point", "occupied", "pallet"]

    def get_occupied(self, obj):
        return getattr(obj, "pallet", None) is not None

    def get_pallet(self, obj):
        pallet = getattr(obj, "pallet", None)
        return PalletSerializer(pallet).data if pallet else None


class ShuttleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shuttle
        fields = ["identifier", "status", "battery_percent"]


class LoadSerializer(serializers.Serializer):
    pallet_number = serializers.CharField(max_length=50)
    barcode = serializers.CharField(max_length=50)
    product_name = serializers.CharField(max_length=100)
    quantity = serializers.IntegerField(min_value=1, max_value=100000)
    location = serializers.CharField(max_length=2)

    def validate_pallet_number(self, value):
        if Pallet.objects.filter(pallet_number=value).exists():
            raise serializers.ValidationError("Pallet number already in warehouse")
        return value

    def validate_barcode(self, value):
        if Pallet.objects.filter(barcode=value).exists():
            raise serializers.ValidationError("Barcode already in warehouse")
        return value

    def validate_location(self, value):
        code = value.upper()
        try:
            loc = Location.objects.get(code=code)
        except Location.DoesNotExist:
            raise serializers.ValidationError(f"{code} does not exist (use A-E and 1-5)")
        if loc.is_transfer_point:
            raise serializers.ValidationError("A1 is the transfer point, choose a storage location")
        if Pallet.objects.filter(location=loc).exists():
            raise serializers.ValidationError(f"{code} is already occupied")
        return loc


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=12, max_length=128)

    class Meta:
        model = User
        fields = ["id", "username", "role", "is_active", "password"]
        read_only_fields = ["id", "is_active"]

    def validate_password(self, value):
        if any(c.isspace() for c in value):
            raise serializers.ValidationError("Password must not contain spaces")
        return value

    def validate_role(self, value):
        if value == "admin":
            raise serializers.ValidationError("Role must be auditor or technician")
        if self.instance and self.instance.role == "admin":
            raise serializers.ValidationError("Admin role cannot be changed")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        if not password:
            raise serializers.ValidationError({"password": "Password is required"})
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance