# Superset с драйверами ClickHouse и метабазы Postgres.
FROM apache/superset:4.1.2

USER root
RUN pip install --no-cache-dir \
        'clickhouse-connect==0.8.18' \
        'psycopg2-binary==2.9.10'

ENV SUPERSET_CONFIG_PATH=/app/superset_config.py
COPY --chown=superset:superset superset_config.py provision.py /app/
COPY --chown=superset:superset --chmod=755 entrypoint.sh /app/superset-entrypoint.sh
USER superset
EXPOSE 8088
CMD ["/app/superset-entrypoint.sh"]
