# Интернет-магазин / LMS на Django

Учебный проект LMS (курсы, уроки, подписки, платежи) с асинхронными задачами Celery.

## Технологии

- Python 3 / Django 4.2
- Django REST Framework + SimpleJWT
- Celery + Redis + django-celery-beat
- Stripe, drf-yasg

## Установка и запуск

1. Клонируйте репозиторий и создайте виртуальное окружение.
2. Установите зависимости: `pip install -r requirements.txt`
3. Скопируйте `.env.example` в `.env` и задайте `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` и настройки почты.
4. Запустите Redis (локально или в Docker).
5. Примените миграции: `python manage.py migrate`
6. Запустите сервисы в отдельных терминалах:

```bash
python manage.py runserver
celery -A config worker -l INFO
celery -A config beat -l INFO
```

## Celery

- **Задание 2:** при обновлении курса (и урока) подписчикам отправляется письмо. Уведомление уходит только если курс не обновлялся более 4 часов.
- **Задание 3:** периодическая задача `deactivate_inactive_users` ежедневно в 00:00 (таймзона `Europe/Moscow`) блокирует пользователей с `last_login` старше 30 дней.

## GitFlow

Домашние задания сдаются через pull request из ветки домашней работы в `develop`.
