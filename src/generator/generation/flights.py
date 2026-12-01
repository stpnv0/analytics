"""Construct a final outcome backwards from its (ordered, UTC) event time."""

import math
from datetime import UTC, datetime, timedelta
from functools import cache
from random import Random
from uuid import NAMESPACE_URL, UUID, uuid5
from zoneinfo import ZoneInfo

from generator.generation.catalog import AIRLINES, AIRPORTS
from generator.models import Airport, Flight, Reason

REASONS: tuple[Reason, ...] = ("weather", "technical", "late_inbound", "air_traffic")


@cache
def distance(a: Airport, b: Airport) -> int:
    lat1, lat2 = map(math.radians, (a.latitude, b.latitude))
    dx = math.radians(a.longitude - b.longitude)
    hav = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dx / 2) ** 2
    return round(12742 * math.asin(math.sqrt(hav)))


def local_date(departure: datetime, zone: str) -> int:
    return int(departure.astimezone(ZoneInfo(zone)).strftime("%Y%m%d"))


class FlightGenerator:
    def __init__(self, seed: int, anomaly_probability: float) -> None:
        self.seed = seed
        self.anomaly_probability = anomaly_probability

    def generate(self, times: list[datetime]) -> list[Flight]:
        if not times:
            return []
        batch = uuid5(NAMESPACE_URL, f"aviation/batch/{self.seed}/{times[0].isoformat()}")
        rng = Random(batch.int)
        return [self._flight(t.astimezone(UTC), batch, rng) for t in times]

    def _flight(self, t: datetime, batch: UUID, rng: Random) -> Flight:
        a, b = rng.sample(AIRPORTS, 2)
        carrier = rng.choice(AIRLINES)
        km = distance(a, b)
        duration = timedelta(minutes=round(30 + km / 12))
        plane, capacity = rng.choice((("A320", 180), ("B738", 189)))
        cancelled = rng.random() < 0.03 + 0.01 * (carrier.airline_key - 7)
        anomaly = not cancelled and rng.random() < self.anomaly_probability
        disrupted = cancelled or anomaly or rng.random() < 0.13
        reason: Reason = rng.choice(REASONS) if disrupted else "none"
        dep_delay: int | None
        arr_delay: int | None
        if cancelled:
            dep = t + timedelta(minutes=rng.randint(1, 120))
            arrival = dep + duration
            actual_dep = actual_arr = dep_delay = arr_delay = None
            passengers = 0
        else:
            dep_delay = (
                rng.randint(190, 440)
                if anomaly
                else rng.randint(20, 80)
                if disrupted
                else rng.randint(-6, 15)
            )
            arr_delay = dep_delay + rng.randint(-10, 12)
            actual_arr = t
            arrival = t - timedelta(minutes=arr_delay)
            dep = arrival - duration
            actual_dep = dep + timedelta(minutes=dep_delay)
            passengers = rng.randint(capacity // 2, capacity)
        return Flight(
            UUID(int=rng.getrandbits(128), version=4),
            batch,
            t,
            local_date(dep, a.timezone),
            a.airport_key,
            b.airport_key,
            carrier.airline_key,
            f"{carrier.iata_code}{rng.randint(100, 999)}",
            "cancelled" if cancelled else "completed",
            reason,
            dep,
            arrival,
            actual_dep,
            actual_arr,
            plane,
            capacity,
            passengers,
            km,
            dep_delay,
            arr_delay,
            int(anomaly),
        )
