from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from users.jwt import EmailTokenObtainPairSerializer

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

refresh_request_body = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["refresh"],
    properties={
        "refresh": openapi.Schema(type=openapi.TYPE_STRING),
    },
)


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer

    @swagger_auto_schema(
        operation_summary="Получение JWT-токена",
        operation_description="Авторизация по email и паролю. Возвращает access и refresh токены.",
        request_body=token_request_body,
        responses={200: token_response, 401: "Неверные учётные данные"},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class DocumentedTokenRefreshView(TokenRefreshView):
    @swagger_auto_schema(
        operation_summary="Обновление JWT-токена",
        operation_description="Обновляет access-токен по refresh-токену.",
        request_body=refresh_request_body,
        responses={200: token_response, 401: "Недействительный refresh-токен"},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)
