from pymongo import MongoClient

# =========================
# KONFIGURASI
# =========================

USERNAME = "c1"
PASSWORD = "apaan"

HOST = "170.106.137.233"
PORT = 948
# mongodb://c1:apaan@170.106.137.233:948/
# AUTH_DB = "admin"

DB_NAME = "kelompok1_pabrik_susu_enak_banget"
COLLECTION_NAME = "alert"

# =========================
# URI CONNECTION
# =========================

MONGO_URI = (
    f"mongodb://{USERNAME}:{PASSWORD}"
    f"@{HOST}:{PORT}/"
)

# =========================
# CONNECT
# =========================

client = MongoClient(MONGO_URI)

db = client[DB_NAME]
collection = db[COLLECTION_NAME]

# =========================
# FIND DATA
# =========================

data = collection.find()

for d in data:
    print(d)