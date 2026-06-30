from rest_framework import serializers

from materials.serializers import CourseSerializer, LessonSerializer
from users.models import Payment, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone",
            "city",
            "avatar",
            "is_active",
            "date_joined",
        ]
        read_only_fields = ["id", "is_active", "date_joined"]


class UserPublicSerializer(serializers.ModelSerializer):
    """Публичный профиль без фамилии и истории платежей."""

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "phone",
            "city",
            "avatar",
            "is_active",
            "date_joined",
        ]
        read_only_fields = fields


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "password",
            "first_name",
            "last_name",
            "phone",
            "city",
            "avatar",
        ]
        read_only_fields = ["id"]

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "Пользователь с таким email уже существует."
            )
        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = "__all__"


class StripePaymentCreateSerializer(serializers.Serializer):
    course_id = serializers.IntegerField(
        help_text="ID курса, который необходимо оплатить",
    )


class StripePaymentResponseSerializer(serializers.Serializer):
    payment_url = serializers.URLField(help_text="Ссылка на страницу оплаты Stripe")
    payment = PaymentSerializer()


class StripeSessionStatusSerializer(serializers.Serializer):
    session_id = serializers.CharField(help_text="ID сессии Stripe Checkout")
    status = serializers.CharField(help_text="Статус сессии (open, complete, expired)")
    payment = PaymentSerializer()


class PaymentHistorySerializer(PaymentSerializer):
    paid_course = CourseSerializer(read_only=True)
    paid_lesson = LessonSerializer(read_only=True)


class UserProfileSerializer(UserSerializer):
    payments = PaymentHistorySerializer(many=True, read_only=True)

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ["payments"]
