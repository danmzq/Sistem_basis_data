from dotenv import load_dotenv
from pymongo import MongoClient
from datetime import datetime, timedelta
import random, os

load_dotenv()
client = MongoClient('mongodb://localhost:27017')
db = client["piton"]
collection = db["test"]

satu_jam_lalu = datetime.utcnow() - timedelta(hours=1)
delete_result = collection.delete_many({"timestamp": {"$lt": satu_jam_lalu}})
print(f"Delete: {delete_result.deleted_count} dokumen dihapus")