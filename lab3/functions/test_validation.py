from validation import validate

ok = {
    "sensor_id": "temp-01", "sensor_type": "temperature", "value": 21.5, "unit": "C",
    "location": {"lat": 49.8397, "lon": 24.0297}, "measured_at": "2026-12-09T10:15:30.123Z",
}

def with_(**changes):
    return {**ok, **changes}

assert validate(ok) == []
assert validate(with_(value=-3)) == []                                    
assert validate(with_(measured_at="2026-12-09T12:15:30+02:00")) != []     
assert validate(with_(measured_at="2026-12-09T10:15:30")) != []           
assert validate(with_(measured_at="вчора")) != []
assert validate(with_(sensor_type="pressure")) != []
assert validate(with_(value="21")) != []
assert validate(with_(value=True)) != []
assert validate(with_(value=float("nan"))) != []
assert validate(with_(unit="")) != []
assert validate(with_(location={"lat": 100, "lon": 0})) != []
assert validate(with_(location={"lat": 1})) != []
assert validate(with_(sensor_id="")) != []
assert validate([1, 2]) != []
bad = dict(ok); del bad["sensor_id"]; del bad["unit"]
assert len(validate(bad)) == 2
print("validate(): all validations are alright")
