

"""Робота з PostgreSQL.

Кожен екземпляр функції тримає ОДНЕ з'єднання з базою. Доступ до нього захищено замком,
тому всередині одного екземпляра запити до бази виконуються по черзі. Так кількість
з'єднань не перевищує кількості екземплярів функції (в базі їх обмаль).
"""
import os
import threading

import psycopg2

_conn = None
_lock = threading.Lock()
_schema_ready = False

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS measurements (
    sensor_id        TEXT             NOT NULL,
    measured_at      TIMESTAMPTZ      NOT NULL,
    sensor_type      TEXT             NOT NULL,
    value            DOUBLE PRECISION NOT NULL,
    unit             TEXT             NOT NULL,
    value_normalized DOUBLE PRECISION NOT NULL,
    unit_normalized  TEXT             NOT NULL,
    deviation        DOUBLE PRECISION,
    is_anomaly       BOOLEAN          NOT NULL DEFAULT FALSE,
    anomaly_reason   TEXT,
    lat              DOUBLE PRECISION NOT NULL,
    lon              DOUBLE PRECISION NOT NULL,
    message_id       TEXT,
    received_at      TIMESTAMPTZ,
    processed_at     TIMESTAMPTZ      NOT NULL DEFAULT now(),
    PRIMARY KEY (sensor_id, measured_at)
);

CREATE INDEX IF NOT EXISTS idx_measurements_sensor_time_desc
    ON measurements (sensor_id, measured_at DESC);
"""

INSERT_SQL = """
INSERT INTO measurements (
    sensor_id, measured_at, sensor_type, value, unit, value_normalized, unit_normalized,
    deviation, is_anomaly, anomaly_reason, lat, lon, message_id, received_at
) VALUES (
    %(sensor_id)s, %(measured_at)s, %(sensor_type)s, %(value)s, %(unit)s, %(value_normalized)s,
    %(unit_normalized)s, %(deviation)s, %(is_anomaly)s, %(anomaly_reason)s, %(lat)s, %(lon)s,
    %(message_id)s, %(received_at)s
)
ON CONFLICT (sensor_id, measured_at) DO NOTHING
RETURNING sensor_id
"""

PREVIOUS_SQL = """
SELECT value_normalized FROM measurements
WHERE sensor_id = %s AND measured_at < %s AND NOT is_anomaly
ORDER BY measured_at DESC
LIMIT 1
"""


def run(work):
    """Виконує work(conn) в одній транзакції. Якщо з'єднання розірвано, відкриває нове й повторює."""
    global _conn
    with _lock:
        for attempt in (1, 2):
            try:
                if _conn is None or _conn.closed:
                    _conn = psycopg2.connect(os.environ["DATABASE_URL"], connect_timeout=10,
                                             options="-c timezone=UTC")
                result = work(_conn)
                _conn.commit()
                return result
            except (psycopg2.OperationalError, psycopg2.InterfaceError):
                try:
                    _conn.close()
                except Exception:
                    pass
                _conn = None
                if attempt == 2:
                    raise
            except Exception:
                _conn.rollback()
                raise


def ensure_schema():
    """Створює таблицю та індекс, якщо їх ще немає. Виконується один раз на екземпляр."""
    global _schema_ready
    if _schema_ready:
        return

    def work(conn):
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(727001)")
            cur.execute(SCHEMA_SQL)

    run(work)
    _schema_ready = True


def previous_normal_value(conn, sensor_id, measured_at):
    """Попереднє НЕаномальне значення цього датчика (або None)."""
    with conn.cursor() as cur:
        cur.execute(PREVIOUS_SQL, (sensor_id, measured_at))
        row = cur.fetchone()
        return row[0] if row else None


def insert(conn, record):
    """Додає запис. Повертає False, якщо такий запис уже є (повторна доставка)."""
    with conn.cursor() as cur:
        cur.execute(INSERT_SQL, record)
        return cur.fetchone() is not None


def fetch_history(conn, sensor_id, dt_from=None, dt_to=None, limit=50):
    """Повертає історію вимірювань датчика у зворотному хронологічному порядку."""
    clauses = ["sensor_id = %s"]
    params = [sensor_id]

    if dt_from is not None:
        clauses.append("measured_at >= %s")
        params.append(dt_from)
    if dt_to is not None:
        clauses.append("measured_at <= %s")
        params.append(dt_to)

    params.append(limit)
    sql = f"""
        SELECT sensor_id, measured_at, sensor_type, value, unit,
               value_normalized, unit_normalized, deviation,
               is_anomaly, anomaly_reason, lat, lon, message_id
        FROM measurements
        WHERE {' AND '.join(clauses)}
        ORDER BY measured_at DESC
        LIMIT %s
    """

    with conn.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()

    items = []
    for r in rows:
        items.append({
            "sensor_id": r[0],
            "measured_at": r[1].isoformat().replace("+00:00", "Z"),
            "sensor_type": r[2],
            "value": r[3],
            "unit": r[4],
            "value_normalized": r[5],
            "unit_normalized": r[6],
            "deviation": r[7],
            "is_anomaly": r[8],
            "anomaly_reason": r[9],
            "location": {"lat": r[10], "lon": r[11]},
            "message_id": r[12],
        })
    return items