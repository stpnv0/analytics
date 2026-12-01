# Генератор данных — образ приложения.
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock
COPY src ./src

USER 65534:65534
CMD ["python", "-m", "generator", "--repository", "clickhouse"]
