from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from materials.models import Course, Lesson, Subscription
from materials.paginators import MaterialsPagination
from materials.permissions import IsModerator, IsNotModerator, IsOwner, MODERATOR_GROUP_NAME
from materials.serializers import CourseSerializer, LessonSerializer
from materials.tasks import send_course_update_email

error_response = openapi.Response(
    description="Ошибка",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            "detail": openapi.Schema(type=openapi.TYPE_STRING),
        },
    ),
)

subscription_request = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["course_id"],
    properties={
        "course_id": openapi.Schema(
            type=openapi.TYPE_INTEGER,
            description="ID курса для подписки/отписки",
        ),
    },
)

subscription_response = openapi.Response(
    description="Результат подписки",
    schema=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            "message": openapi.Schema(
                type=openapi.TYPE_STRING,
                description="подписка добавлена или подписка удалена",
            ),
        },
    ),
)


def _user_is_moderator(user):
    return user.is_superuser or user.groups.filter(name=MODERATOR_GROUP_NAME).exists()


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    pagination_class = MaterialsPagination

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            permission_classes = [permissions.IsAuthenticated, IsModerator | IsOwner]
        elif self.action == "create":
            permission_classes = [permissions.IsAuthenticated, IsNotModerator]
        elif self.action in ("update", "partial_update"):
            permission_classes = [permissions.IsAuthenticated, IsModerator | IsOwner]
        elif self.action == "destroy":
            permission_classes = [permissions.IsAuthenticated, IsNotModerator, IsOwner]
        else:
            permission_classes = [permissions.IsAuthenticated]
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        queryset = super().get_queryset()
        if _user_is_moderator(self.request.user):
            return queryset
        return queryset.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        course = self.get_object()
        last_updated = course.updated_at
        instance = serializer.save()

        # Уведомление только если курс не обновлялся более 4 часов
        if timezone.now() - last_updated > timedelta(hours=4):
            subscriptions = Subscription.objects.filter(
                course=instance
            ).select_related("user")
            for subscription in subscriptions:
                send_course_update_email.delay(
                    subscription.user.email,
                    instance.title,
                )

    @swagger_auto_schema(
        operation_summary="Список курсов",
        operation_description="Возвращает пагинированный список курсов текущего пользователя.",
        responses={200: CourseSerializer(many=True)},
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Создание курса",
        responses={201: CourseSerializer, 400: error_response, 403: error_response},
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Детали курса",
        responses={200: CourseSerializer, 404: error_response},
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Обновление курса",
        responses={200: CourseSerializer, 403: error_response, 404: error_response},
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Частичное обновление курса",
        responses={200: CourseSerializer, 403: error_response, 404: error_response},
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Удаление курса",
        responses={204: "Курс удалён", 403: error_response, 404: error_response},
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class LessonListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = LessonSerializer
    pagination_class = MaterialsPagination

    def get_queryset(self):
        queryset = Lesson.objects.all()
        if _user_is_moderator(self.request.user):
            return queryset
        return queryset.filter(owner=self.request.user)

    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [permissions.IsAuthenticated, IsNotModerator]
        else:
            permission_classes = [permissions.IsAuthenticated, IsModerator | IsOwner]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @swagger_auto_schema(
        operation_summary="Список уроков",
        responses={200: LessonSerializer(many=True)},
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Создание урока",
        responses={201: LessonSerializer, 400: error_response, 403: error_response},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class LessonRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = LessonSerializer

    def get_queryset(self):
        queryset = Lesson.objects.all()
        if _user_is_moderator(self.request.user):
            return queryset
        return queryset.filter(owner=self.request.user)

    def get_permissions(self):
        if self.request.method == "GET":
            permission_classes = [permissions.IsAuthenticated, IsModerator | IsOwner]
        elif self.request.method in ("PUT", "PATCH"):
            permission_classes = [permissions.IsAuthenticated, IsModerator | IsOwner]
        elif self.request.method == "DELETE":
            permission_classes = [permissions.IsAuthenticated, IsNotModerator, IsOwner]
        else:
            permission_classes = [permissions.IsAuthenticated]
        return [permission() for permission in permission_classes]

    def perform_update(self, serializer):
        lesson = self.get_object()
        course = lesson.course
        last_updated = course.updated_at
        serializer.save()

        # Уведомление только если курс не обновлялся более 4 часов
        if timezone.now() - last_updated > timedelta(hours=4):
            Course.objects.filter(pk=course.pk).update(updated_at=timezone.now())
            subscriptions = Subscription.objects.filter(
                course=course
            ).select_related("user")
            for subscription in subscriptions:
                send_course_update_email.delay(
                    subscription.user.email,
                    course.title,
                )

    @swagger_auto_schema(
        operation_summary="Детали урока",
        responses={200: LessonSerializer, 404: error_response},
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Обновление урока",
        responses={200: LessonSerializer, 403: error_response, 404: error_response},
    )
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Частичное обновление урока",
        responses={200: LessonSerializer, 403: error_response, 404: error_response},
    )
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_summary="Удаление урока",
        responses={204: "Урок удалён", 403: error_response, 404: error_response},
    )
    def delete(self, request, *args, **kwargs):
        return super().delete(request, *args, **kwargs)


class SubscriptionAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Подписка на курс",
        operation_description=(
            "Подписывает или отписывает текущего пользователя от курса. "
            "Повторный запрос с тем же course_id удаляет подписку."
        ),
        request_body=subscription_request,
        responses={200: subscription_response, 404: error_response},
    )
    def post(self, request, *args, **kwargs):
        user = request.user
        course_id = request.data.get("course_id")
        course_item = get_object_or_404(Course, pk=course_id)

        subs_item = Subscription.objects.filter(user=user, course=course_item)

        if subs_item.exists():
            subs_item.delete()
            message = "подписка удалена"
        else:
            Subscription.objects.create(user=user, course=course_item)
            message = "подписка добавлена"

        return Response({"message": message})
