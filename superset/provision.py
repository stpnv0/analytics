"""Idempotent provisioning before the web server starts, in Superset's app context."""

import json
import os

from sqlalchemy.engine import URL
from superset.app import create_app

from superset import db, security_manager

TITLE = "Аэропорты — итоги рейсов"


def metric(sql, label):
    return {
        "expressionType": "SQL",
        "sqlExpression": sql,
        "label": label,
        "hasCustomLabel": True,
        "optionName": label,
    }


def layout(charts):
    def node(kind, key, children, parents, **meta):
        return {"type": kind, "id": key, "children": children, "parents": parents, "meta": meta}

    grid = ["ROOT_ID", "GRID_ID"]
    rows = ["ROW-overview", "ROW-details"]
    pos = {
        "DASHBOARD_VERSION_KEY": "v2",
        "ROOT_ID": node("ROOT", "ROOT_ID", ["GRID_ID"], []),
        "GRID_ID": node("GRID", "GRID_ID", rows, ["ROOT_ID"]),
        "HEADER_ID": node("HEADER", "HEADER_ID", [], [], text=TITLE),
    }
    for i, name in enumerate(rows):
        children = []
        for chart, width in zip(
            charts[2 * i : 2 * i + 2], ((8, 4) if i == 0 else (6, 6)), strict=True
        ):
            key = f"CHART-{chart.id}"
            children.append(key)
            pos[key] = node(
                "CHART",
                key,
                [],
                [*grid, name],
                chartId=chart.id,
                sliceId=chart.id,
                sliceName=chart.slice_name,
                width=width,
                height=35,
            )
        pos[name] = node("ROW", name, children, grid, background="BACKGROUND_TRANSPARENT")
    return pos


def provision():
    from flask_login import login_user
    from superset.connectors.sqla.models import SqlaTable
    from superset.models.core import Database
    from superset.models.dashboard import Dashboard
    from superset.models.slice import Slice

    env = os.environ
    admin = security_manager.find_user(username=env["SUPERSET_ADMIN_USER"])
    if not admin:
        admin = security_manager.add_user(
            env["SUPERSET_ADMIN_USER"],
            "Airport",
            "Admin",
            "admin@airport.example",
            security_manager.find_role("Admin"),
            env["SUPERSET_ADMIN_PASSWORD"],
        )
        if not admin:
            raise RuntimeError("Could not create demo administrator")
    login_user(admin)
    schema = env["CLICKHOUSE_DATABASE"]
    connection = db.session.query(Database).filter_by(database_name="ClickHouse").one_or_none()
    if connection is None:
        connection = Database(database_name="ClickHouse", expose_in_sqllab=True)
        db.session.add(connection)
    uri = URL.create(
        "clickhousedb",
        username=env["CLICKHOUSE_USER"],
        password=env["CLICKHOUSE_PASSWORD"],
        host=env["CLICKHOUSE_HOST"],
        port=int(env["CLICKHOUSE_PORT"]),
        database=schema,
    )
    connection.set_sqlalchemy_uri(uri.render_as_string(hide_password=False))
    db.session.flush()

    def dataset(name, sql=None):
        ds = (
            db.session.query(SqlaTable)
            .filter_by(database_id=connection.id, schema=schema, table_name=name)
            .one_or_none()
        )
        if ds is None:
            ds = SqlaTable(
                database=connection, schema=schema, table_name=name, owners=[admin], sql=sql
            )
            db.session.add(ds)
            ds.fetch_metadata()
            db.session.flush()
        return ds

    facts = dataset("flights")
    hourly = dataset("flights_hourly")
    routes = dataset(
        "routes_iata",
        f"SELECT f.origin_airport_key AS origin_airport_key, "
        f"concat(a.iata_code, ' → ', b.iata_code) AS route FROM `{schema}`.flights AS f "
        f"INNER JOIN `{schema}`.airports AS a ON f.origin_airport_key=a.airport_key "
        f"INNER JOIN `{schema}`.airports AS b ON f.destination_airport_key=b.airport_key",
    )
    count = metric("count()", "Рейсы")

    def chart(name, viz, ds, **form):
        obj = db.session.query(Slice).filter_by(slice_name=name).one_or_none()
        if obj is None:
            obj = Slice(slice_name=name, owners=[admin])
            db.session.add(obj)
        obj.viz_type, obj.datasource_id, obj.datasource_type = viz, ds.id, "table"
        db.session.flush()
        obj.params = json.dumps(
            {
                "slice_id": obj.id,
                "viz_type": viz,
                "datasource": f"{ds.id}__table",
                "adhoc_filters": [],
                "time_range": "No filter",
                "row_limit": 10000,
                **form,
            },
            ensure_ascii=False,
        )
        return obj

    charts = [
        chart(
            "Рейсы по часам · UTC",
            "echarts_timeseries_line",
            hourly,
            x_axis="hour_utc",
            granularity_sqla="hour_utc",
            time_grain_sqla="PT1H",
            groupby=[],
            metrics=[metric("sum(flight_count)", "Рейсы")],
        ),
        chart(
            "Доля отмен",
            "big_number_total",
            facts,
            metric=metric("countIf(status = 'cancelled') / count()", "Доля отмен"),
            y_axis_format=".2%",
        ),
        chart(
            "Причины сбоев",
            "echarts_timeseries_bar",
            facts,
            x_axis="disruption_reason",
            metrics=[count],
            groupby=[],
            adhoc_filters=[
                {
                    "expressionType": "SIMPLE",
                    "subject": "disruption_reason",
                    "operator": "!=",
                    "comparator": "none",
                    "clause": "WHERE",
                }
            ],
        ),
        chart(
            "Топ-10 направлений",
            "table",
            routes,
            query_mode="aggregate",
            groupby=["route"],
            metrics=[count],
            timeseries_limit_metric=count,
            order_desc=True,
            row_limit=10,
        ),
    ]
    dash = db.session.query(Dashboard).filter_by(slug="airport-traffic").one_or_none()
    if not dash:
        dash = Dashboard(slug="airport-traffic", owners=[admin])
        db.session.add(dash)
    dash.dashboard_title, dash.slices, dash.published = TITLE, charts, True
    dash.position_json = json.dumps(layout(charts))
    dash.json_metadata = json.dumps(
        {
            "refresh_frequency": 30,
            "native_filter_configuration": [
                {
                    "id": "NATIVE_FILTER-origin",
                    "name": "Аэропорт вылета",
                    "filterType": "filter_select",
                    "type": "NATIVE_FILTER",
                    "targets": [{"datasetId": facts.id, "column": {"name": "origin_airport_key"}}],
                    "controlValues": {
                        "multiSelect": False,
                        "enableEmptyFilter": False,
                        "searchAllOptions": False,
                    },
                    "scope": {"rootPath": ["ROOT_ID"], "excluded": []},
                    "cascadeParentIds": [],
                    "defaultDataMask": {"extraFormData": {}, "filterState": {}},
                    "chartsInScope": [s.id for s in charts],
                }
            ],
        }
    )
    db.session.commit()
    print(f"Dashboard ready: {dash.slug}, id={dash.id}, charts={[s.id for s in charts]}")


if __name__ == "__main__":
    with create_app().test_request_context():
        provision()
