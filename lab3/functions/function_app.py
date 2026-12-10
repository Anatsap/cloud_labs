
import hmac
import json
import logging
import os
import uuid
from datetime import datetime, timezone


 
import azure.functions as func
 
from validation import validate
 
app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)  
 
 
def reply(status, data):
    return func.HttpResponse(json.dumps(data, ensure_ascii=False),
                             status_code=status, mimetype="application/json")
 
 
@app.function_name(name="ingest")
@app.route(route="ingest", methods=["POST"])
@app.service_bus_queue_output(arg_name="outmsg", queue_name="%QUEUE_NAME%",
                              connection="SERVICEBUS_CONNECTION")
def ingest(req: func.HttpRequest, outmsg: func.Out[str]) -> func.HttpResponse:
    expected = os.environ.get("INGEST_API_KEY", "")
    given = req.headers.get("x-api-key", "")
    if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
        return reply(401, {"error": "неправильний або відсутній x-api-key"})
 
    try:
        body = req.get_json()
    except ValueError:
        return reply(400, {"errors": ["тіло запиту не є коректним JSON"]})
 
    errors = validate(body)
    if errors:
        logging.warning("Відхилено повідомлення: %s", errors)
        return reply(400, {"errors": errors})
 
    message_id = str(uuid.uuid4())
    body["message_id"] = message_id
    body["received_at"] = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    outmsg.set(json.dumps(body))
    return reply(202, {"message_id": message_id})
 
 
@app.function_name(name="process_reading")
@app.service_bus_queue_trigger(arg_name="msg", queue_name="%QUEUE_NAME%",
                               connection="SERVICEBUS_CONNECTION")
def process_reading(msg: func.ServiceBusMessage) -> None:
    import db                     
    import processing
    import raw
    reading = json.loads(msg.get_body().decode("utf-8"))
 
    errors = validate(reading)     
    if errors:
        raise ValueError(f"некоректне повідомлення {reading.get('message_id')}: {errors}")
    
    raw.save_raw(reading)

    if msg.delivery_count and msg.delivery_count > 1:
        logging.warning("Повторна доставка повідомлення %s (спроба %s)",
                        reading.get("message_id"), msg.delivery_count)
 
    db.ensure_schema()
 
    def work(conn):
        previous = db.previous_normal_value(conn, reading["sensor_id"],
                                            processing.parse_time(reading["measured_at"]))
        record = processing.process(reading, previous)
        return record, db.insert(conn, record)
 
    record, inserted = db.run(work)
 
    if not inserted:
        logging.info("Дублікат пропущено: %s %s", record["sensor_id"], record["measured_at"])
    elif record["is_anomaly"]:
        logging.warning("ANOMALY %s %s: %s", record["sensor_id"], record["measured_at"],
                        record["anomaly_reason"])


@app.function_name(name="get_history")
@app.route(route="sensors/{sensor_id}/history", methods=["GET"])
def get_history(req: func.HttpRequest) -> func.HttpResponse:
    import db
    sensor_id = (req.route_params.get("sensor_id") or "").strip()
    if not sensor_id:
        return reply(400, {"error": "need sensor_id in requires"})
    source = req.params.get("source", "sql").lower()
    if source not in ("sql", "nosql"):
        return reply(400, {"error": "source is 'sql' or 'nosql'"})

    if source == "nosql":
        import raw
        rows = raw.get_raw_history(sensor_id, dt_from, dt_to, limit)
        return reply(200, rows)

    

    errors = []
    dt_from = None
    dt_to = None
    limit = 50

    raw_from = req.params.get("from")
    if raw_from:
        try:
            dt_from = datetime.fromisoformat(raw_from)
            if dt_from.tzinfo is None:
                errors.append("параметр from має містити часовий пояс (наприклад, Z або +00:00)")
        except ValueError:
            errors.append("параметр from має бути у форматі ISO 8601")

    raw_to = req.params.get("to")
    if raw_to:
        try:
            dt_to = datetime.fromisoformat(raw_to)
            if dt_to.tzinfo is None:
                errors.append("параметр to має містити часовий пояс (наприклад, Z або +00:00)")
        except ValueError:
            errors.append("параметр to має бути у форматі ISO 8601")

    if dt_from and dt_to and dt_from > dt_to:
        errors.append("параметр from не може бути пізнішим за to")

    raw_limit = req.params.get("limit")
    if raw_limit is not None:
        try:
            limit = int(raw_limit)
            if not 1 <= limit <= 500:
                errors.append("параметр limit має бути цілим числом від 1 до 500")
        except ValueError:
            errors.append("параметр limit має бути цілим числом")

    if errors:
        return reply(400, {"errors": errors})

    db.ensure_schema()
    items = db.run(lambda conn: db.fetch_history(conn, sensor_id, dt_from, dt_to, limit))
    return reply(200, items)