
import os
from pymongo import MongoClient

client = MongoClient(
    os.getenv("MONGO_URL", "mongodb://localhost:27017")
)

db = client[os.getenv("DATABASE_NAME", "teamsphere")]

users = db["users"]
organizations = db["organizations"]
documents = db["documents"]
