import logging
import threading
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from generator.config import GeneratorSettings
from generator.control import GeneratorStatus
from generator.generation.catalog import AIRLINES, AIRPORTS
from generator.generation.flights import FlightGenerator
from generator.repository.base import Repository
from generator.retry import RetryPolicy

log = logging.getLogger(__name__)


def now_utc() -> datetime:
    return datetime.now(UTC)


def utc_ms(t: datetime) -> datetime:
    t = t.astimezone(UTC) if t.tzinfo else t.replace(tzinfo=UTC)
    return t.replace(microsecond=t.microsecond // 1000 * 1000)


class GeneratorService:
    def __init__(
        self,
        settings: GeneratorSettings,
        repository: Repository,
        stop: threading.Event,
        status: GeneratorStatus,
        clock: Callable[[], datetime] = now_utc,
    ) -> None:
        self.g = settings
        self.repo = repository
        self.stop = stop
        self.status = status
        self.clock = clock
        self.gen = FlightGenerator(settings.seed, settings.anomaly_probability)
        self.retry = RetryPolicy(
            settings.retry_max_attempts,
            settings.retry_base_delay_seconds,
            settings.retry_max_delay_seconds,
            settings.retry_backoff_factor,
        )

    def _initialize(self) -> tuple[datetime, datetime | None]:
        self.retry.execute(self.repo.ensure_schema)
        self.retry.execute(lambda: self.repo.seed_catalog(AIRPORTS, AIRLINES))
        log.info("Каталоги: %d аэропортов, %d авиакомпаний", len(AIRPORTS), len(AIRLINES))
        start = self.g.backfill_start or self.clock() - timedelta(days=self.g.history_days)
        return utc_ms(start), self.retry.execute(self.repo.max_event)

    def _write(self, times: list[datetime]) -> None:
        rows = self.gen.generate(times)
        self.retry.execute(lambda: self.repo.insert_flights(rows))
        log.info("%d рейсов, batch_id=%s, до %s", len(rows), rows[0].batch_id, times[-1])

    def _step(self, t: datetime, start: datetime) -> timedelta:
        # Most routes arrive 1–3h after departure. Model a daytime bank of arrivals
        # (UTC 06–18) plus sparse night service and expansion over the first 8 weeks.
        profile = 1.8 if 6 <= t.hour < 18 else 0.35
        week = max(0, min(8, (t - start).days // 7))
        ms = round(1000 * self.g.backfill_step_seconds / (profile * (1 + 0.14 * week)))
        return timedelta(milliseconds=max(1, ms))

    def run_once(self) -> None:
        start, last = self._initialize()
        t = last + self._step(last, start) if last else start
        times: list[datetime] = []
        while len(times) < self.g.batch_size and t <= self.clock():
            times.append(t)
            t += self._step(t, start)
        if times:
            self._write(times)

    def run(self) -> None:
        start, last = self._initialize()
        end = utc_ms(self.clock())
        live_step = timedelta(milliseconds=max(1, round(1000 * self.g.realtime_step_seconds)))
        t = last + live_step if last else start
        while t <= end and not self.stop.is_set():
            times: list[datetime] = []
            while t <= end and len(times) < self.status.batch_size:
                times.append(t)
                t += self._step(t, start)
            self._write(times)
            last = times[-1]
            pct = min(
                100, 100 * (last - start).total_seconds() / max(1, (end - start).total_seconds())
            )
            self.status.update(mode="backfill", current_timestamp=last, progress_pct=pct)
        # Start the live clock at the history boundary, not one sparse history step later.
        t = max(end, last + live_step if last else start)
        self.status.update(mode="realtime", current_timestamp=last or end, progress_pct=100)
        times = []
        flush = timedelta(seconds=self.g.flush_seconds)
        while not self.stop.is_set():
            now = self.clock()
            while t <= now and len(times) < self.status.batch_size:
                times.append(t)
                t += live_step
            if times and (
                len(times) >= self.status.batch_size
                or (len(times) >= 2 and now >= times[0] + flush)
            ):
                self._write(times)
                self.status.update(mode="realtime", current_timestamp=times[-1], progress_pct=100)
                times = []
            self.stop.wait(max(0, min(0.5, (t - now).total_seconds())))
        if times:
            self._write(times)
        log.info("Генератор штатно остановлен")
