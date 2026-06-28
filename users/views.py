import uuid

from django.core.mail import send_mail
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions, status, viewsets
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from users.filters import PaymentFilter
from users.models import Payment, User
from users.permissions import IsOwnerOrReadOnly
from users.serializers import (
    PaymentSerializer,
    UserProfileSerializer,
    UserPublicSerializer,
    UserRegistrationSerializer,
    UserSerializer,
)


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    http_method_names = ["get", "put", "patch", "delete", "head", "options"]
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_serializer_class(self):
        if self.action == "retrieve":
            if self.request.user == self.get_object():
                return UserProfileSerializer
            return UserPublicSerializer
        return UserSerializer

    def get_permissions(self):
        if self.action in ("update", "partial_update", "destroy"):
            permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
        else:
            permission_classes = [permissions.IsAuthenticated]
        return [permission() for permission in permission_classes]


class UserRegistrationAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def perform_create(self, serializer):
        user = serializer.save()
        send_mail(
            subject="Активация аккаунта",
            message=(
                f"Для активации аккаунта перейдите по ссылке: "
                f"http://127.0.0.1:8000/api/users/activate/{user.activation_token}/"
            ),
            from_email=None,
            recipient_list=[user.email],
            fail_silently=False,
        )


class UserActivationAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, token):
        user = get_object_or_404(User, activation_token=token)
        user.is_active = True
        user.activation_token = uuid.uuid4()
        user.save()
        return Response(
            {"message": "Email успешно подтверждён. Аккаунт активирован."},
            status=status.HTTP_200_OK,
        )


class PaymentListAPIView(generics.ListAPIView):
    queryset = Payment.objects.select_related("user", "paid_course", "paid_lesson")
    serializer_class = PaymentSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = PaymentFilter
    ordering_fields = ["payment_date"]
    ordering = ["payment_date"]
