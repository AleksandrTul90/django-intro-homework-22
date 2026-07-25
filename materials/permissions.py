from rest_framework import permissions

MODERATOR_GROUP_NAME = "модераторы"


class IsModerator(permissions.BasePermission):
    """Проверяет, что пользователь входит в группу модераторов."""

    def has_permission(self, request, view):
        return request.user.groups.filter(name=MODERATOR_GROUP_NAME).exists()


class IsOwner(permissions.BasePermission):
    """Проверяет, что пользователь является владельцем объекта."""

    def has_object_permission(self, request, view, obj):
        return request.user.is_superuser or obj.owner == request.user


class IsNotModerator(permissions.BasePermission):
    """Запрещает доступ модераторам."""

    def has_permission(self, request, view):
        return not request.user.groups.filter(name=MODERATOR_GROUP_NAME).exists()
