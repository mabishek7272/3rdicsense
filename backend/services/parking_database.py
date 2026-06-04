"""
Parking Database Schema and Operations
"""
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from bson import ObjectId
import asyncio

class ParkingDatabase:
    def __init__(self, mongo_db):
        self.db = mongo_db
    
    async def create_parking_collections(self):
        """Create parking-related collections"""
        try:
            from mongodb_connection import async_db
            
            # Create indexes for better performance
            await async_db.parking_zones.create_index([("camera_id", 1)])
            await async_db.parking_events.create_index([("camera_id", 1), ("timestamp", -1)])
            await async_db.parking_analytics.create_index([("user_id", 1), ("date", -1)])
            
            print("✅ Parking collections and indexes created")
        except Exception as e:
            print(f"❌ Error creating parking collections: {e}")
    
    async def save_parking_zone(self, camera_id: str, zone_data: Dict) -> str:
        """Save parking zone configuration"""
        try:
            from mongodb_connection import async_db
            
            zone_doc = {
                "camera_id": camera_id,
                "zone_id": zone_data.get("zone_id", f"zone_{int(datetime.now().timestamp())}"),
                "name": zone_data.get("name", "Parking Zone"),
                "coordinates": zone_data.get("coordinates", []),
                "zone_type": zone_data.get("zone_type", "authorized"),  # authorized or no_parking
                "max_vehicles": zone_data.get("max_vehicles", 10),
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            }
            
            result = await async_db.parking_zones.insert_one(zone_doc)
            return str(result.inserted_id)
        except Exception as e:
            print(f"❌ Error saving parking zone: {e}")
            return None
    
    async def get_parking_zones(self, camera_id: str) -> List[Dict]:
        """Get parking zones for a camera"""
        try:
            from mongodb_connection import async_db
            
            zones_cursor = async_db.parking_zones.find({"camera_id": camera_id})
            zones = []
            async for zone in zones_cursor:
                zone["_id"] = str(zone["_id"])
                zones.append(zone)
            return zones
        except Exception as e:
            print(f"❌ Error getting parking zones: {e}")
            return []
    
    async def save_parking_event(self, event_data: Dict):
        """Save parking event (parked, left, violation)"""
        try:
            from mongodb_connection import async_db
            
            event_doc = {
                "camera_id": event_data.get("camera_id"),
                "vehicle_id": event_data.get("vehicle_id"),
                "zone_id": event_data.get("zone_id"),
                "event_type": event_data.get("event_type"),  # parked, left, violation
                "vehicle_type": event_data.get("vehicle_type", "car"),
                "timestamp": datetime.now(),
                "duration_minutes": event_data.get("duration_minutes", 0),
                "confidence": event_data.get("confidence", 0.0),
                "image_url": event_data.get("image_url"),
                "metadata": event_data.get("metadata", {})
            }
            
            await async_db.parking_events.insert_one(event_doc)
        except Exception as e:
            print(f"❌ Error saving parking event: {e}")
    
    async def get_parking_analytics(self, user_id: str, date: str = None) -> Dict:
        """Get parking analytics for user"""
        try:
            from mongodb_connection import async_db
            
            # Get user's cameras
            cameras_cursor = async_db.cameras.find({"user_id": user_id})
            camera_ids = []
            async for camera in cameras_cursor:
                camera_ids.append(str(camera["_id"]))
            
            if not camera_ids:
                return self._empty_analytics()
            
            # Date filter
            if date:
                start_date = datetime.strptime(date, "%Y-%m-%d")
            else:
                start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            
            end_date = start_date + timedelta(days=1)
            
            # Get events for the day
            events_cursor = async_db.parking_events.find({
                "camera_id": {"$in": camera_ids},
                "timestamp": {"$gte": start_date, "$lt": end_date}
            })
            
            events = []
            async for event in events_cursor:
                events.append(event)
            
            # Calculate analytics
            analytics = self._calculate_analytics(events, camera_ids)
            analytics["date"] = start_date.strftime("%Y-%m-%d")
            analytics["user_id"] = user_id
            
            return analytics
            
        except Exception as e:
            print(f"❌ Error getting parking analytics: {e}")
            return self._empty_analytics()
    
    def _calculate_analytics(self, events: List[Dict], camera_ids: List[str]) -> Dict:
        """Calculate parking analytics from events"""
        total_vehicles = len(set(event.get("vehicle_id") for event in events if event.get("event_type") == "parked"))
        violations = len([e for e in events if e.get("event_type") == "violation"])
        
        # Calculate average parking duration
        durations = [e.get("duration_minutes", 0) for e in events if e.get("duration_minutes", 0) > 0]
        avg_duration = sum(durations) / len(durations) if durations else 0
        
        # Current parked vehicles (simplified)
        current_parked = len([e for e in events if e.get("event_type") == "parked"])
        
        # Hourly breakdown
        hourly_data = [0] * 24
        for event in events:
            if event.get("timestamp"):
                hour = event["timestamp"].hour
                hourly_data[hour] += 1
        
        # By camera breakdown
        by_camera = {}
        for camera_id in camera_ids:
            camera_events = [e for e in events if e.get("camera_id") == camera_id]
            by_camera[camera_id] = {
                "vehicles": len(set(e.get("vehicle_id") for e in camera_events if e.get("event_type") == "parked")),
                "violations": len([e for e in camera_events if e.get("event_type") == "violation"])
            }
        
        return {
            "total_vehicles": total_vehicles,
            "avg_parking_duration": round(avg_duration, 1),
            "violations": violations,
            "current_parked": current_parked,
            "peak_occupancy": max(hourly_data) if hourly_data else 0,
            "hourly_data": hourly_data,
            "by_camera": by_camera
        }
    
    def _empty_analytics(self) -> Dict:
        """Return empty analytics structure"""
        return {
            "total_vehicles": 0,
            "avg_parking_duration": 0,
            "violations": 0,
            "current_parked": 0,
            "peak_occupancy": 0,
            "hourly_data": [0] * 24,
            "by_camera": {}
        }

# Global parking database instance
parking_db = None

async def init_parking_database(mongo_db):
    """Initialize parking database"""
    global parking_db
    parking_db = ParkingDatabase(mongo_db)
    await parking_db.create_parking_collections()
    return parking_db