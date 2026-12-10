import json
import os
from datetime import timezone

from azure.core.exceptions import ResourceExistsError
from azure.data.tables import TableClient

_client = None


def _get_client() -> TableClient:
    global _client
    if _client is None:
        conn_str = os.environ["RAW_TABLE_CONNECTION"]
        table_name = os.environ.get("RAW_TABLE_NAME", "rawmeasurements")
        _client = TableClient.from_connection_string(conn_str=conn_str, table_name=table_name)
    return _client


def _escape_odata(value: str) -> str:
    return value.replace("'", "''")


def save_raw(reading: dict) -> bool:
    entity = {
        "PartitionKey": reading["sensor_id"],
        "RowKey": reading["measured_at"],
        "sensor_type": reading["sensor_type"],
        "value": float(reading["value"]),
        "unit": reading["unit"],
        "lat": float(reading["location"]["lat"]),
        "lon": float(reading["location"]["lon"]),
        "message_id": reading.get("message_id") or "",
        "received_at": reading.get("received_at") or "",
        "raw_json": json.dumps(reading, ensure_ascii=False),
    }
    if "object_key" in reading and reading["object_key"] is not None:
        entity["object_key"] = reading["object_key"]

    try:
        _get_client().create_entity(entity=entity)
        return True
    except ResourceExistsError:
        return False


def get_raw_history(sensor_id: str, dt_from, dt_to, limit: int) -> list[dict]:
    from_str = dt_from.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    to_str = dt_to.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    sid = _escape_odata(sensor_id)
    flt = (
        f"PartitionKey eq '{sid}' "
        f"and RowKey ge '{_escape_odata(from_str)}' "
        f"and RowKey le '{_escape_odata(to_str)}'"
    )

    entities = list(_get_client().query_entities(query_filter=flt))
    entities.sort(key=lambda e: e["RowKey"], reverse=True)

    items = []
    for e in entities[:limit]:
        items.append({
            "sensor_id": e["PartitionKey"],
            "measured_at": e["RowKey"],
            "sensor_type": e["sensor_type"],
            "value": e["value"],
            "unit": e["unit"],
            "location": {"lat": e["lat"], "lon": e["lon"]},
            "message_id": e.get("message_id") or None,
            "received_at": e.get("received_at") or None,
        })
    return items