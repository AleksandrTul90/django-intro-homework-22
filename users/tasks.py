import logging
from datetime import timedelta

from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task
def deactivate_inactive_users() -> int:
    """Блокировка пользователей, не заходивших на платформу более месяца."""
    User = get_user_model()
    threshold = timezone.now() - timedelta(days=30)
    deactivated_count = User.objects.filter(
        is_active=True,
        last_login__lt=threshold,
    ).update(is_active=False)

    logger.info("Заблокировано пользователей: %s", deactivated_count)
    return deactivated_count
