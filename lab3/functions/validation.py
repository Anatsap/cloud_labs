import math
from datetime import datetime, timedelta

SENSOR_TYPES = {"temperature", "humidity", "illuminance"}


def validate(body):
    """Повертає список помилок. Порожній список означає, що повідомлення правильне."""
    if not isinstance(body, dict):
        return ["тіло запиту має бути JSON-об'єктом"]

    errors = []

    sensor_id = body.get("sensor_id")
    if not isinstance(sensor_id, str) or not 1 <= len(sensor_id) <= 64:
        errors.append("sensor_id: потрібен рядок довжиною від 1 до 64 символів")

    if body.get("sensor_type") not in SENSOR_TYPES:
        errors.append(f"sensor_type: має бути одне з {sorted(SENSOR_TYPES)}")

    value = body.get("value")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        errors.append("value: потрібне скінченне число")

    unit = body.get("unit")
    if not isinstance(unit, str) or not unit.strip():
        errors.append("unit: потрібен непорожній рядок")

    loc = body.get("location")
    if not isinstance(loc, dict):
        errors.append("location: потрібен об'єкт із полями lat і lon")
    else:
        lat, lon = loc.get("lat"), loc.get("lon")
        if isinstance(lat, bool) or not isinstance(lat, (int, float)) or not -90 <= lat <= 90:
            errors.append("location.lat: число від -90 до 90")
        if isinstance(lon, bool) or not isinstance(lon, (int, float)) or not -180 <= lon <= 180:
            errors.append("location.lon: число від -180 до 180")

    measured_at = body.get("measured_at")
    try:
        moment = datetime.fromisoformat(measured_at)
        if moment.utcoffset() != timedelta(0):
            errors.append("measured_at: час має бути в UTC (закінчення Z або +00:00)")
    except (TypeError, ValueError):
        errors.append("measured_at: потрібен час у форматі ISO 8601, наприклад 2026-12-09T10:15:30.123Z")

    return errors
