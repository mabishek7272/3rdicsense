"""
Synchronous MongoDB operations to fix database comparison errors
"""
import pymongo
import os
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv('.env.production')
MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017/csense_production_db')
DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')

def get_sync_db():
    """Get synchronous MongoDB database connection"""
    try:
        client = pymongo.MongoClient(MONGODB_URL, serverSelectionTimeoutMS=5000)
        # Test the connection
        client.admin.command('ping')
        db = client[DATABASE_NAME]
        return db, client
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return None, None

def get_parking_zones_sync(camera_id: str) -> List[Dict]:
    """Get parking zones for camera synchronously"""
    try:
        db, client = get_sync_db()
        
        if db is None or client is None:
            print(f"❌ Database connection failed for parking zones")
            return []
        
        # Ensure we get a proper list, not a cursor
        cursor = db.parking_zones.find({"camera_id": camera_id})
        zones = []
        for zone in cursor:
            zones.append(zone)
        
        client.close()
        print(f"✅ Retrieved {len(zones)} parking zones for camera {camera_id}")
        return zones
    except Exception as e:
        print(f"❌ Error getting parking zones sync: {e}")
        return []

def save_parking_event_sync(event_data: dict):
    """Save parking event synchronously"""
    try:
        db, client = get_sync_db()
        
        # Ensure we have a valid database connection
        if db is None:
            print(f"❌ Database connection failed")
            return
        
        event_data["timestamp"] = datetime.now()
        result = db.parking_events.insert_one(event_data)
        
        # Check if insertion was successful
        if result.inserted_id is not None:
            print(f"✅ Parking event saved: {event_data.get('event_type')} with ID {result.inserted_id}")
        else:
            print(f"❌ Failed to save parking event: no ID returned")
        
        client.close()
    except Exception as e:
        print(f"❌ Error saving parking event sync: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")

def get_intrusion_zones_sync(camera_id: str) -> List[Dict]:
    """Get intrusion safe zones for camera synchronously"""
    try:
        db, client = get_sync_db()
        
        if db is None or client is None:
            print(f"❌ Database connection failed for intrusion zones")
            return []
        
        cursor = db.intrusion_zones.find({"camera_id": camera_id})
        zones = []
        for zone in cursor:
            zones.append(zone)
        
        client.close()
        return zones
    except Exception as e:
        print(f"❌ Error getting intrusion zones sync: {e}")
        return []

def save_intrusion_zone_sync(camera_id: str, polygon_points: List[List[float]]):
    """Save intrusion safe zone synchronously"""
    try:
        db, client = get_sync_db()
        
        if db is None or client is None:
            print(f"❌ Database connection failed for saving intrusion zone")
            return
        
        result = db.intrusion_zones.update_one(
            {"camera_id": camera_id},
            {"$set": {
                "camera_id": camera_id,
                "polygon_points": polygon_points,
                "zone_type": "safe_zone",
                "updated_at": datetime.now()
            }},
            upsert=True
        )
        
        client.close()
        
        if result.upserted_id is not None or result.modified_count > 0:
            print(f"✅ Intrusion zone saved for camera {camera_id}")
        else:
            print(f"❌ Failed to save intrusion zone for camera {camera_id}")
    except Exception as e:
        print(f"❌ Error saving intrusion zone sync: {e}")