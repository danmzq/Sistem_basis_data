# ──────────────────────────────────────────────────────────────────────────────
# services/monitoring_service.py  ·  Business logic for /api/data
# ──────────────────────────────────────────────────────────────────────────────
from datetime import datetime, timezone
from db import get_collection, COLLECTION_MONITORING

# Sensor keys expected per area
SENSOR_KEYS = {"suhu", "pressure", "level", "ph", "flow_rate"}

# How many seconds before an area is considered "offline"
ONLINE_THRESHOLD_SECONDS = 30


def _is_online(ts_value) -> bool:
    """Return True if the document timestamp is within ONLINE_THRESHOLD_SECONDS."""
    if ts_value is None:
        return False
    try:
        if isinstance(ts_value, datetime):
            ts = ts_value
        else:
            ts = datetime.fromisoformat(str(ts_value))

        # Make both offset-aware for comparison
        now = datetime.now(timezone.utc)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        delta = (now - ts).total_seconds()
        return delta <= ONLINE_THRESHOLD_SECONDS
    except Exception:
        return False


def _format_timestamp(ts_value) -> str:
    """Return ISO-formatted timestamp string."""
    if ts_value is None:
        return datetime.now(timezone.utc).isoformat()
    try:
        if isinstance(ts_value, datetime):
            return ts_value.isoformat()
        return str(ts_value)
    except Exception:
        return datetime.now(timezone.utc).isoformat()


def _extract_sensors(doc: dict) -> dict:
    """Pull only numeric sensor fields from a MongoDB document."""
    sensors = {}
    for key in SENSOR_KEYS:
        if key in doc:
            try:
                sensors[key] = round(float(doc[key]), 2)
            except (TypeError, ValueError):
                pass  # skip malformed values
    return sensors


def get_latest_per_area() -> dict:
    """
    Aggregation pipeline:
      1. Sort by timestamp DESC
      2. Group by area → keep first document per area
      3. Build response dict keyed by area name

    Returns:
      {
        "Tangki Susu Utama": {
          "online": True,
          "sensors": { "suhu": 5.9, ... },
          "timestamp": "2026-05-06T08:29:29"
        },
        ...
      }
    Raises RuntimeError if DB is unavailable.
    """
    col = get_collection(COLLECTION_MONITORING)

    pipeline = [
        {"$sort":  {"timestamp": -1}},
        {"$group": {
            "_id":       "$area",
            "timestamp": {"$first": "$timestamp"},
            "suhu":      {"$first": "$suhu"},
            "pressure":  {"$first": "$pressure"},
            "level":     {"$first": "$level"},
            "ph":        {"$first": "$ph"},
            "flow_rate": {"$first": "$flow_rate"},
        }},
    ]

    try:
        docs = list(col.aggregate(pipeline))
    except Exception as e:
        raise RuntimeError(f"[MONITORING] Aggregation error: {e}")

    if not docs:
        return {}

    result = {}
    for doc in docs:
        area = doc.get("_id")
        if not area:
            continue

        sensors  = _extract_sensors(doc)
        ts_value = doc.get("timestamp")
        online   = _is_online(ts_value)

        result[area] = {
            "online":    online,
            "sensors":   sensors,
            "timestamp": _format_timestamp(ts_value),
        }

    return result
