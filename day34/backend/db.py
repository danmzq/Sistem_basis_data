# ──────────────────────────────────────────────────────────────────────────────
# db.py  ·  MongoDB connection singleton
# ──────────────────────────────────────────────────────────────────────────────
import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from dotenv import load_dotenv

load_dotenv()

# ── ENV CONFIG ────────────────────────────────────────────────────────────────
MONGO_HOST     = os.getenv("MONGO_HOST",     "127.0.0.1")
MONGO_PORT     = os.getenv("MONGO_PORT",     "27017")
MONGO_USER     = os.getenv("MONGO_USER",     "")
MONGO_PASSWORD = os.getenv("MONGO_PASSWORD", "")
MONGO_AUTH_DB  = os.getenv("MONGO_AUTH_DB",  "admin")
DATABASE_NAME  = os.getenv("DATABASE_NAME",  "pabrik_susu")

COLLECTION_MONITORING = os.getenv("COLLECTION_MONITORING", "monitoring_susu")
COLLECTION_ALERT      = os.getenv("COLLECTION_ALERT",      "alert")

# ── BUILD URI ─────────────────────────────────────────────────────────────────
def _build_uri() -> str:
    if MONGO_USER and MONGO_PASSWORD:
        return (
            f"mongodb://{MONGO_USER}:{MONGO_PASSWORD}"
            f"@{MONGO_HOST}:{MONGO_PORT}/"
            f"?authSource={MONGO_AUTH_DB}"
        )
    return f"mongodb://{MONGO_HOST}:{MONGO_PORT}/"

# ── SINGLETON ─────────────────────────────────────────────────────────────────
_client: MongoClient | None = None
_db = None

def get_db():
    """Return a connected DB handle. Raises RuntimeError on failure."""
    global _client, _db
    if _db is not None:
        return _db

    uri = _build_uri()
    try:
        _client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        # Verify connection immediately
        _client.admin.command("ping")
        _db = _client[DATABASE_NAME]
        print(f"[MONGODB] Connected → {MONGO_HOST}:{MONGO_PORT}/{DATABASE_NAME}")
        return _db
    except (ConnectionFailure, ServerSelectionTimeoutError) as e:
        raise RuntimeError(f"[MONGODB] Connection failed: {e}")

def get_collection(name: str):
    """Shortcut to grab a collection by name."""
    return get_db()[name]
