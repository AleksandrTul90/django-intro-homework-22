# LMS на Django + Docker Compose

Учебный проект LMS (курсы, уроки, подписки, платежи) с асинхронными задачами Celery.
Все сервисы запускаются одной командой через Docker Compose.

## Технологии

- Python 3.10 / Django 4.2 / Poetry
- Django REST Framework + SimpleJWT
- PostgreSQL, Redis
- Celery + django-celery-beat
- Stripe, drf-yasg

## Сервисы в Docker Compose

| Сервис | Назначение | Доступ с хоста |
|--------|------------|----------------|
| `web` | Django API | `ports: 8000:8000` |
| `db` | PostgreSQL | только внутри сети (`expose: 5432`) |
| `redis` | брокер Celery | только внутри сети (`expose: 6379`) |
| `celery` | воркер задач | без внешних портов |
| `celery_beat` | планировщик | без внешних портов |

Данные PostgreSQL и Redis сохраняются в named volumes (`postgres_data`, `redis_data`).

## Быстрый старт (Docker Compose)

1. Скопируйте файл окружения:

```bash
cp .env.example .env
```

2. При необходимости отредактируйте `.env` (секреты, почта, Stripe).

3. Соберите и запустите все сервисы:

```bash
docker compose up --build
```

4. API будет доступно по адресу: [http://127.0.0.1:8000](http://127.0.0.1:8000)

Полезные команды:

```bash
# создать суперпользователя
docker compose exec web poetry run python manage.py createsuperuser

# остановить контейнеры
docker compose down

# остановить и удалить volumes (сброс БД и Redis)
docker compose down -v
```

## Переменные окружения

Файл `.env` подключается ко всем сервисам через `env_file` в `docker-compose.yml`.
Основные переменные описаны в `.env.example`:

- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`
- `POSTGRES_*` — параметры PostgreSQL
- `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` — Redis (`redis://redis:6379/0`)
- настройки email и Stripe

Файл `.env` не коммитится (см. `.gitignore`).

## Локальный запуск без Docker

1. Создайте виртуальное окружение и установите зависимости:

```bash
poetry install
# или: pip install -r requirements.txt
```

2. Для SQLite уберите/закомментируйте `POSTGRES_DB` в `.env` и укажите локальный Redis:

```env
CELERY_BROKER_URL=redis://127.0.0.1:6379/0
CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/0
```

3. Примените миграции и запустите сервисы:

```bash
poetry run python manage.py migrate
poetry run python manage.py runserver
poetry run celery -A config worker -l INFO
poetry run celery -A config beat -l INFO
```

## Celery

- При обновлении курса (и урока) подписчикам отправляется письмо, если курс не обновлялся более 4 часов.
- Периодическая задача `deactivate_inactive_users` ежедневно в 00:00 (`Europe/Moscow`) блокирует пользователей с `last_login` старше 30 дней.

## GitFlow

Домашнее задание сдаётся через pull request из ветки `homework/docker-compose` в `main`.
