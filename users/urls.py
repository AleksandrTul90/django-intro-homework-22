from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from users.jwt_views import EmailTokenObtainPairView
from users.views import (
    PaymentListAPIView,
    UserActivationAPIView,
    UserRegistrationAPIView,
    UserViewSet,
)

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")

urlpatterns = [
    path("payments/", PaymentListAPIView.as_view(), name="payment-list"),
    path("users/register/", UserRegistrationAPIView.as_view(), name="user-register"),
    path("users/token/", EmailTokenObtainPairView.as_view(), name="token-obtain-pair"),
    path("users/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path(
        "users/activate/<uuid:token>/",
        UserActivationAPIView.as_view(),
        name="user-activate",
    ),
    *router.urls,
]
