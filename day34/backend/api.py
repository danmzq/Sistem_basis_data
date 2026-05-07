# ──────────────────────────────────────────────────────────────────────────────
# api.py  ·  Flask blueprint — all HTTP endpoints
# ──────────────────────────────────────────────────────────────────────────────
from flask import Blueprint, jsonify, request
from services.monitoring_service import get_latest_per_area
from services.alert_service import get_recent_alerts

api_bp = Blueprint("api", __name__, url_prefix="/api")

# ── /api/data ─────────────────────────────────────────────────────────────────
@api_bp.route("/data", methods=["GET"])
def data():
    """
    Return latest sensor reading per area.

    Response:
      {
        "Tangki Susu Utama": {
          "online":    true,
          "sensors":   { "suhu": 5.9, "pressure": 2.6, "level": 85.4, "ph": 6.8 },
          "timestamp": "2026-05-06T08:29:29"
        }
      }
    """
    try:
        result = get_latest_per_area()
        if not result:
            return jsonify({"error": "No monitoring data found"}), 404
        return jsonify(result), 200
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        return jsonify({"error": f"Internal server error: {e}"}), 500


# ── /api/alerts ───────────────────────────────────────────────────────────────
@api_bp.route("/alerts", methods=["GET"])
def alerts():
    """
    Return recent alerts, newest first.

    Query param:
      ?limit=100  (default 100)

    Response:
      [
        {
          "area":        "Jalur Pasteurisasi",
          "jenis_alert": "suhu",
          "nilai":       50.9,
          "status":      "Bahaya",
          "pesan":       "Suhu pasteurisasi terlalu rendah!",
          "timestamp":   "2026-05-06T08:32:37"
        }
      ]
    """
    try:
        limit = int(request.args.get("limit", 100))
        limit = max(1, min(limit, 500))   # clamp to [1, 500]
        result = get_recent_alerts(limit)
        return jsonify(result), 200
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        return jsonify({"error": f"Internal server error: {e}"}), 500
