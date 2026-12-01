#!/bin/sh
set -eu
# Compose creates CLICKHOUSE_DB first. Expand the validated name explicitly:
# CH 24.8 does not consistently bind Identifier parameters in an MV's TO clause.
case "$CLICKHOUSE_DB" in ''|[0-9]*|*[!a-zA-Z0-9_]*) echo 'Invalid database identifier' >&2; exit 1;; esac
sed "s/{db:Identifier}/\`$CLICKHOUSE_DB\`/g" /opt/airport/schema.sql | \
  clickhouse-client --user "$CLICKHOUSE_USER" --password "$CLICKHOUSE_PASSWORD" \
    --database "$CLICKHOUSE_DB" --multiquery
