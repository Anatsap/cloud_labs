# Приймання даних у чергу (INGEST)

## Схема повідомлення
Запит `POST /api/ingest` із заголовком `x-api-key: <ключ>`.

```json
{
  "sensor_id": "temp-01",
  "sensor_type": "temperature",
  "value": 22.5,
  "unit": "C",
  "location": { "lat": 49.8397, "lon": 24.0297 },
  "measured_at": "2026-12-09T12:00:00Z"
}

curl -i -X POST "https://<app-name>.azurewebsites.net/api/ingest" \
  -H "Content-Type: application/json" \
  -H "x-api-key: <your-key>" \
  -d '{
    "sensor_id": "temp-01",
    "sensor_type": "temperature",
    "value": 22.5,
    "unit": "C",
    "location": {"lat": 49.8397, "lon": 24.0297},
    "measured_at": "2026-12-09T12:00:00Z"
  }'