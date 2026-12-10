# Збереження даних і читання історії (`DATA`)

## 1. Схема таблиці та індекс (PostgreSQL)

```sql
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