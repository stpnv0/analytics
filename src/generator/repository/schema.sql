CREATE DATABASE IF NOT EXISTS {db:Identifier};
CREATE TABLE IF NOT EXISTS {db:Identifier}.airports (
 airport_key UInt32, iata_code String, airport_name String, city String, country String,
 timezone String, latitude Float64, longitude Float64
) ENGINE = MergeTree ORDER BY airport_key;
CREATE TABLE IF NOT EXISTS {db:Identifier}.airlines (
 airline_key UInt32, iata_code String, airline_name String, country String
) ENGINE = MergeTree ORDER BY airline_key;
CREATE TABLE IF NOT EXISTS {db:Identifier}.flights (
 flight_id UUID, batch_id UUID, event_at DateTime64(3, 'UTC'), date_key UInt32,
 origin_airport_key UInt32, destination_airport_key UInt32, airline_key UInt32,
 flight_number String, status String, disruption_reason String,
 scheduled_departure_at DateTime64(3, 'UTC'), scheduled_arrival_at DateTime64(3, 'UTC'),
 actual_departure_at Nullable(DateTime64(3, 'UTC')), actual_arrival_at Nullable(DateTime64(3, 'UTC')),
 aircraft_type String, seat_capacity UInt16, passenger_count UInt16, distance_km UInt32,
 departure_delay_min Nullable(Int32), arrival_delay_min Nullable(Int32), is_anomaly UInt8
) ENGINE = MergeTree PARTITION BY toYYYYMM(event_at) ORDER BY (origin_airport_key, event_at, flight_id);
CREATE TABLE IF NOT EXISTS {db:Identifier}.flights_hourly (
 hour_utc DateTime('UTC'), origin_airport_key UInt32, flight_count UInt64, cancelled_count UInt64
) ENGINE = SummingMergeTree ORDER BY (hour_utc, origin_airport_key);
CREATE MATERIALIZED VIEW IF NOT EXISTS {db:Identifier}.flights_hourly_mv TO {db:Identifier}.flights_hourly AS
 SELECT toStartOfHour(event_at) AS hour_utc, origin_airport_key,
 count() AS flight_count, countIf(status='cancelled') AS cancelled_count
 FROM {db:Identifier}.flights GROUP BY hour_utc, origin_airport_key;
