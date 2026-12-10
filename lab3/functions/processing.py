from datetime import datetime
 
RULES = {
    "temperature": {"unit": "C",  "min": -40.0, "max": 60.0,     "max_jump": 5.0},
    "humidity":    {"unit": "%",  "min": 0.0,   "max": 100.0,    "max_jump": 15.0},
    "illuminance": {"unit": "lx", "min": 0.0,   "max": 100000.0, "max_jump": 5000.0},
}
 
 
def parse_time(text):
    """ISO 8601 -> datetime із часовим поясом (формат уже перевірено приймачем)."""
    return datetime.fromisoformat(text)
 
 
def _to_celsius(value, unit):
    u = unit.strip().replace("°", "")
    if u == "C":
        return value
    if u == "F":
        return (value - 32) * 5 / 9
    if u == "K":
        return value - 273.15
    raise ValueError(f"невідома одиниця температури: {unit!r}")
 
 
def _to_percent(value, unit):
    if unit.strip() == "%":
        return value
    raise ValueError(f"невідома одиниця вологості: {unit!r}")
 
 
def _to_lux(value, unit):
    u = unit.strip().lower()
    if u == "lx":
        return value
    if u == "klx":
        return value * 1000
    raise ValueError(f"невідома одиниця освітленості: {unit!r}")
 
 
def _finish(reading, normalized, previous):
    rules = RULES[reading["sensor_type"]]
    normalized = round(normalized, 3)
    reasons = []
 
    if not rules["min"] <= normalized <= rules["max"]:
        reasons.append(f"значення {normalized} {rules['unit']} поза допустимим діапазоном "
                       f"[{rules['min']}; {rules['max']}]")
 
    deviation = None
    if previous is not None:
        deviation = round(normalized - previous, 3)
        if abs(deviation) > rules["max_jump"]:
            reasons.append(f"різка зміна на {deviation:+} {rules['unit']} відносно попереднього значення {previous}")
 
    received_at = reading.get("received_at")
    return {
        "sensor_id": reading["sensor_id"],
        "measured_at": parse_time(reading["measured_at"]),
        "sensor_type": reading["sensor_type"],
        "value": reading["value"],
        "unit": reading["unit"],
        "value_normalized": normalized,
        "unit_normalized": rules["unit"],
        "deviation": deviation,
        "is_anomaly": bool(reasons),
        "anomaly_reason": "; ".join(reasons) if reasons else None,
        "lat": reading["location"]["lat"],
        "lon": reading["location"]["lon"],
        "message_id": reading.get("message_id"),
        "received_at": parse_time(received_at) if received_at else None,
    }
 
 
def process_temperature(reading, previous):
    return _finish(reading, _to_celsius(reading["value"], reading["unit"]), previous)
 
 
def process_humidity(reading, previous):
    return _finish(reading, _to_percent(reading["value"], reading["unit"]), previous)
 
 
def process_illuminance(reading, previous):
    return _finish(reading, _to_lux(reading["value"], reading["unit"]), previous)
 
 
HANDLERS = {
    "temperature": process_temperature,
    "humidity": process_humidity,
    "illuminance": process_illuminance,
}
 
 
def process(reading, previous):
    """Диспетчер: обирає обробник за sensor_type."""
    handler = HANDLERS.get(reading["sensor_type"])
    if handler is None:
        raise ValueError(f"немає обробника для типу {reading['sensor_type']!r}")
    return handler(reading, previous)
 