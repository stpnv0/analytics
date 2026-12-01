# Airport Analytics

Локальная платформа потоковой аналитики авиарейсов. Генератор записывает историю, затем добавляет новые рейсы батчами. Один рейс — одна запись с известным исходом. Данные синтетические.

```mermaid
flowchart LR
    G[Генератор] --> CH[(ClickHouse)]
    CH -->|рейсы и почасовой агрегат| S[Superset]
    CH --> J[JupyterLab]
    CH --> U[Веб-интерфейс]
    S --- P[(Postgres: метаданные)]
    S --- R[(Redis: кэш)]
```

## Запуск

Из корня ветки `dev`, с Docker Compose v2:

```sh
cp .env.example .env    # при первом запуске
docker compose up -d --build --wait --wait-timeout 300
docker compose ps
```

Схема ClickHouse и дашборд создаются автоматически. Порты и демонстрационные пароли задаются в [`.env.example`](.env.example). Для остановки — `docker compose down` без `-v`, чтобы сохранить данные.

| Сервис | Адрес и доступ по умолчанию |
|---|---|
| Superset | [Дашборд](http://localhost:8088/superset/dashboard/airport-traffic/) · `admin` / `airport-demo`; фильтр — аэропорт вылета |
| JupyterLab | [airport.ipynb](http://localhost:8888/lab/tree/airport.ipynb) · токен `airport-demo`; **Restart Kernel and Run All Cells** для анализа вылетов, отмен и задержек |
| Веб-интерфейс | [localhost:8000](http://localhost:8000) · статус, логи и просмотр данных |
| ClickHouse | `localhost:18123` (HTTP) · БД `aviation`, `analyst` / `aviation-demo` |
| Генератор | [localhost:9100/rate](http://localhost:9100/rate) · фаза и прогресс |

Стек предназначен для локального запуска: UI имеет доступ к Docker socket для чтения логов. Не публикуйте его порт в интернет.

## Проверки

```sh
uv run --locked python -m generator --once --repository in-memory
uv run --locked pytest
uv run --locked ruff check .
uv run --locked mypy src
```
