import uuid

import stripe
from django.conf import settings
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, permissions, status, viewsets
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from materials.models import Course
from users.filters import PaymentFilter
from users.models import Payment, User
from users.permissions import IsOwnerOrReadOnly
from users.serializers import (
    PaymentSerializer,
    StripePaymentCreateSerializer,
    StripePaymentResponseSerializer,
    StripeSessionStatusSerializer,
    UserProfileSerializer,
    UserPublicSerializer,
    UserRegistrationSerializer,
    UserSerializer,
)
from users.services.stripe_service import (
    create_stripe_price,
    create_stripe_product,
    create_stripe_session,
    retrieve_stripe_session,
)

token_request_body = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["email", "password"],
    properties={
        "email": openapi.Schema(type=openapi.TYPE_STRING, format="email"),
        "password": openapi.Schema(type=openapi.TYPE_STRING, format="password"),
    },
)

token_response = openapi.Response(
    description="JWT-токены",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            "access": openapi.Schema(type=openapi.TYPE_STRING),
            "refresh": openapi.Schema(type=openapi.TYPE_STRING),
        },
    ),
)

activation_response = openapi.Response(
    description="Результат активации",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            "message": openapi.Schema(type=openapi.TYPE_STRING),
        },
    ),
)

error_response = openapi.Response(
    description="Ошибка",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            "detail": openapi.Schema(type=openapi.TYPE_STRING),
        },
    ),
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

    @swagger_auto_schema(
        operation_summary="Список пользователей",
        operation_description="Возвращает список зарегистрированных пользователей.",
        responses={200: UserSerializer(many=True)},
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Профиль пользователя",
        operation_description=(
            "Возвращает профиль пользователя. Для своего профиля доступна "
            "история платежей, для чужого — публичные данные."
        ),
        responses={200: UserProfileSerializer, 404: error_response},
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Обновление пользователя",
        responses={200: UserSerializer, 403: error_response, 404: error_response},
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Частичное обновление пользователя",
        responses={200: UserSerializer, 403: error_response, 404: error_response},
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Удаление пользователя",
        responses={204: "Пользователь удалён", 403: error_response, 404: error_response},
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class UserRegistrationAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(
        operation_summary="Регистрация пользователя",
        operation_description=(
            "Создаёт нового пользователя и отправляет письмо с ссылкой для активации."
        ),
        responses={
            201: UserRegistrationSerializer,
            400: error_response,
        },
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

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

    @swagger_auto_schema(
        operation_summary="Активация аккаунта",
        operation_description="Активирует аккаунт пользователя по токену из письма.",
        manual_parameters=[
            openapi.Parameter(
                "token",
                openapi.IN_PATH,
                description="UUID-токен активации",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
            ),
        ],
        responses={200: activation_response, 404: error_response},
    )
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

    @swagger_auto_schema(
        operation_summary="Список платежей",
        operation_description=(
            "Возвращает список платежей с фильтрацией по курсу, уроку и способу оплаты."
        ),
        manual_parameters=[
            openapi.Parameter(
                "paid_course",
                openapi.IN_QUERY,
                description="ID оплаченного курса",
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                "paid_lesson",
                openapi.IN_QUERY,
                description="ID оплаченного урока",
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                "payment_method",
                openapi.IN_QUERY,
                description="Способ оплаты (cash, transfer, stripe)",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "ordering",
                openapi.IN_QUERY,
                description="Сортировка по payment_date (например: -payment_date)",
                type=openapi.TYPE_STRING,
            ),
        ],
        responses={200: PaymentSerializer(many=True)},
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class StripePaymentCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Оплата курса через Stripe",
        operation_description=(
            "Создаёт продукт, цену и сессию в Stripe, сохраняет платёж "
            "и возвращает ссылку на оплату."
        ),
        request_body=StripePaymentCreateSerializer,
        responses={
            201: StripePaymentResponseSerializer,
            400: error_response,
            404: error_response,
            502: error_response,
        },
    )
    def post(self, request):
        if not settings.STRIPE_SECRET_KEY:
            return Response(
                {"detail": "Stripe API key не настроен."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        serializer = StripePaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        course = get_object_or_404(Course, pk=serializer.validated_data["course_id"])

        if course.price <= 0:
            return Response(
                {"detail": "У курса не указана цена для оплаты."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            product = create_stripe_product(
                name=course.title,
                description=course.description,
            )
            price = create_stripe_price(
                product_id=product.id,
                unit_amount=course.price,
                currency="rub",
            )
            session = create_stripe_session(price_id=price.id)
        except stripe.error.StripeError as exc:
            return Response(
                {"detail": str(exc.user_message or exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        payment = Payment.objects.create(
            user=request.user,
            paid_course=course,
            amount=course.price / 100,
            payment_method=Payment.PAYMENT_METHOD_STRIPE,
            stripe_product_id=product.id,
            stripe_price_id=price.id,
            stripe_session_id=session.id,
            payment_url=session.url,
            status=session.status,
        )

        return Response(
            {
                "payment_url": session.url,
                "payment": PaymentSerializer(payment).data,
            },
            status=status.HTTP_201_CREATED,
        )


class StripeSessionStatusAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Проверка статуса оплаты Stripe",
        operation_description=(
            "Получает актуальный статус сессии Stripe и синхронизирует его с платежом."
        ),
        manual_parameters=[
            openapi.Parameter(
                "session_id",
                openapi.IN_PATH,
                description="ID сессии Stripe Checkout",
                type=openapi.TYPE_STRING,
            ),
        ],
        responses={
            200: StripeSessionStatusSerializer,
            404: error_response,
            502: error_response,
        },
    )
    def get(self, request, session_id):
        payment = get_object_or_404(
            Payment,
            stripe_session_id=session_id,
            user=request.user,
        )

        if not settings.STRIPE_SECRET_KEY:
            return Response(
                {"detail": "Stripe API key не настроен."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        try:
            session = retrieve_stripe_session(session_id)
        except stripe.error.StripeError as exc:
            return Response(
                {"detail": str(exc.user_message or exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        payment.status = session.status
        payment.save(update_fields=["status"])

        return Response(
            {
                "session_id": session.id,
                "status": session.status,
                "payment": PaymentSerializer(payment).data,
            },
            status=status.HTTP_200_OK,
        )
