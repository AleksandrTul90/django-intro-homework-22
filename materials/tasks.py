from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail


@shared_task
def send_course_update_email(user_email: str, course_title: str) -> str:
    """Отправка письма подписчику об обновлении материалов курса."""
    subject = f'Обновление курса "{course_title}"'
    message = (
        f'Курс "{course_title}" был обновлён. '
        "Зайдите на платформу, чтобы ознакомиться с новыми материалами."
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user_email],
    )
    return f"Письмо отправлено на {user_email}"
