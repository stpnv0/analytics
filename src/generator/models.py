from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

Reason = Literal["none", "weather", "technical", "late_inbound", "air_traffic"]
Status = Literal["completed", "cancelled"]


@dataclass(frozen=True, slots=True)
class Airport:
    airport_key: int
    iata_code: str
    airport_name: str
    city: str
    country: str
    timezone: str
    latitude: float
    longitude: float


@dataclass(frozen=True, slots=True)
class Airline:
    airline_key: int
    iata_code: str
    airline_name: str
    country: str


@dataclass(frozen=True, slots=True)
class Flight:
    flight_id: UUID
    batch_id: UUID
    event_at: datetime
    date_key: int
    origin_airport_key: int
    destination_airport_key: int
    airline_key: int
    flight_number: str
    status: Status
    disruption_reason: Reason
    scheduled_departure_at: datetime
    scheduled_arrival_at: datetime
    actual_departure_at: datetime | None
    actual_arrival_at: datetime | None
    aircraft_type: str
    seat_capacity: int
    passenger_count: int
    distance_km: int
    departure_delay_min: int | None
    arrival_delay_min: int | None
    is_anomaly: int
