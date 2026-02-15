# GaMPT Shop — образ для разработки и production
# Сборка: docker build -t gampt-shop .
# Запуск с gunicorn: см. docker-compose.yml

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
ENV DJANGO_SETTINGS_MODULE=GaMPT.settings

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p media staticfiles backups

# Для production: собираем статику при сборке (переменные БД не нужны для collectstatic)
RUN python manage.py collectstatic --noinput --clear 2>/dev/null || true

EXPOSE 8000

# По умолчанию — разработка (runserver). Для prod используйте в docker-compose: command: gunicorn ...
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
