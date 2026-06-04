from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings
from typing import Optional, Any
import os

class MongoDB:
    client: Optional[Any] = None
    database: Optional[Any] = None

mongodb = MongoDB()

async def connect_to_mongo() -> None:
    """Create database connection"""
    print(f"DEBUG: MONGO_URL env var: {os.getenv('MONGO_URL')}")
    print(f"DEBUG: MONGODB_URL env var: {os.getenv('MONGODB_URL')}")
    print(f"DEBUG: Final mongodb_url: {settings.mongodb_url}")
    print(f"Database name: {settings.database_name}")
    mongodb.client = AsyncIOMotorClient(settings.mongodb_url)
    mongodb.database = mongodb.client[settings.database_name]
    print(f"Connected to MongoDB at {settings.mongodb_url}")
    
    # Test the connection
    try:
        await mongodb.client.admin.command('ping')
        print("MongoDB connection successful!")
    except Exception as e:
        print(f"MongoDB connection failed: {e}")
        raise

async def close_mongo_connection() -> None:
    """Close database connection"""
    if mongodb.client:
        mongodb.client.close()
        print("Disconnected from MongoDB")

def get_database() -> Any:
    return mongodb.database
