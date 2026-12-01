from collections import Counter
from datetime import UTC, datetime, timedelta
from threading import Event
from zoneinfo import ZoneInfo

from generator.config import GeneratorSettings
from generator.control import GeneratorStatus
from generator.generation.catalog import AIRPORTS
from generator.repository.in_memory import InMemoryRepository
from generator.service.generator import GeneratorService


def test_complete_local_weeks_and_event_cursor():
    start = datetime(2025, 1, 5, tzinfo=UTC)  # Sunday: skip partial boundary weeks.
    now = start + timedelta(days=29)
    stop = Event()
    status = GeneratorStatus(128)

    class StopAfterHistory(InMemoryRepository):
        def insert_flights(self, rows):
            super().insert_flights(rows)
            if (now - rows[-1].event_at).total_seconds() < 1800:
                stop.set()

    repo = StopAfterHistory()
    settings = GeneratorSettings(batch_size=128, backfill_start=start, backfill_step_seconds=600)
    GeneratorService(settings, repo, stop, status, lambda: now).run()
    times = [r.event_at for r in repo.flights]
    assert times == sorted(set(times)) and times[0] == start and times[-1] <= now
    zones = {a.airport_key: ZoneInfo(a.timezone) for a in AIRPORTS}
    totals, daytime = Counter(), Counter()
    for r in repo.flights:
        local = r.scheduled_departure_at.astimezone(zones[r.origin_airport_key])
        week = local.isocalendar().week
        totals[week] += 1
        daytime[week] += int(7 <= local.hour < 19)
    assert totals[2] < totals[3] < totals[4]
    assert all(daytime[w] > totals[w] - daytime[w] for w in (2, 3, 4))


def test_stop_set_before_run_never_writes_facts():
    repo, stop = InMemoryRepository(), Event()
    stop.set()
    GeneratorService(GeneratorSettings(), repo, stop, GeneratorStatus(20)).run()
    assert len(repo.airports) == 5 and not repo.flights
