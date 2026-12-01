"""CLI-точка входа и композиционный корень приложения.

Собирает сервис, настраивает логирование и обработку сигналов.
"""

from __future__ import annotations

import argparse
import logging
import signal
import threading
from collections.abc import Sequence

from generator.config import ClickHouseSettings, get_settings
from generator.control import ControlServer, GeneratorStatus
from generator.repository.base import Repository
from generator.repository.in_memory import InMemoryRepository
from generator.service.generator import GeneratorService

logger = logging.getLogger(__name__)


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )


def install_signal_handlers(stop_event: threading.Event) -> None:
    """Переводит SIGINT/SIGTERM в установку stop_event (graceful shutdown).

    Внутри обработчика нельзя логировать или брать блокировки (это чревато
    гонками) — он лишь помечает событие остановки. Сообщение о полученном
    сигнале выводится уже в основном цикле сервиса.
    """

    def handler(signum: int, frame: object) -> None:
        del signum, frame  # не используем аргументы
        stop_event.set()

    signal.signal(signal.SIGINT, handler)
    signal.signal(signal.SIGTERM, handler)


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="airport-generator",
        description="Генератор потока рейсов",
    )
    parser.add_argument(
        "--repository",
        choices=("in-memory", "clickhouse"),
        default="in-memory",
        help="Куда писать данные (по умолчанию in-memory — для запуска без БД)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Записать один батч и выйти (для быстрой проверки)",
    )
    return parser.parse_args(argv)


def _make_repository(kind: str, settings: ClickHouseSettings) -> Repository:
    if kind == "clickhouse":
        from generator.repository.clickhouse import ClickHouseRepository

        return ClickHouseRepository(settings)
    return InMemoryRepository()


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    settings = get_settings()
    setup_logging(settings.generator.log_level)

    repository = _make_repository(args.repository, settings.clickhouse)

    stop_event = threading.Event()
    install_signal_handlers(stop_event)

    # Control plane: состояние генерации + HTTP-эндпоинт (если настроен порт).
    status = GeneratorStatus(batch_size=settings.generator.batch_size)
    control: ControlServer | None = None
    if settings.generator.control_port:
        control = ControlServer(
            status,
            settings.generator.control_host,
            settings.generator.control_port,
            stop_event=stop_event,
        ).start()
        logger.info(
            "Control endpoint запущен на %s:%d",
            settings.generator.control_host,
            settings.generator.control_port,
        )

    service = GeneratorService(settings.generator, repository, stop_event, status)

    try:
        if args.once:
            service.run_once()
        else:
            service.run()
    finally:
        if control is not None:
            control.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
