from datetime import UTC, datetime, timedelta
from threading import Event

from generator.config import GeneratorSettings
from generator.control import GeneratorStatus
from generator.generation.flights import local_date
from generator.repository.in_memory import InMemoryRepository
from generator.service.generator import GeneratorService


def test_local_midnight():
    assert local_date(datetime(2025, 1, 10, 21, 15, tzinfo=UTC), "Europe/Moscow") == 20250111


def test_retry_and_restart_use_same_batch_then_resume():
    class Flaky(InMemoryRepository):
        def __init__(self):
            super().__init__()
            self.calls = []

        def insert_flights(self, rows):
            self.calls.append(rows)
            if len(self.calls) == 1:
                raise ConnectionError("transient")
            super().insert_flights(rows)

    repo = Flaky()
    now = datetime(2025, 2, 1, tzinfo=UTC)
    g = GeneratorSettings(
        backfill_start=now - timedelta(days=2), batch_size=10, retry_base_delay_seconds=0
    )
    service = GeneratorService(g, repo, Event(), GeneratorStatus(10), lambda: now)
    service.run_once()
    assert repo.calls[0] is repo.calls[1]
    assert len(repo.airports) == 5 and len(repo.airlines) == 3
    assert len(repo.flights) == 10
    service.run_once()
    assert len(repo.flights) == 20 and repo.flights[10].event_at > repo.flights[9].event_at
    assert len({f.flight_id for f in repo.flights}) == 20
