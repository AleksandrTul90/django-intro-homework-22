# LMS — CI/CD и деплой

Учебный проект LMS (курсы, уроки, подписки, платежи) на Django REST Framework.
В этой ветке настроены production-деплой (Gunicorn + Nginx + Docker Compose)
и GitHub Actions (тесты → линт → сборка образа → деплой).

## Технологии

- Python 3.10 / Django 4.2 / Poetry
- Django REST Framework + SimpleJWT
- PostgreSQL, Redis, Celery
- Gunicorn + Nginx
- Docker / Docker Compose
- GitHub Actions

## Структура деплоя

| Сервис | Назначение | Порты |
|--------|------------|--------|
| `nginx` | Reverse proxy, static/media | `80:80` (единственный открытый HTTP) |
| `web` | Gunicorn (Django) | только внутри сети (`8000`) |
| `db` | PostgreSQL | только внутри сети |
| `redis` | брокер Celery | только внутри сети |
| `celery` / `celery_beat` | фоновые задачи | без внешних портов |

Авто-перезапуск: `restart: unless-stopped` у всех сервисов + systemd-unit `lms.service`
(см. `deploy/setup-server.sh`).

## Локальный запуск (разработка)

```bash
cp .env.template .env
# или: cp .env.example .env

docker compose up --build
```

API: http://127.0.0.1:8000

## Production на VPS

### 1. Аренда и первичная настройка сервера

1. Арендуйте VPS (Ubuntu 22.04+, от 1 vCPU / 1–2 GB RAM).
2. Подключитесь по SSH и выполните:

```bash
# скопируйте репозиторий или хотя бы deploy/setup-server.sh
sudo bash deploy/setup-server.sh
```

Скрипт:

- ставит Docker и Docker Compose;
- создаёт пользователя `deploy`;
- настраивает UFW (открыты только **22** и **80**);
- включает вход по SSH-ключам (пароли отключаются);
- регистрирует systemd-сервис `lms` для автозапуска стека после reboot.

3. Добавьте публичный ключ на сервер:

```bash
mkdir -p /home/deploy/.ssh
echo "ВАШ_ПУБЛИЧНЫЙ_КЛЮЧ" >> /home/deploy/.ssh/authorized_keys
chown -R deploy:deploy /home/deploy/.ssh
chmod 700 /home/deploy/.ssh
chmod 600 /home/deploy/.ssh/authorized_keys
```

### 2. Ручной первый деплой (опционально)

```bash
sudo -u deploy bash -c '
  cd /opt/lms
  # код уже должен лежать в /opt/lms
  cp .env.template .env
  nano .env   # SECRET_KEY, ALLOWED_HOSTS=IP_СЕРВЕРА, пароли БД и т.д.
  docker compose -f docker-compose.prod.yml up -d --build
'
curl http://IP_СЕРВЕРА/
```

### 3. GitHub Secrets

В репозитории: **Settings → Secrets and variables → Actions**.

| Secret | Описание |
|--------|----------|
| `SERVER_HOST` | IP или домен VPS |
| `SERVER_USER` | пользователь SSH (`deploy`) |
| `SERVER_SSH_KEY` | приватный SSH-ключ (целиком, включая `BEGIN/END`) |
| `SERVER_PORT` | порт SSH (обычно `22`) |
| `DEPLOY_PATH` | путь на сервере (`/opt/lms`) |
| `SECRET_KEY` | Django secret |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | IP/домен сервера, через запятую |
| `CSRF_TRUSTED_ORIGINS` | например `http://IP` |
| `POSTGRES_DB` | имя БД |
| `POSTGRES_USER` | пользователь БД |
| `POSTGRES_PASSWORD` | пароль БД |
| `STRIPE_SECRET_KEY` | ключ Stripe (можно тестовый) |
| `STRIPE_SUCCESS_URL` | URL успеха оплаты |
| `STRIPE_CANCEL_URL` | URL отмены оплаты |
| `EMAIL_BACKEND` | бэкенд почты |
| `EMAIL_HOST` | SMTP-хост |
| `EMAIL_PORT` | порт SMTP |
| `EMAIL_HOST_USER` | логин почты |
| `EMAIL_HOST_PASSWORD` | пароль/приложение почты |
| `EMAIL_USE_SSL` | `True`/`False` |
| `DEFAULT_FROM_EMAIL` | адрес отправителя |

Шаблон переменных: [`.env.template`](.env.template). Файл `.env` в git **не** коммитится.

### 4. Pipeline GitHub Actions

Файл: [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml)

Порядок этапов (ошибка на любом шаге останавливает pipeline):

1. **Tests** — `python manage.py test` (при push и pull_request)
2. **Lint** — `flake8` (после успетных тестов)
3. **Build** — сборка Docker-образа (без push в registry)
4. **Deploy** — SCP на сервер + `docker compose -f docker-compose.prod.yml up -d --build`  
   (только при `push` в `main` / `homework/**`)

## Проверка для наставника

1. Открыть PR из ветки `homework/cicd` в `main`.
2. Убедиться, что workflow на PR/push зелёный (tests → lint → build).
3. После настройки Secrets — push в ветку запускает деплой.
4. Приложение доступно по `http://SERVER_IP/` (Swagger/API).
5. На сервере: `ufw status` — открыты 22 и 80; `docker compose -f docker-compose.prod.yml ps` — все сервисы `Up`; после `sudo reboot` стек поднимается снова.

## Полезные команды на сервере

```bash
cd /opt/lms
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs -f web nginx
docker compose -f docker-compose.prod.yml exec web poetry run python manage.py createsuperuser
sudo systemctl status lms
```

## GitFlow

Домашнее задание сдаётся ссылкой на pull request из ветки `homework/cicd` в `main`.
