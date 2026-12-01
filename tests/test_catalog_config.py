import re
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from generator.config import ClickHouseSettings, GeneratorSettings
from generator.generation.catalog import AIRLINES, AIRPORTS
from generator.generation.flights import distance


def test_catalogs_and_distances():
    assert (
        len(AIRPORTS)
        == len({a.airport_key for a in AIRPORTS})
        == len({a.iata_code for a in AIRPORTS})
    )
    assert (
        len(AIRLINES)
        == len({a.airline_key for a in AIRLINES})
        == len({a.iata_code for a in AIRLINES})
    )
    for a in AIRPORTS:
        assert ZoneInfo(a.timezone) and re.fullmatch("[A-Z]{3}", a.iata_code)
        assert abs(a.latitude) <= 90 and abs(a.longitude) <= 180
    assert all(re.fullmatch("[A-Z0-9]{2}", a.iata_code) for a in AIRLINES)
    assert 590 < distance(AIRPORTS[0], AIRPORTS[1]) < 610


def test_namespaced_settings(monkeypatch):
    monkeypatch.setenv("CLICKHOUSE_DATABASE", "airport_sandbox")
    monkeypatch.setenv("GENERATOR_BATCH_SIZE", "32")
    monkeypatch.setenv("GENERATOR_FLUSH_SECONDS", "1.5")
    assert ClickHouseSettings(_env_file=None).database == "airport_sandbox"
    g = GeneratorSettings(_env_file=None)
    assert (g.batch_size, g.flush_seconds) == (32, 1.5)
    with pytest.raises(ValidationError):
        ClickHouseSettings(database="invalid.name")
