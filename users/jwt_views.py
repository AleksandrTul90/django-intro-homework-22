from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from users.jwt import EmailTokenObtainPairSerializer


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer
