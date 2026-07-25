from django.urls import path
from rest_framework.routers import DefaultRouter

from users.jwt_views import DocumentedTokenRefreshView, EmailTokenObtainPairView
from users.views import (
    PaymentListAPIView,
    StripePaymentCreateAPIView,
    StripeSessionStatusAPIView,
    UserActivationAPIView,
    UserRegistrationAPIView,
    UserViewSet,
)

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")

urlpatterns = [
    path("payments/", PaymentListAPIView.as_view(), name="payment-list"),
    path(
        "payments/stripe/create/",
        StripePaymentCreateAPIView.as_view(),
        name="stripe-payment-create",
    ),
    path(
        "payments/stripe/status/<str:session_id>/",
        StripeSessionStatusAPIView.as_view(),
        name="stripe-session-status",
    ),
    path("users/register/", UserRegistrationAPIView.as_view(), name="user-register"),
    path("users/token/", EmailTokenObtainPairView.as_view(), name="token-obtain-pair"),
    path(
        "users/token/refresh/",
        DocumentedTokenRefreshView.as_view(),
        name="token-refresh",
    ),
    path(
        "users/activate/<uuid:token>/",
        UserActivationAPIView.as_view(),
        name="user-activate",
    ),
    *router.urls,
]
