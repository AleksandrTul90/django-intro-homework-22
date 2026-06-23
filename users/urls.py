from django.urls import path
from rest_framework.routers import DefaultRouter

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
    path(
        "users/activate/<uuid:token>/",
        UserActivationAPIView.as_view(),
        name="user-activate",
    ),
    *router.urls,
]
