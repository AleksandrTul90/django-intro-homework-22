import uuid

from django.core.mail import send_mail
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, status, viewsets
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from users.filters import PaymentFilter
from users.models import Payment, User
from users.serializers import (
    PaymentSerializer,
    UserProfileSerializer,
    UserRegistrationSerializer,
    UserSerializer,
)


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    http_method_names = ["get", "put", "patch", "head", "options"]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return UserProfileSerializer
        return UserSerializer


class UserRegistrationAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer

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
