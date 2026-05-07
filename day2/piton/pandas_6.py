import pandas as pd
import matplotlib.pyplot as plt
from dotenv import load_dotenv
from pymongo import MongoClient
from datetime import datetime, timedelta
import random, os

load_dotenv()

client = MongoClient('mongodb://localhost:27017')
db = client["piton"]
collection = db["test"]

cursor = collection.find({}, {"_id": 0})
df = pd.DataFrame(list(cursor))

# convert timestamp ke datetime
df["timestamp"] = pd.to_datetime(df["timestamp"])

# filter mesin
df = df[df["mesin"] == "CNC-01"]

df.set_index("timestamp", inplace=True)

# urutin biar grafik gak berantakan
df = df.sort_index()



# ini plot si grafik nya
plt.figure()
plt.plot(df.index, df["suhu"])
plt.title("Suhu CNC-01 terhadap Waktu")
plt.xlabel("Waktu")
plt.ylabel("Suhu")
# plt.xticks(rotation=45)
plt.show()

# # ini masukin ke .csv
df = df.to_csv("output.csv")
# print(df.head())