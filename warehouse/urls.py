from rest_framework.routers import SimpleRouter
from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

urlpatterns = [
    path("health/", views.health),
    path("api/auth/login/", TokenObtainPairView.as_view()),
    path("api/auth/refresh/", TokenRefreshView.as_view()),
    path("api/me/", views.me),
    path("api/locations/", views.location_list),
    path("api/locations/<str:code>/unload/", views.unload_location),
    path("api/pallets/load/", views.load_pallet),
    path("api/shuttle/", views.shuttle_detail),
    path("api/dashboard/", views.dashboard),
]

router = SimpleRouter()
router.register("api/users", views.UserViewSet, basename="user")
urlpatterns += router.urls