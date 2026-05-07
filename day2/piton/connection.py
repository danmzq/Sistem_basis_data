import os
from dotenv import load_dotenv
from pymongo import MongoClient

# client = MongoClient()
client = MongoClient('mongodb://170.106.137.233:948', serverSelectionTimeoutMS=5000)

try:
    client.admin.command('ping')
    print("Koneksi MongoDB berhasil!")
except Exception as e:
    print("Gagal terhubung:", e)
finally:
    client.close()