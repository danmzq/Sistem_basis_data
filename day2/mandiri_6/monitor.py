from datetime import datetime, timedelta
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import logging

# =========================
# KONFIGURASI
# =========================

MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "studi_kasus"
COLLECTION_NAME = "suhu_mesin"

BATAS_ALARM = 90
WINDOW_HOURS = 1

logging.basicConfig(
    filename="alarm.log",
    level=logging.WARNING,
    format="%(asctime)s | %(message)s"
)


try:
    client = MongoClient(
        MONGO_URI,
        serverSelectionTimeoutMS=3000
    )

    client.admin.command("ping")

except (ConnectionFailure, ServerSelectionTimeoutError):

    print("\n[OFFLINE]")
    print("MongoDB tidak dapat dihubungi\n")
    exit()

except Exception as e:

    print("\n[ERROR]")
    print(e)
    exit()


db = client[DB_NAME]
collection = db[COLLECTION_NAME]


cutoff = datetime.utcnow() - timedelta(hours=WINDOW_HOURS)

filter_waktu = {
    "timestamp": {
        "$gte": cutoff
    }
}


jumlah_data = collection.count_documents(filter_waktu)

if jumlah_data == 0:

    print("\nTidak ada data 1 jam terakhir\n")
    exit()


pipeline_latest = [

    {
        "$match": filter_waktu
    },

    {
        "$sort": {
            "timestamp": -1
        }
    },

    {
        "$group": {

            "_id": "$nama_mesin",

            "suhu_terkini": {
                "$first": "$suhu"
            },

            "timestamp": {
                "$first": "$timestamp"
            }
        }
    },

    {
        "$sort": {
            "_id": 1
        }
    }
]

latest_data = list(
    collection.aggregate(pipeline_latest)
)

print("\n=== SUHU TERKINI ===\n")

for data in latest_data:

    print(
        data["_id"],
        "|",
        data["suhu_terkini"],
        "°C |",
        data["timestamp"]
    )


pipeline_alarm = [

    {
        "$match": {
            **filter_waktu,
            "suhu": {
                "$gt": BATAS_ALARM
            }
        }
    },

    {
        "$group": {

            "_id": "$nama_mesin",

            "suhu_max": {
                "$max": "$suhu"
            },

            "timestamp": {
                "$max": "$timestamp"
            }
        }
    },

    {
        "$sort": {
            "suhu_max": -1
        }
    }
]

alarm_data = list(
    collection.aggregate(pipeline_alarm)
)

print(f"\n=== ALARM > {BATAS_ALARM}°C ===\n")

if len(alarm_data) == 0:

    print("Tidak ada alarm")

else:

    for alarm in alarm_data:

        print(
            alarm["_id"],
            "|",
            alarm["suhu_max"],
            "°C"
        )

        logging.warning(
            f"ALARM | Mesin: {alarm['_id']} | "
            f"Suhu: {alarm['suhu_max']}°C | "
            f"Waktu: {alarm['timestamp']}"
        )

pipeline_avg = [

    {
        "$match": filter_waktu
    },

    {
        "$group": {

            "_id": "$nama_mesin",

            "avg_suhu": {
                "$avg": "$suhu"
            },

            "jumlah_data": {
                "$sum": 1
            }
        }
    },

    {
        "$sort": {
            "_id": 1
        }
    }
]

avg_data = list(
    collection.aggregate(pipeline_avg)
)

print("\n=== RATA-RATA SUHU ===\n")

for avg in avg_data:

    print(
        avg["_id"],
        "|",
        round(avg["avg_suhu"], 2),
        "°C |",
        avg["jumlah_data"],
        "data"
    )

print("\nDashboard selesai.\n")