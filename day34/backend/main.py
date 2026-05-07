# ──────────────────────────────────────────────────────────────────────────────
# main.py  ·  Application entry-point (Flask + PyWebView)
# ──────────────────────────────────────────────────────────────────────────────
import os
import sys
import threading
import webview
from flask import Flask
from flask_cors import CORS
from api import api_bp
from db import get_db

# ── FLASK APP ─────────────────────────────────────────────────────────────────
def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app, origins=["*"])   # allow PyWebView / browser fetch
    app.register_blueprint(api_bp)
    return app


# ── STARTUP DB CHECK ──────────────────────────────────────────────────────────
def verify_db():
    try:
        get_db()
    except RuntimeError as e:
        print(str(e))
        sys.exit(1)


# ── SERVER THREAD ─────────────────────────────────────────────────────────────
def run_flask(app: Flask, host="127.0.0.1", port=5000):
    app.run(host=host, port=port, debug=False, use_reloader=False)


# ── DASHBOARD HTML PATH ───────────────────────────────────────────────────────
def get_dashboard_path() -> str:
    base = os.path.dirname(os.path.abspath(__file__))
    # Assuming dashboard lives one directory above backend/
    return os.path.join(base, "..", "iot-dashboard.html")


# ── MAIN ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    verify_db()

    app  = create_app()

    # Start Flask in a background daemon thread
    server = threading.Thread(
        target=run_flask,
        args=(app,),
        daemon=True,
        name="flask-server",
    )
    server.start()
    print("[SERVER] Flask running on http://127.0.0.1:5000")

    # Open the dashboard in a native PyWebView window
    dashboard = get_dashboard_path()
    if not os.path.isfile(dashboard):
        print(f"[WARNING] Dashboard not found at {dashboard}")
        dashboard = "http://127.0.0.1:5000"   # fallback to API root

    webview.create_window(
        title   = "NEXUS IIoT — Industrial Monitoring",
        url     = f"file:///{os.path.abspath(dashboard)}",
        width   = 1440,
        height  = 900,
        resizable=True,
    )
    webview.start(debug=False)
