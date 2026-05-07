# ──────────────────────────────────────────────────────────────────────────────
# services/alert_service.py  ·  Business logic for /api/alerts
# ──────────────────────────────────────────────────────────────────────────────
from datetime import datetime, timezone
from db import get_collection, COLLECTION_ALERT

DEFAULT_LIMIT = 100


def _format_timestamp(ts_value) -> str:
    if ts_value is None:
        return datetime.now(timezone.utc).isoformat()
    try:
        if isinstance(ts_value, datetime):
            return ts_value.isoformat()
        return str(ts_value)
    except Exception:
        return datetime.now(timezone.utc).isoformat()


def get_recent_alerts(limit: int = DEFAULT_LIMIT) -> list[dict]:
    """
    Fetch the most recent alerts from collection 'alert'.

    Returns:
      [
        {
          "area":        "Jalur Pasteurisasi",
          "jenis_alert": "suhu",
          "nilai":       50.9,
          "status":      "Bahaya",
          "pesan":       "Suhu pasteurisasi terlalu rendah!",
          "timestamp":   "2026-05-06T08:32:37"
        },
        ...
      ]
    Raises RuntimeError if DB is unavailable.
    """
    col = get_collection(COLLECTION_ALERT)

    try:
        cursor = col.find(
            {},
            {"_id": 0}   # exclude ObjectId
        ).sort("timestamp", -1).limit(limit)

        docs = list(cursor)
    except Exception as e:
        raise RuntimeError(f"[ALERT] Query error: {e}")

    result = []
    for doc in docs:
        try:
            result.append({
                "area":        doc.get("area", ""),
                "jenis_alert": doc.get("jenis_alert", ""),
                "nilai":       round(float(doc.get("nilai", 0)), 2),
                "status":      doc.get("status", ""),
                "pesan":       doc.get("pesan", ""),
                "timestamp":   _format_timestamp(doc.get("timestamp")),
            })
        except (TypeError, ValueError):
            continue  # skip malformed documents

    return result
