# Зберігання сирих вимірювань у нереляційній базі (NoSQL)

## 1. Архітектура та вибір сервісу

Окрім реляційної бази PostgreSQL (`measurements`), де зберігаються нормалізовані значення та результати детекції аномалій, первинні (сирі) повідомлення датчиків паралельно зберігаються в **Azure Table Storage** (таблиця `rawmeasurements` у тому ж Storage Account проєкту).

Модель даних у Table Storage побудована за принципом key-value / wide-column:
- **`PartitionKey` = `sensor_id`** — ключ розділу, який групує всі вимірювання одного датчика в одній партиції.
- **`RowKey` = `measured_at`** — ключ сортування у форматі ISO 8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`), завдяки чому записи всередині розділу фізично впорядковані за часом.
- **Атрибути сутності** — первинні поля повідомлення (`sensor_type`, `value`, `unit`, `lat`, `lon`, `message_id`, `received_at`, `raw_json`).

Читання реалізовано у спільному ендпойнті `GET /sensors/{sensor_id}/history` через query-параметр `source`:
- `source=sql` (за замовчуванням) — повертає оброблені записи з PostgreSQL;
- `source=nosql` — повертає первинні вимірювання з Azure Table Storage.

---

## 2. Порівняння підходів: SQL (PostgreSQL) проти NoSQL (Table Storage)

### Як виглядає запит історії в кожному підході

**У PostgreSQL (SQL):**
```sql
SELECT sensor_id, measured_at, sensor_type, value, unit,
       value_normalized, unit_normalized, deviation, is_anomaly, anomaly_reason,
       lat, lon, message_id
FROM measurements
WHERE sensor_id = %s
  AND measured_at >= %s
  AND measured_at <= %s
ORDER BY measured_at DESC
LIMIT %s;