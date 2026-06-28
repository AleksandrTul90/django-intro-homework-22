from urllib.parse import urlparse

from django.core.exceptions import ValidationError


def validate_youtube_url(value):
    """Проверяет, что ссылка ведёт только на youtube.com."""
    parsed = urlparse(value)
    hostname = parsed.hostname or ""

    allowed_hosts = ("youtube.com", "www.youtube.com", "youtu.be", "www.youtu.be")
    if not any(hostname == host or hostname.endswith(f".{host}") for host in allowed_hosts):
        raise ValidationError(
            "Разрешены только ссылки на YouTube (youtube.com или youtu.be)."
        )
