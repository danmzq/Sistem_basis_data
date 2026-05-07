"""
generate_data.py - Generate dummy data suhu mesin ke MongoDB
Database: studi_kasus | Koleksi: suhu_mesin
"""

import random
from datetime import datetime, timedelta

try:
    from pymongo import MongoClient
    from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
except ImportError:
    print("pymongo belum install")
    raise SystemExit(1)

# ── Konfigurasi ───────────────────────────────────────────────────────────────
MONGO_URI   = "mongodb://localhost:27017/"
DB_NAME     = "latihan6_225443014"
COL_NAME    = "mesin"

MESIN_LIST  = ["Mesin_A", "Mesin_B", "Mesin_C", "Mesin_D", "Mesin_E"]
TOTAL_DOCS  = 100       # jumlah dokumen yang di-insert
WINDOW_MIN  = 60        # data tersebar dalam 60 menit terakhir (UTC)

# Peluang suhu "panas" per mesin (simulasi mesin bermasalah)
OVERHEAT_PROB = {
    "Mesin_A": 0.05,   
    "Mesin_B": 0.30,   
    "Mesin_C": 0.10,
    "Mesin_D": 0.20,
    "Mesin_E": 0.05,
}

def random_suhu(nama_mesin: str) -> float:
    if random.random() < OVERHEAT_PROB.get(nama_mesin, 0.1):
        return round(random.uniform(91.0, 105.0), 2)   # di atas threshold
    return round(random.uniform(60.0, 89.9), 2)

def generate_docs(n: int) -> list:
    now = datetime.utcnow()
    docs = []
    for _ in range(n):
        nama = random.choice(MESIN_LIST)
        offset_sec = random.randint(0, WINDOW_MIN * 60)
        docs.append({
            "nama_mesin": nama,
            "suhu": random_suhu(nama),
            "timestamp": now - timedelta(seconds=offset_sec),
        })
    # Urutkan by timestamp agar lebih natural
    docs.sort(key=lambda d: d["timestamp"])
    return docs

def main():
    print("=" * 50)
    print("  Data Generator - Suhu Mesin")
    print("=" * 50)

    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        client.admin.command("ping")
    except (ConnectionFailure, ServerSelectionTimeoutError):
        print("\n[OFFLINE] Tidak bisa konek ke MongoDB. Pastikan mongod berjalan.\n")
        return

    col = client[DB_NAME][COL_NAME]

    # Hapus data lama (opsional, biar bersih)
    deleted = col.delete_many({}).deleted_count
    if deleted:
        print(f"  [INFO] {deleted} dokumen lama dihapus.")

    # Insert data baru
    docs = generate_docs(TOTAL_DOCS)
    result = col.insert_many(docs)
    print(f"  [OK]   {len(result.inserted_ids)} dokumen berhasil di-insert.")
    print(f"  DB     : {DB_NAME}")
    print(f"  Koleksi: {COL_NAME}")
    print(f"  Periode: {WINDOW_MIN} menit terakhir (UTC)")

    # Preview distribusi
    print("\n  Distribusi per mesin:")
    for m in MESIN_LIST:
        count  = sum(1 for d in docs if d["nama_mesin"] == m)
        alarms = sum(1 for d in docs if d["nama_mesin"] == m and d["suhu"] > 90)
        print(f"    {m:<12} : {count:>3} data  |  {alarms:>2} alarm")

    print("\n  Jalankan monitor.py untuk melihat dashboard.")
    print("=" * 50)

if __name__ == "__main__":
    main()