from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from pymongo.errors import ConnectionFailure

load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")

client = None
db = None
users_collection = None

async def connect_db():
    global client, db, users_collection
    try:
        client = AsyncIOMotorClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        # Force a real connection check
        await client.admin.command("ping")
        db = client["user_db"]
        users_collection = db["users"]
        await users_collection.create_index("email", unique=True)
        print("✅ Connected to MongoDB")
    except ConnectionFailure as e:
        print(f"❌ Could not connect to MongoDB: {e}")
