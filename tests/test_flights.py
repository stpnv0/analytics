from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from generator.generation.catalog import AIRLINES, AIRPORTS
from generator.generation.flights import FlightGenerator

START = datetime(2025, 1, 10, 22, 48, tzinfo=UTC)


def test_batch_contract_and_reproducibility():
    times = [START + timedelta(minutes=i) for i in range(800)]
    rows = FlightGenerator(42, 0.02).generate(times)
    assert rows == FlightGenerator(42, 0.02).generate(times)
    assert [f.event_at for f in rows] == times
    assert len({f.flight_id for f in rows}) == len(rows)
    assert len({f.batch_id for f in rows}) == 1
    assert {f.status for f in rows} == {"cancelled", "completed"}
    assert 0 < sum(f.is_anomaly for f in rows) < len(rows) // 10
    zones = {a.airport_key: ZoneInfo(a.timezone) for a in AIRPORTS}
    assert any(f.date_key != int(f.event_at.strftime("%Y%m%d")) for f in rows)
    for f in rows:
        assert f.date_key == int(
            f.scheduled_departure_at.astimezone(zones[f.origin_airport_key]).strftime("%Y%m%d")
        )
        assert (
            f.destination_airport_key in zones and f.destination_airport_key != f.origin_airport_key
        )
        assert f.airline_key in {a.airline_key for a in AIRLINES}
        assert f.scheduled_departure_at < f.scheduled_arrival_at and f.distance_km > 0
        assert (
            0 <= f.passenger_count <= f.seat_capacity == {"A320": 180, "B738": 189}[f.aircraft_type]
        )
        if f.status == "cancelled":
            assert f.actual_arrival_at is f.actual_departure_at is None
            assert f.departure_delay_min is f.arrival_delay_min is None
            assert f.event_at <= f.scheduled_departure_at and f.passenger_count == 0
            assert f.disruption_reason != "none" and not f.is_anomaly
        else:
            assert f.actual_departure_at < f.actual_arrival_at == f.event_at
            assert f.actual_departure_at - f.scheduled_departure_at == timedelta(
                minutes=f.departure_delay_min
            )
            assert f.actual_arrival_at - f.scheduled_arrival_at == timedelta(
                minutes=f.arrival_delay_min
            )
