from datetime import datetime

from generator.models import Airline, Airport, Flight


class InMemoryRepository:
    def __init__(self) -> None:
        self.airports: dict[int, Airport] = {}
        self.airlines: dict[int, Airline] = {}
        self.flights: list[Flight] = []

    def ensure_schema(self) -> None:
        pass

    def seed_catalog(self, airports: tuple[Airport, ...], airlines: tuple[Airline, ...]) -> None:
        self.airports.update((a.airport_key, a) for a in airports)
        self.airlines.update((c.airline_key, c) for c in airlines)

    def insert_flights(self, rows: list[Flight]) -> None:
        self.flights.extend(rows)

    def max_event(self) -> datetime | None:
        return self.flights[-1].event_at if self.flights else None
