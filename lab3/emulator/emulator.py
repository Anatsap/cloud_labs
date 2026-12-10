import asyncio
import json
import logging
import os
import random
import signal
from datetime import datetime, timezone
import aiohttp

MIN_MS = 20
MAX_MS = 100

PROFILES = {
    "temperature": {"start": 21.5, "step": 0.3, "min": -20.0, "max": 60.0, "spike": 145.0},
    "humidity": {"start": 48.0, "step": 0.6, "min": 5.0, "max": 98.0, "spike": 135.0},
    "illuminance": {"start": 400.0, "step": 20.0, "min": 0.0, "max": 50000.0, "spike": -25.0},
}

log = logging.getLogger("emulator")


def load_config() -> dict:
    cfg_path = os.getenv("CONFIG_FILE", os.path.join(os.path.dirname(__file__), "config.json"))
    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    cfg["target_url"] = os.getenv("TARGET_URL", cfg["target_url"])
    cfg["api_key"] = os.getenv("API_KEY", cfg["api_key"])
    cfg["duration_s"] = float(os.getenv("DURATION_S", cfg.get("duration_s", 0)))
    cfg["log_every_s"] = float(os.getenv("LOG_EVERY_S", cfg.get("log_every_s", 5)))
    cfg["anomaly_rate"] = float(os.getenv("ANOMALY_RATE", cfg.get("anomaly_rate", 0.05)))

    for s in cfg["sensors"]:
        env_key = f"{s['sensor_type'].upper()}_INTERVAL_MS"
        s["interval_ms"] = int(os.getenv(env_key, s["interval_ms"]))
        if not (MIN_MS <= s["interval_ms"] <= MAX_MS):
            raise SystemExit(f"{s['sensor_id']}: interval_ms must be between {MIN_MS} and {MAX_MS}")

    return cfg


class SensorState:
    def __init__(self, spec: dict):
        self.sensor_id = spec["sensor_id"]
        self.sensor_type = spec["sensor_type"]
        self.unit = spec["unit"]
        self.interval_s = spec["interval_ms"] / 1000.0
        self.location = spec["location"]
        self.profile = PROFILES[self.sensor_type]
        self.current = self.profile["start"]
        self.sent = 0
        self.errors = 0

    def next_payload(self, anomaly_rate: float) -> dict:
        p = self.profile
        if random.random() < anomaly_rate:
            val = p["spike"]
        else:
            self.current = max(p["min"], min(p["max"], self.current + random.gauss(0, p["step"])))
            val = round(self.current, 2)

        now_iso = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        return {
            "sensor_id": self.sensor_id,
            "sensor_type": self.sensor_type,
            "value": val,
            "unit": self.unit,
            "location": self.location,
            "measured_at": now_iso,
        }


async def send_one(session: aiohttp.ClientSession, url: str, api_key: str, sensor: SensorState, payload: dict) -> None:
    headers = {"x-api-key": api_key, "Content-Type": "application/json"}
    try:
        async with session.post(url, json=payload, headers=headers) as resp:
            if 200 <= resp.status < 300:
                sensor.sent += 1
            else:
                sensor.errors += 1
                log.warning("sensor=%s http_status=%s", sensor.sensor_id, resp.status)
    except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
        sensor.errors += 1
        log.warning("sensor=%s error=%s", sensor.sensor_id, exc)


async def sensor_loop(session: aiohttp.ClientSession, cfg: dict, sensor: SensorState, stop: asyncio.Event) -> None:
    in_flight = set()
    while not stop.is_set():
        payload = sensor.next_payload(cfg["anomaly_rate"])
        task = asyncio.create_task(send_one(session, cfg["target_url"], cfg["api_key"], sensor, payload))
        in_flight.add(task)
        task.add_done_callback(in_flight.discard)
        await asyncio.sleep(sensor.interval_s)
    if in_flight:
        await asyncio.gather(*in_flight, return_exceptions=True)


async def stats_loop(sensors: list[SensorState], every_s: float, stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await asyncio.wait_for(stop.wait(), timeout=every_s)
        except asyncio.TimeoutError:
            total_sent = sum(s.sent for s in sensors)
            total_err = sum(s.errors for s in sensors)
            details = ", ".join(f"{s.sensor_id}(sent={s.sent},err={s.errors})" for s in sensors)
            log.info("total_sent=%d total_errors=%d | %s", total_sent, total_err, details)


async def main() -> None:
    cfg = load_config()
    sensors = [SensorState(s) for s in cfg["sensors"]]

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:
            pass

    if cfg["duration_s"] > 0:
        loop.call_later(cfg["duration_s"], stop.set)

    log.info("target=%s duration_s=%s sensors=%d", cfg["target_url"], cfg["duration_s"], len(sensors))
    timeout = aiohttp.ClientTimeout(total=5)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        reporter = asyncio.create_task(stats_loop(sensors, cfg["log_every_s"], stop))
        await asyncio.gather(*(sensor_loop(session, cfg, s, stop) for s in sensors))
        stop.set()
        await reporter

    total_sent = sum(s.sent for s in sensors)
    total_err = sum(s.errors for s in sensors)
    log.info("DONE total_sent=%d total_errors=%d", total_sent, total_err)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    asyncio.run(main())