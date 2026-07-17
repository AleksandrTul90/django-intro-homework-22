# 1. Готовый образ с Python
FROM python:3.10-slim

# 2. Системные зависимости (PostgreSQL + Poetry)
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 3. Poetry
RUN pip install poetry

# Чтобы зависимости ставились в системный Python контейнера
ENV POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1 \
    PYTHONUNBUFFERED=1

# 4. Рабочая папка
WORKDIR /code

# 5. Сначала только файлы зависимостей — слой кэшируется, пока они не меняются
COPY pyproject.toml poetry.lock* ./

# 6. Установка зависимостей проекта
RUN poetry install --no-root --no-ansi

# 7. Остальной код проекта
COPY . .

# 8. Порт Django
EXPOSE 8000

CMD ["poetry", "run", "python", "manage.py", "runserver", "0.0.0.0:8000"]
