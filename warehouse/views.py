from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .models import Location, Pallet, Shuttle, User
from .permissions import CanOperateStock, CanViewDashboard, IsAdmin
from .serializers import (LoadSerializer, LocationSerializer, PalletSerializer,
                          ShuttleSerializer, UserSerializer)
from .services import STORAGE_TOTAL, occupancy_history, record_today_snapshot


def health(request):
    return JsonResponse({"status": "ok"})


@api_view(["GET"])
def me(request):
    u = request.user
    return Response({"id": u.id, "username": u.username, "role": u.role})


@api_view(["GET"])
def location_list(request):
    qs = Location.objects.select_related("pallet").order_by("code")
    return Response(LocationSerializer(qs, many=True).data)


@api_view(["POST"])
@permission_classes([CanOperateStock])
def load_pallet(request):
    s = LoadSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    try:
        with transaction.atomic():
            pallet = Pallet.objects.create(
                pallet_number=d["pallet_number"],
                barcode=d["barcode"],
                product_name=d["product_name"],
                quantity=d["quantity"],
                location=d["location"],
                loaded_by=request.user,
            )
    except IntegrityError:
        # Two requests raced for the same slot, pallet number or barcode; the database stopped the second one.
        return Response(
            {"detail": "Slot, pallet number or barcode was just taken. Refresh and retry."},
            status=409,
        )
    record_today_snapshot()
    return Response(PalletSerializer(pallet).data, status=201)


@api_view(["POST"])
@permission_classes([CanOperateStock])
def unload_location(request, code):
    loc = get_object_or_404(Location, code=code.upper())
    if loc.is_transfer_point:
        return Response({"detail": "A1 is the transfer point, nothing to unload"}, status=400)
    with transaction.atomic():
        pallet = Pallet.objects.select_for_update().filter(location=loc).first()
        if pallet is None:
            return Response({"detail": f"{loc.code} is already empty"}, status=409)
        data = PalletSerializer(pallet).data
        pallet.delete()
    record_today_snapshot()
    return Response({"detail": f"Pallet {data['pallet_number']} returned to A1 and removed from stock",
                     "pallet": data})


@api_view(["GET"])
def shuttle_detail(request):
    shuttle = Shuttle.objects.first()
    if shuttle is None:
        return Response({"detail": "No shuttle configured"}, status=404)
    return Response(ShuttleSerializer(shuttle).data)


@api_view(["GET"])
@permission_classes([CanViewDashboard])
def dashboard(request):
    # Read-only: the chart's "today" point is the live count (see services.build_history).
    occupied = Pallet.objects.count()
    pallets = Pallet.objects.select_related("location", "loaded_by").order_by("-loaded_at")
    return Response({
        "current": {"occupied": occupied, "free": STORAGE_TOTAL - occupied,
                    "total_storage": STORAGE_TOTAL},
        "total_units": pallets.aggregate(total=Sum("quantity"))["total"] or 0,
        "history": occupancy_history(occupied),
        "pallets": PalletSerializer(pallets, many=True).data,
    })


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.order_by("id")
    serializer_class = UserSerializer
    permission_classes = [IsAdmin]
    http_method_names = ["get", "post", "patch", "delete"]

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user == request.user:
            return Response({"detail": "You cannot remove your own access"}, status=400)
        if user.role == "admin":
            return Response({"detail": "Admin accounts cannot be removed"}, status=400)
        user.is_active = False          # Access is removed but the record stays (pallets keep their "loaded by").
        user.save(update_fields=["is_active"])
        return Response(status=204)