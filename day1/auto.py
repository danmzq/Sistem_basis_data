from pymongo import MongoClient
from datetime import datetime
import json

# ====== CONFIG ======
NIM = "225443014"
client = MongoClient("mongodb://localhost:27017")
db = client[f"tugas5_{NIM}"]

collection = db["inspeksi"]

# ====== LIST QUERY ======
queries = [

    {
        "name": "Top 10 Persen Cacat",
        "pipeline": [
            {
                "$addFields": {
                    "persen_cacat": {
                        "$multiply": [
                            {"$divide": ["$cacat_ditemukan", "$jumlah_diperiksa"]},
                            100
                        ]
                    }
                }
            },
            {"$sort": {"persen_cacat": -1}},
            {"$limit": 10}
        ]
    },

    {
        "name": "Bandingkan dengan Target",
        "pipeline": [
            {"$lookup": {
                "from": "target_kualitas",
                "localField": "batch_id",
                "foreignField": "batch_id",
                "as": "target_info"
            }},
            {"$unwind": "$target_info"},
            {"$addFields": {
                "persen_cacat": {"$multiply": [{"$divide": ["$cacat_ditemukan", "$jumlah_diperiksa"]}, 100]},
                "target_maks": "$target_info.target_maks_cacat"
            }},
            {"$addFields": {
                "status": {
                    "$cond": {
                        "if": {"$gt": ["$persen_cacat", "$target_maks"]},
                        "then": "NOT OK",
                        "else": "OK"
                    }
                }
            }},
            {"$project": {
                "_id": 0,
                "batch_id": 1,
                "mesin": 1,
                "persen_cacat": 1,
                "target_maks": 1,
                "status": 1,
                "selisih": {"$subtract": ["$persen_cacat", "$target_maks"]}
            }},
            {"$sort": {"selisih": -1}},
            {"$limit": 10}
        ]
    },

    {
        "name": "NOT OK per Minggu",
        "pipeline": [
            {"$lookup": {
                "from": "target_kualitas",
                "localField": "batch_id",
                "foreignField": "batch_id",
                "as": "target_info"
            }},
            {"$unwind": "$target_info"},
            {"$addFields": {
                "persen_cacat": {"$multiply": [{"$divide": ["$cacat_ditemukan", "$jumlah_diperiksa"]}, 100]}
            }},
            {"$addFields": {
                "status": {
                    "$cond": {
                        "if": {"$gt": ["$persen_cacat", "$target_info.target_maks_cacat"]},
                        "then": "NOT OK",
                        "else": "OK"
                    }
                }
            }},
            {"$match": {"status": "NOT OK"}},
            {"$group": {
                "_id": {
                    "mesin": "$mesin",
                    "minggu": {"$week": "$tanggal"},
                    "tahun": {"$year": "$tanggal"}
                },
                "jumlah_NOT_OK": {"$sum": 1}
            }},
            {"$sort": {"_id.tahun": 1, "_id.minggu": 1, "_id.mesin": 1}}
        ]
    },

    {
        "name": "Top 3 Mesin Terburuk Mei",
        "pipeline": [
            {"$match": {
                "tanggal": {
                    "$gte": datetime(2026, 5, 1),
                    "$lt": datetime(2026, 6, 1)
                }
            }},
            {"$lookup": {
                "from": "target_kualitas",
                "localField": "batch_id",
                "foreignField": "batch_id",
                "as": "target_info"
            }},
            {"$unwind": "$target_info"},
            {"$addFields": {
                "persen_cacat": {"$multiply": [{"$divide": ["$cacat_ditemukan", "$jumlah_diperiksa"]}, 100]}
            }},
            {"$addFields": {
                "status": {
                    "$cond": {
                        "if": {"$gt": ["$persen_cacat", "$target_info.target_maks_cacat"]},
                        "then": "NOT OK",
                        "else": "OK"
                    }
                }
            }},
            {"$match": {"status": "NOT OK"}},
            {"$group": {
                "_id": "$mesin",
                "total_NOT_OK": {"$sum": 1}
            }},
            {"$sort": {"total_NOT_OK": -1}},
            {"$limit": 3}
        ]
    },

    {
        "name": "Dashboard Juni (Facet)",
        "pipeline": [
            {"$match": {
                "tanggal": {
                    "$gte": datetime(2026, 6, 1),
                    "$lt": datetime(2026, 7, 1)
                }
            }},
            {"$lookup": {
                "from": "target_kualitas",
                "localField": "batch_id",
                "foreignField": "batch_id",
                "as": "target_info"
            }},
            {"$unwind": "$target_info"},
            {"$addFields": {
                "persen_cacat": {"$multiply": [{"$divide": ["$cacat_ditemukan", "$jumlah_diperiksa"]}, 100]},
                "status": {
                    "$cond": {
                        "if": {
                            "$gt": [
                                {"$multiply": [{"$divide": ["$cacat_ditemukan", "$jumlah_diperiksa"]}, 100]},
                                "$target_info.target_maks_cacat"
                            ]
                        },
                        "then": "NOT OK",
                        "else": "OK"
                    }
                }
            }},
            {"$facet": {
                "total_batch": [{"$count": "count"}],
                "rata_cacat": [
                    {"$group": {"_id": None, "avg_cacat": {"$avg": "$persen_cacat"}}}
                ],
                "mesin_terburuk": [
                    {"$match": {"status": "NOT OK"}},
                    {"$group": {"_id": "$mesin", "jumlah": {"$sum": 1}}},
                    {"$sort": {"jumlah": -1}},
                    {"$limit": 3}
                ]
            }}
        ]
    }

]

# ====== EXPORT KE TXT ======
with open("hasil_agregasi.txt", "w", encoding="utf-8") as f:
    for q in queries:
        f.write(f"=== {q['name']} ===\n")

        f.write("\nPipeline:\n")
        f.write(json.dumps(q["pipeline"], indent=2, default=str))

        f.write("\n\nHasil:\n")
        result = list(collection.aggregate(q["pipeline"]))
        f.write(json.dumps(result, indent=2, default=str))

        f.write("\n\n" + "="*60 + "\n\n")

print("✅ Berhasil! File: hasil_agregasi.txt")