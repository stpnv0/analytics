from dataclasses import fields
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import clickhouse_connect

from generator.config import ClickHouseSettings
from generator.models import Airline, Airport, Flight


class ClickHouseRepository:
    def __init__(self, settings: ClickHouseSettings) -> None:
        self.settings = settings
        self._client: Any = None
        self.db = settings.database

    def _conn(self) -> Any:
        if self._client is None:
            self._client = clickhouse_connect.get_client(
                host=self.settings.host,
                port=self.settings.port,
                username=self.settings.user,
                password=self.settings.password,
            )
        return self._client

    def ensure_schema(self) -> None:
        ddl = Path(__file__).with_name("schema.sql").read_text()
        for sql in ddl.split(";"):
            if sql.strip():
                self._conn().command(sql.replace("{db:Identifier}", f"`{self.db}`"))

    def seed_catalog(self, airports: tuple[Airport, ...], airlines: tuple[Airline, ...]) -> None:
        # Stable catalogs + a single writer: insert only missing keys on restart.
        for table, key, objects in [
            ("airports", "airport_key", airports),
            ("airlines", "airline_key", airlines),
        ]:
            present = {
                r[0]
                for r in self._conn().query(f"SELECT {key} FROM `{self.db}`.{table}").result_rows
            }
            self._insert(
                str(table),
                [
                    r
                    for r in cast(tuple[Airport | Airline, ...], objects)
                    if getattr(r, str(key)) not in present
                ],
            )

    def _insert(self, table: str, records: list[Any]) -> None:
        if not records:
            return
        names = [f.name for f in fields(records[0])]
        rows = [tuple(getattr(r, k) for k in names) for r in records]
        self._conn().insert(f"`{self.db}`.{table}", rows, column_names=names)

    def insert_flights(self, rows: list[Flight]) -> None:
        self._insert("flights", rows)

    def max_event(self) -> datetime | None:
        v = (
            self._conn()
            .query(f"SELECT maxOrNull(event_at) FROM `{self.db}`.flights")
            .result_rows[0][0]
        )
        if v is None:
            return None
        t = cast(datetime, v)
        return t.astimezone(UTC) if t.tzinfo else t.replace(tzinfo=UTC)
