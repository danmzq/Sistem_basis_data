"""
=======================================================================
LATIHAN MANDIRI & STUDI KASUS MONGODB AGGREGATION
=======================================================================
Jalankan file ini dengan:
    python latihan_mongodb.py

Requirements:
    pip install pymongo faker

MongoDB harus berjalan di localhost:27017
=======================================================================
"""

import random
from datetime import datetime, timedelta
from pymongo import MongoClient

# ─────────────────────────────────────────────────────────────
# KONEKSI
# ─────────────────────────────────────────────────────────────
client = MongoClient("mongodb://localhost:27017/")
print("=" * 60)
print("  LATIHAN MONGODB AGGREGATION PIPELINE")
print("=" * 60)


# ═══════════════════════════════════════════════════════════════
# BAGIAN A ─ DATABASE: latihan5
# ═══════════════════════════════════════════════════════════════
db5 = client["latihan5"]

# ───────────────────────────────────────────────────────────────
# A.0  GENERATE DATA DUMMY: data_sensor (5000 dokumen)
# ───────────────────────────────────────────────────────────────
print("\n[A.0] Membuat koleksi data_sensor (5000 dokumen) ...")
db5.drop_collection("data_sensor")
db5.drop_collection("sensor_info")

SENSOR_IDS   = [f"S{i:03d}" for i in range(1, 21)]   # S001 – S020
CATEGORIES   = ["temperature", "humidity", "pressure", "vibration"]
NOW          = datetime.utcnow()

sensor_docs = []
for _ in range(5000):
    ts = NOW - timedelta(
        days=random.randint(0, 13),          # 14 hari ke belakang
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    sensor_docs.append({
        "sensor_id": random.choice(SENSOR_IDS),
        "nilai":     round(random.uniform(50.0, 100.0), 2),
        "timestamp": ts,
        "category":  random.choice(CATEGORIES),
    })

db5["data_sensor"].insert_many(sensor_docs)
print(f"   ✓ Inserted {len(sensor_docs)} dokumen ke data_sensor")

# ───────────────────────────────────────────────────────────────
# A.0b  GENERATE DATA DUMMY: sensor_info
# ───────────────────────────────────────────────────────────────
lokasi_list = ["Ruang A", "Ruang B", "Lantai 1", "Lantai 2", "Gudang"]
sensor_info_docs = [
    {
        "sensor_id": sid,
        "nama":      f"Sensor {sid}",
        "lokasi":    random.choice(lokasi_list),
        "tipe":      random.choice(CATEGORIES),
    }
    for sid in SENSOR_IDS
]
db5["sensor_info"].insert_many(sensor_info_docs)
print(f"   ✓ Inserted {len(sensor_info_docs)} dokumen ke sensor_info")


# ───────────────────────────────────────────────────────────────
# A.1  Rata‑rata nilai per sensor_id pada 7 hari terakhir
# ───────────────────────────────────────────────────────────────
print("\n" + "─" * 60)
print("[A.1] Rata-rata nilai per sensor_id (7 hari terakhir)")
print("─" * 60)

tujuh_hari_lalu = NOW - timedelta(days=7)

pipeline_a1 = [
    # STAGE 1 ── Filter dokumen ≤ 7 hari terakhir
    {
        "$match": {
            "timestamp": {"$gte": tujuh_hari_lalu}
        }
    },
    # STAGE 2 ── Kelompokkan per sensor_id, hitung rata-rata nilai
    {
        "$group": {
            "_id":          "$sensor_id",
            "rata_rata":    {"$avg": "$nilai"},
            "jumlah_data":  {"$sum": 1},
        }
    },
    # STAGE 3 ── Urutkan sensor_id ascending
    {
        "$sort": {"_id": 1}
    },
    # STAGE 4 ── Rename field _id → sensor_id dan bulatkan nilai
    {
        "$project": {
            "_id":         0,
            "sensor_id":   "$_id",
            "rata_rata":   {"$round": ["$rata_rata", 2]},
            "jumlah_data": 1,
        }
    },
]

hasil_a1 = list(db5["data_sensor"].aggregate(pipeline_a1))
print(f"   Jumlah sensor ditemukan: {len(hasil_a1)}")
for r in hasil_a1[:5]:
    print(f"   {r}")
print("   ... (tampil 5 pertama)")

"""
PENJELASAN STAGE A.1:
  $match    → menyaring dokumen di 7 hari terakhir menggunakan $gte
  $group    → mengelompokkan per sensor_id, menghitung rata-rata ($avg)
              dan jumlah dokumen ($sum: 1)
  $sort     → mengurutkan hasil berdasarkan sensor_id ascending
  $project  → memformat output: ganti _id jadi sensor_id, bulatkan angka
"""


# ───────────────────────────────────────────────────────────────
# A.2  Sensor dengan nilai > 90 minimal 3 kali
# ───────────────────────────────────────────────────────────────
print("\n" + "─" * 60)
print("[A.2] Sensor dengan nilai > 90 minimal 3 kali")
print("─" * 60)

pipeline_a2 = [
    # STAGE 1 ── Kelompokkan per sensor_id
    #            Hitung berapa kali nilai di atas 90 ($sum kondisional)
    {
        "$group": {
            "_id": "$sensor_id",
            "count_above_90": {
                "$sum": {
                    "$cond": [{"$gt": ["$nilai", 90]}, 1, 0]
                }
            },
            "semua_nilai": {"$push": "$nilai"},   # opsional: kumpulkan nilai
        }
    },
    # STAGE 2 ── Filter hanya yang muncul ≥ 3 kali
    {
        "$match": {
            "count_above_90": {"$gte": 3}
        }
    },
    # STAGE 3 ── Urutkan berdasarkan count terbanyak
    {
        "$sort": {"count_above_90": -1}
    },
    # STAGE 4 ── Rapikan output
    {
        "$project": {
            "_id":           0,
            "sensor_id":     "$_id",
            "count_above_90": 1,
        }
    },
]

hasil_a2 = list(db5["data_sensor"].aggregate(pipeline_a2))
print(f"   Sensor dengan nilai >90 minimal 3 kali: {len(hasil_a2)} sensor")
for r in hasil_a2[:5]:
    print(f"   {r}")

"""
PENJELASAN STAGE A.2:
  $group    → $sum dengan $cond: tambahkan 1 jika nilai > 90, else 0.
              $push mengumpulkan semua nilai ke dalam array (opsional).
  $match    → hanya loloskan dokumen dengan count_above_90 ≥ 3
  $sort     → sensor paling banyak "above 90" tampil di atas
  $project  → bersihkan output
"""


# ───────────────────────────────────────────────────────────────
# A.3  Tambah field jam, rata‑rata per jam per sensor
# ───────────────────────────────────────────────────────────────
print("\n" + "─" * 60)
print("[A.3] Rata-rata nilai per jam per sensor")
print("─" * 60)

pipeline_a3 = [
    # STAGE 1 ── Tambahkan field jam dari timestamp menggunakan $addFields
    {
        "$addFields": {
            "jam": {"$hour": "$timestamp"}
        }
    },
    # STAGE 2 ── Kelompokkan per sensor_id + jam, hitung rata-rata
    {
        "$group": {
            "_id": {
                "sensor_id": "$sensor_id",
                "jam":       "$jam",
            },
            "rata_rata_per_jam": {"$avg": "$nilai"},
            "jumlah":           {"$sum": 1},
        }
    },
    # STAGE 3 ── Urutkan berdasarkan sensor dan jam
    {
        "$sort": {"_id.sensor_id": 1, "_id.jam": 1}
    },
    # STAGE 4 ── Rapikan output
    {
        "$project": {
            "_id":              0,
            "sensor_id":        "$_id.sensor_id",
            "jam":              "$_id.jam",
            "rata_rata_per_jam":{"$round": ["$rata_rata_per_jam", 2]},
            "jumlah":           1,
        }
    },
]

hasil_a3 = list(db5["data_sensor"].aggregate(pipeline_a3))
print(f"   Total kombinasi sensor×jam: {len(hasil_a3)}")
for r in hasil_a3[:5]:
    print(f"   {r}")

"""
PENJELASAN STAGE A.3:
  $addFields → menambahkan field baru 'jam' dari $hour: "$timestamp"
               tanpa menghapus field lain
  $group     → compound _id: {sensor_id, jam} → rata-rata per kombinasi
  $sort      → urutkan agar mudah dibaca
  $project   → format output yang bersih
"""


# ───────────────────────────────────────────────────────────────
# A.4  Lookup sensor_info → tampilkan nama sensor
# ───────────────────────────────────────────────────────────────
print("\n" + "─" * 60)
print("[A.4] Join dengan sensor_info untuk menampilkan nama sensor")
print("─" * 60)

pipeline_a4 = [
    # STAGE 1 ── Rata-rata per sensor (ringkas dulu datanya)
    {
        "$group": {
            "_id":       "$sensor_id",
            "rata_rata": {"$avg": "$nilai"},
            "total":     {"$sum": 1},
        }
    },
    # STAGE 2 ── JOIN dengan koleksi sensor_info
    {
        "$lookup": {
            "from":         "sensor_info",   # koleksi tujuan join
            "localField":   "_id",           # field di data_sensor (hasil group)
            "foreignField": "sensor_id",     # field di sensor_info
            "as":           "info",          # nama array hasil join
        }
    },
    # STAGE 3 ── Unwind array hasil lookup (1 dokumen per sensor)
    {
        "$unwind": {
            "path":                       "$info",
            "preserveNullAndEmptyArrays": True,   # tetap tampil walau tidak ada info
        }
    },
    # STAGE 4 ── Rapikan output
    {
        "$project": {
            "_id":       0,
            "sensor_id": "$_id",
            "nama":      "$info.nama",
            "lokasi":    "$info.lokasi",
            "rata_rata": {"$round": ["$rata_rata", 2]},
            "total":     1,
        }
    },
    # STAGE 5 ── Urutkan
    {
        "$sort": {"sensor_id": 1}
    },
]

hasil_a4 = list(db5["data_sensor"].aggregate(pipeline_a4))
print(f"   Sensor dengan nama: {len(hasil_a4)}")
for r in hasil_a4[:5]:
    print(f"   {r}")

"""
PENJELASAN STAGE A.4:
  $group   → agregasi awal untuk meringkas data per sensor
  $lookup  → LEFT JOIN dengan sensor_info berdasarkan sensor_id
  $unwind  → memecah array hasil lookup menjadi 1 dokumen per sensor
             preserveNullAndEmptyArrays=True agar sensor tanpa info
             tidak hilang dari hasil
  $project → pilih field yang diperlukan dan format output
  $sort    → urutkan hasil
"""


# ═══════════════════════════════════════════════════════════════
# BAGIAN B ─ STUDI KASUS: ANALISIS OEE PRODUKSI
# ═══════════════════════════════════════════════════════════════
db_prod = client["studi_kasus_oee"]
print("\n" + "=" * 60)
print("  STUDI KASUS: ANALISIS EFEKTIVITAS PRODUKSI (OEE)")
print("=" * 60)

# ───────────────────────────────────────────────────────────────
# B.0  GENERATE DATA DUMMY: produksi_harian (200+ dokumen)
# ───────────────────────────────────────────────────────────────
print("\n[B.0] Membuat koleksi produksi_harian (240 dokumen) ...")
db_prod.drop_collection("produksi_harian")

MESIN  = [f"M{i:02d}" for i in range(1, 9)]   # M01 – M08
SHIFTS = ["Pagi", "Siang", "Malam"]
BASE_DATE = datetime(2025, 1, 1)

prod_docs = []
for mesin in MESIN:
    for hari in range(10):                     # 10 hari × 8 mesin × 3 shift = 240
        tanggal = BASE_DATE + timedelta(days=hari)
        for shift in SHIFTS:
            target        = random.randint(200, 400)
            actual_ok     = random.randint(int(target * 0.55), target)
            actual_reject = random.randint(0, max(1, int(actual_ok * 0.15)))
            dur_tersedia  = random.randint(400, 480)
            dur_operasi   = random.randint(int(dur_tersedia * 0.6), dur_tersedia)

            prod_docs.append({
                "mesin":                 mesin,
                "tanggal":               tanggal,
                "shift":                 shift,
                "target":                target,
                "actual_ok":             actual_ok,
                "actual_reject":         actual_reject,
                "durasi_operasi_menit":  dur_operasi,
                "durasi_tersedia_menit": dur_tersedia,
            })

db_prod["produksi_harian"].insert_many(prod_docs)
print(f"   ✓ Inserted {len(prod_docs)} dokumen ke produksi_harian")


# ───────────────────────────────────────────────────────────────
# B.1  OEE per mesin per bulan
# ───────────────────────────────────────────────────────────────
print("\n" + "─" * 60)
print("[B.1] OEE per mesin per bulan")
print("─" * 60)

"""
Rumus OEE kasar:
  OEE = Availability × Performance × Quality
      = (durasi_operasi / durasi_tersedia)
        × (actual_ok / target)
        × (actual_ok / (actual_ok + actual_reject))

Karena kita bekerja pada level AGGREGATE (banyak shift),
kita jumlahkan dulu semua komponen, baru hitung rasio.
"""

pipeline_b1 = [
    # STAGE 1 ── Kelompokkan per mesin + bulan, jumlahkan semua komponen
    {
        "$group": {
            "_id": {
                "mesin": "$mesin",
                "bulan": {"$month": "$tanggal"},
                "tahun": {"$year":  "$tanggal"},
            },
            "total_target":         {"$sum": "$target"},
            "total_actual_ok":      {"$sum": "$actual_ok"},
            "total_actual_reject":  {"$sum": "$actual_reject"},
            "total_operasi":        {"$sum": "$durasi_operasi_menit"},
            "total_tersedia":       {"$sum": "$durasi_tersedia_menit"},
        }
    },
    # STAGE 2 ── Hitung OEE dan komponennya dengan $addFields
    {
        "$addFields": {
            # Availability = durasi operasi / durasi tersedia
            "availability": {
                "$divide": ["$total_operasi", "$total_tersedia"]
            },
            # Performance = actual_ok / target
            "performance": {
                "$divide": ["$total_actual_ok", "$total_target"]
            },
            # Quality = actual_ok / (actual_ok + actual_reject)
            "quality": {
                "$divide": [
                    "$total_actual_ok",
                    {"$add": ["$total_actual_ok", "$total_actual_reject"]}
                ]
            },
        }
    },
    {
        "$addFields": {
            # OEE = Availability × Performance × Quality
            "OEE": {
                "$multiply": ["$availability", "$performance", "$quality"]
            }
        }
    },
    # STAGE 3 ── Rapikan output
    {
        "$project": {
            "_id":         0,
            "mesin":       "$_id.mesin",
            "bulan":       "$_id.bulan",
            "tahun":       "$_id.tahun",
            "availability":{"$round": ["$availability", 4]},
            "performance": {"$round": ["$performance",  4]},
            "quality":     {"$round": ["$quality",      4]},
            "OEE":         {"$round": ["$OEE",          4]},
            "total_actual_ok":     1,
            "total_target":        1,
        }
    },
    # STAGE 4 ── Urutkan
    {
        "$sort": {"mesin": 1, "bulan": 1}
    },
]

hasil_b1 = list(db_prod["produksi_harian"].aggregate(pipeline_b1))
print(f"   Total baris OEE: {len(hasil_b1)}")
for r in hasil_b1[:6]:
    print(f"   {r}")

"""
PENJELASAN STAGE B.1:
  $group      → compound _id {mesin, bulan, tahun} agar dapat
                mengelompokkan per mesin per bulan.
                Semua field numerik dijumlahkan dengan $sum.
  $addFields  → menghitung tiga komponen OEE:
                  Availability  = total_operasi / total_tersedia
                  Performance   = total_actual_ok / total_target
                  Quality       = total_ok / (ok + reject)
                lalu OEE = perkalian ketiganya.
                Dua $addFields terpisah karena stage kedua
                mereferensikan field dari stage pertama.
  $project    → memilih dan memformat field output, $round untuk 4 desimal
  $sort       → mesin dan bulan terurut ascending
"""


# ───────────────────────────────────────────────────────────────
# B.2  Mesin dengan OEE < 80% (0.8)
# ───────────────────────────────────────────────────────────────
print("\n" + "─" * 60)
print("[B.2] Mesin dengan OEE < 0.8 (80%)")
print("─" * 60)

pipeline_b2 = pipeline_b1 + [
    # STAGE tambahan ── Filter OEE di bawah 80%
    {
        "$match": {
            "OEE": {"$lt": 0.8}
        }
    },
    {
        "$sort": {"OEE": 1}    # paling rendah tampil di atas
    },
]

hasil_b2 = list(db_prod["produksi_harian"].aggregate(pipeline_b2))
print(f"   Mesin dengan OEE < 80%: {len(hasil_b2)} entri")
for r in hasil_b2:
    status = "⚠ CRITICAL" if r["OEE"] < 0.6 else "⚠ LOW"
    print(f"   {status}  Mesin={r['mesin']}  Bulan={r['bulan']}  OEE={r['OEE']:.2%}")

"""
PENJELASAN STAGE B.2:
  Pipeline B.2 adalah kelanjutan dari B.1 dengan tambahan:
  $match  → hanya loloskan dokumen di mana OEE < 0.8
  $sort   → urutkan ascending agar mesin paling buruk tampil pertama
"""


# ───────────────────────────────────────────────────────────────
# B.3  Distribusi produksi per shift (bucket)
# ───────────────────────────────────────────────────────────────
print("\n" + "─" * 60)
print("[B.3] Distribusi jumlah produksi per shift (bucket)")
print("─" * 60)

pipeline_b3 = [
    # STAGE 1 ── Kelompokkan per shift untuk mendapat total actual_ok
    {
        "$group": {
            "_id":       "$shift",
            "total_ok":  {"$sum": "$actual_ok"},
            "rata_ok":   {"$avg": "$actual_ok"},
            "jumlah_shift": {"$sum": 1},
        }
    },
    # STAGE 2 ── Buat bucket berdasarkan rata-rata produksi per shift
    # (pakai $bucket pada data mentah, bukan hasil group)
    {
        "$project": {
            "_id":         0,
            "shift":       "$_id",
            "total_ok":    1,
            "rata_ok":     {"$round": ["$rata_ok", 1]},
            "jumlah_shift":1,
            # Tentukan kategori bucket secara manual
            "bucket": {
                "$switch": {
                    "branches": [
                        {"case": {"$lt":  ["$rata_ok", 150]}, "then": "Rendah (<150)"},
                        {"case": {"$lt":  ["$rata_ok", 250]}, "then": "Sedang (150-250)"},
                        {"case": {"$gte": ["$rata_ok", 250]}, "then": "Tinggi (≥250)"},
                    ],
                    "default": "Unknown",
                }
            },
        }
    },
    {"$sort": {"shift": 1}},
]

hasil_b3 = list(db_prod["produksi_harian"].aggregate(pipeline_b3))
print("   Distribusi per shift:")
for r in hasil_b3:
    print(f"   Shift={r['shift']:6s}  total={r['total_ok']:6d}  rata={r['rata_ok']:6.1f}  bucket={r['bucket']}")

# Tambahan: $bucketAuto pada actual_ok secara keseluruhan
pipeline_b3b = [
    {
        "$bucketAuto": {
            "groupBy": "$actual_ok",
            "buckets": 5,
            "output": {
                "count":    {"$sum": 1},
                "rata_ok":  {"$avg": "$actual_ok"},
            }
        }
    }
]
hasil_b3b = list(db_prod["produksi_harian"].aggregate(pipeline_b3b))
print("\n   $bucketAuto actual_ok (5 bucket otomatis):")
for r in hasil_b3b:
    print(f"   Range {r['_id']['min']:>4} – {r['_id']['max']:>4}  | count={r['count']:>4}  | avg_ok={r['rata_ok']:.1f}")

"""
PENJELASAN STAGE B.3:
  $group      → jumlahkan dan rata-ratakan actual_ok per shift
  $project    → tambahkan field bucket dengan $switch/$cond untuk
                mengkategorikan tingkat produksi secara manual
  $bucketAuto → alternatif otomatis: MongoDB menentukan rentang bucket
                sendiri berdasarkan distribusi data aktual
"""

# ───────────────────────────────────────────────────────────────
# RINGKASAN AKHIR
# ───────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("  SELESAI — Semua pipeline berhasil dijalankan")
print("=" * 60)
print(f"\n  Database latihan5      : {db5.name}")
print(f"    data_sensor          : {db5['data_sensor'].count_documents({})} dokumen")
print(f"    sensor_info          : {db5['sensor_info'].count_documents({})} dokumen")
print(f"\n  Database studi_kasus_oee: {db_prod.name}")
print(f"    produksi_harian      : {db_prod['produksi_harian'].count_documents({})} dokumen")
print(f"    OEE entries dihitung : {len(hasil_b1)}")
print(f"    Mesin OEE < 80%      : {len(hasil_b2)}\n")

client.close()
