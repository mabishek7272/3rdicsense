"""
MongoDB Optimized Alert Operations for Mobile Performance
"""
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from bson import ObjectId
import pymongo

class OptimizedAlertOperations:
    def __init__(self, db):
        self.db = db
        self.alerts_collection = db.alerts
        
        # Create indexes for optimal mobile performance
        self._create_indexes()
    
    def _create_indexes(self):
        """Create optimized indexes for mobile queries"""
        try:
            # Compound index for user queries with timestamp sorting
            self.alerts_collection.create_index([
                ("user_id", 1),
                ("timestamp", -1)
            ])
            
            # Index for unread alerts count
            self.alerts_collection.create_index([
                ("user_id", 1),
                ("read", 1)
            ])
            
            # Index for sync queries
            self.alerts_collection.create_index([
                ("user_id", 1),
                ("timestamp", -1),
                ("read", 1)
            ])
            
            print("✅ Alert indexes created for mobile optimization")
        except Exception as e:
            print(f"⚠️ Index creation warning: {e}")
    
    async def add_alert_optimized(self, user_id: str, alert_data: Dict) -> str:
        """Add alert with mobile optimization"""
        try:
            alert_doc = {
                "user_id": user_id,
                "alert_id": str(ObjectId()),
                "camera_id": alert_data.get("camera_id"),
                "type": alert_data.get("type"),
                "message": alert_data.get("message"),
                "confidence": alert_data.get("confidence", 0),
                "metadata": alert_data.get("metadata", {}),
                "image_url": alert_data.get("image_url"),
                "image_base64": alert_data.get("image_base64"),
                "timestamp": datetime.now(),
                "read": False,
                "priority": alert_data.get("priority", "medium")
            }
            
            result = await self.alerts_collection.insert_one(alert_doc)
            return alert_doc["alert_id"]
            
        except Exception as e:
            print(f"Alert insert error: {e}")
            raise e
    
    async def get_user_alerts_mobile(self, user_id: str, limit: int = 20, page: int = 1) -> List[Dict]:
        """Get alerts optimized for mobile display"""
        try:
            skip = (page - 1) * limit
            
            cursor = self.alerts_collection.find(
                {"user_id": user_id},
                {
                    "alert_id": 1,
                    "camera_id": 1,
                    "type": 1,
                    "message": 1,
                    "confidence": 1,
                    "timestamp": 1,
                    "read": 1,
                    "priority": 1,
                    "image_url": 1,
                    "image_base64": {"$exists": True}  # Just check existence for mobile
                }
            ).sort("timestamp", -1).skip(skip).limit(limit)
            
            alerts = []
            async for alert in cursor:
                alerts.append({
                    "alert_id": alert["alert_id"],
                    "camera_id": alert.get("camera_id", "unknown"),
                    "type": alert["type"],
                    "message": alert["message"],
                    "confidence": alert.get("confidence", 0),
                    "timestamp": alert["timestamp"].isoformat(),
                    "read": alert.get("read", False),
                    "priority": alert.get("priority", "medium"),
                    "has_image": bool(alert.get("image_url") or alert.get("image_base64"))
                })
            
            return alerts
            
        except Exception as e:
            print(f"Mobile alerts fetch error: {e}")
            return []
    
    async def get_alert_summary(self, user_id: str) -> Dict:
        """Get fast alert summary for mobile dashboard"""
        try:
            # Use aggregation for efficient counting
            pipeline = [
                {"$match": {"user_id": user_id}},
                {"$group": {
                    "_id": None,
                    "total": {"$sum": 1},
                    "unread": {"$sum": {"$cond": [{"$eq": ["$read", False]}, 1, 0]}},
                    "latest": {"$max": "$timestamp"}
                }}
            ]
            
            result = await self.alerts_collection.aggregate(pipeline).to_list(1)
            
            if result:
                data = result[0]
                # Get latest alert details
                latest_alert = None
                if data["latest"]:
                    latest = await self.alerts_collection.find_one(
                        {"user_id": user_id, "timestamp": data["latest"]},
                        {"alert_id": 1, "type": 1, "timestamp": 1, "camera_id": 1}
                    )
                    if latest:
                        latest_alert = {
                            "id": latest["alert_id"],
                            "type": latest["type"],
                            "timestamp": latest["timestamp"].isoformat(),
                            "camera_id": latest.get("camera_id")
                        }
                
                return {
                    "total": data["total"],
                    "unread": data["unread"],
                    "last_alert": latest_alert,
                    "updated": datetime.now().isoformat()
                }
            
            return {
                "total": 0,
                "unread": 0,
                "last_alert": None,
                "updated": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"Summary fetch error: {e}")
            return {"total": 0, "unread": 0, "last_alert": None, "updated": datetime.now().isoformat()}
    
    async def mark_alert_read(self, user_id: str, alert_id: str) -> bool:
        """Mark alert as read"""
        try:
            result = await self.alerts_collection.update_one(
                {"user_id": user_id, "alert_id": alert_id},
                {"$set": {"read": True}}
            )
            return result.modified_count > 0
        except Exception as e:
            print(f"Mark read error: {e}")
            return False
    
    async def get_alert_details(self, user_id: str, alert_id: str) -> Optional[Dict]:
        """Get full alert details including image"""
        try:
            alert = await self.alerts_collection.find_one({
                "user_id": user_id,
                "alert_id": alert_id
            })
            
            if alert:
                return {
                    "alert_id": alert["alert_id"],
                    "camera_id": alert.get("camera_id"),
                    "type": alert["type"],
                    "message": alert["message"],
                    "confidence": alert.get("confidence", 0),
                    "timestamp": alert["timestamp"].isoformat(),
                    "metadata": alert.get("metadata", {}),
                    "image_url": alert.get("image_url"),
                    "image_base64": alert.get("image_base64"),
                    "priority": alert.get("priority", "medium"),
                    "read": alert.get("read", False)
                }
            
            return None
            
        except Exception as e:
            print(f"Alert details error: {e}")
            return None
    
    async def get_alerts_since(self, user_id: str, since_time: datetime) -> List[Dict]:
        """Get alerts since timestamp for sync"""
        try:
            cursor = self.alerts_collection.find(
                {
                    "user_id": user_id,
                    "timestamp": {"$gte": since_time}
                },
                {
                    "alert_id": 1,
                    "camera_id": 1,
                    "type": 1,
                    "message": 1,
                    "confidence": 1,
                    "timestamp": 1,
                    "read": 1,
                    "priority": 1,
                    "image_url": 1,
                    "image_base64": {"$exists": True}
                }
            ).sort("timestamp", -1).limit(100)  # Limit for mobile
            
            alerts = []
            async for alert in cursor:
                alerts.append({
                    "alert_id": alert["alert_id"],
                    "camera_id": alert.get("camera_id"),
                    "type": alert["type"],
                    "message": alert["message"],
                    "confidence": alert.get("confidence", 0),
                    "timestamp": alert["timestamp"].isoformat(),
                    "read": alert.get("read", False),
                    "priority": alert.get("priority", "medium"),
                    "has_image": bool(alert.get("image_url") or alert.get("image_base64"))
                })
            
            return alerts
            
        except Exception as e:
            print(f"Sync alerts error: {e}")
            return []
    
    async def cleanup_old_alerts(self, days: int = 30) -> int:
        """Clean up old alerts to maintain performance"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            result = await self.alerts_collection.delete_many({
                "timestamp": {"$lt": cutoff_date}
            })
            return result.deleted_count
        except Exception as e:
            print(f"Cleanup error: {e}")
            return 0