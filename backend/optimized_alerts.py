"""
Optimized Mobile-Friendly Alerts System with Smart Caching
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import List, Dict, Optional
import json
import asyncio
from datetime import datetime, timedelta
import hashlib
from mongodb_auth import get_current_active_user
from mongodb_database import mongo_db

router = APIRouter()

# In-memory cache for fast access
alert_cache = {}
user_alert_summaries = {}

class AlertCache:
    def __init__(self):
        self.cache = {}
        self.summaries = {}
        self.max_cache_size = 1000
        
    def get_cache_key(self, user_id: str, page: int = 1, limit: int = 20):
        return f"{user_id}:{page}:{limit}"
    
    def get_user_alerts(self, user_id: str, page: int = 1, limit: int = 20):
        cache_key = self.get_cache_key(user_id, page, limit)
        return self.cache.get(cache_key)
    
    def set_user_alerts(self, user_id: str, alerts: List[Dict], page: int = 1, limit: int = 20):
        cache_key = self.get_cache_key(user_id, page, limit)
        self.cache[cache_key] = {
            "alerts": alerts,
            "timestamp": datetime.now(),
            "page": page,
            "limit": limit
        }
        
        # Clean old cache entries
        if len(self.cache) > self.max_cache_size:
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k]["timestamp"])
            del self.cache[oldest_key]
    
    def invalidate_user_cache(self, user_id: str):
        keys_to_remove = [k for k in self.cache.keys() if k.startswith(f"{user_id}:")]
        for key in keys_to_remove:
            del self.cache[key]
    
    def get_user_summary(self, user_id: str):
        return self.summaries.get(user_id, {
            "total": 0,
            "unread": 0,
            "last_alert": None,
            "updated": datetime.now()
        })
    
    def update_user_summary(self, user_id: str, total: int, unread: int, last_alert: Optional[Dict] = None):
        self.summaries[user_id] = {
            "total": total,
            "unread": unread,
            "last_alert": last_alert,
            "updated": datetime.now()
        }

# Global cache instance
cache = AlertCache()

@router.post("/api/alerts/detection-callback")
async def optimized_detection_callback(request_data: dict, background_tasks: BackgroundTasks):
    """Optimized detection callback for mobile performance"""
    try:
        camera_id = request_data.get("cameraId")
        alert_type = request_data.get("type")
        message = request_data.get("message")
        confidence = request_data.get("confidence", 0)
        metadata = request_data.get("metadata", {})
        
        # Find user for this camera
        from email_camera_storage import find_user_by_camera
        user_email = find_user_by_camera(camera_id)
        
        if not user_email:
            return {"status": "ignored", "reason": "No user found"}
        
        # Get user from database
        user = await mongo_db.get_user_by_email(user_email)
        if not user:
            return {"status": "ignored", "reason": "User not found"}
        
        user_id = str(user["_id"])
        
        # Create optimized alert document
        alert_doc = {
            "user_id": user_id,
            "camera_id": camera_id,
            "type": alert_type,
            "message": message,
            "confidence": confidence,
            "metadata": metadata,
            "timestamp": datetime.now(),
            "read": False,
            "priority": "high" if alert_type in ["fall_detected", "fire_detected"] else "medium"
        }
        
        # Store in MongoDB (background task)
        background_tasks.add_task(store_alert_async, alert_doc)
        
        # Update cache immediately for fast mobile access
        background_tasks.add_task(update_cache_for_new_alert, user_id, alert_doc)
        
        # Send real-time notification
        background_tasks.add_task(send_mobile_notification, user_id, alert_doc)
        
        return {"status": "success", "message": "Alert processed"}
        
    except Exception as e:
        print(f"Alert callback error: {e}")
        return {"status": "error", "message": str(e)}

async def store_alert_async(alert_doc: Dict):
    """Store alert in MongoDB asynchronously"""
    try:
        from mongodb_database import mongo_db
        await mongo_db.add_alert_to_user(alert_doc["user_id"], alert_doc)
    except Exception as e:
        print(f"MongoDB store error: {e}")

async def update_cache_for_new_alert(user_id: str, alert_doc: Dict):
    """Update cache with new alert for immediate mobile access"""
    try:
        # Invalidate user cache to force refresh
        cache.invalidate_user_cache(user_id)
        
        # Update summary
        summary = cache.get_user_summary(user_id)
        cache.update_user_summary(
            user_id,
            summary["total"] + 1,
            summary["unread"] + 1,
            {
                "id": str(alert_doc.get("_id", "new")),
                "type": alert_doc["type"],
                "timestamp": alert_doc["timestamp"].isoformat(),
                "camera_id": alert_doc["camera_id"]
            }
        )
        
    except Exception as e:
        print(f"Cache update error: {e}")

async def send_mobile_notification(user_id: str, alert_doc: Dict):
    """Send optimized mobile notification"""
    try:
        # WebSocket notification for real-time updates
        from main_mongodb import send_real_time_alert
        await send_real_time_alert(user_id, {
            "type": "new_alert",
            "alert": {
                "id": str(alert_doc.get("_id", "new")),
                "camera_id": alert_doc["camera_id"],
                "type": alert_doc["type"],
                "message": alert_doc["message"],
                "confidence": alert_doc["confidence"],
                "timestamp": alert_doc["timestamp"].isoformat()
            }
        })
    except Exception as e:
        print(f"Mobile notification error: {e}")

@router.get("/api/alerts/mobile")
async def get_mobile_alerts(
    page: int = 1,
    limit: int = 20,
    current_user: dict = Depends(get_current_active_user)
):
    """Optimized alerts endpoint for mobile devices"""
    try:
        user_id = str(current_user["_id"])
        
        # Check cache first
        cached_data = cache.get_user_alerts(user_id, page, limit)
        if cached_data and (datetime.now() - cached_data["timestamp"]).seconds < 30:
            return {
                "alerts": cached_data["alerts"],
                "page": page,
                "limit": limit,
                "cached": True,
                "summary": cache.get_user_summary(user_id)
            }
        
        # Fetch from database
        from mongodb_database import mongo_db
        alerts = await mongo_db.get_user_alerts_optimized(user_id, limit=limit, page=page)
        
        # Format for mobile
        mobile_alerts = []
        for alert in alerts:
            mobile_alerts.append({
                "id": alert.get("alert_id", str(alert.get("_id", "unknown"))),
                "camera_id": alert.get("camera_id", "unknown"),
                "type": alert.get("type", "unknown"),
                "message": alert.get("message", "")[:100] + "..." if len(alert.get("message", "")) > 100 else alert.get("message", ""),
                "confidence": alert.get("confidence", 0),
                "timestamp": alert.get("timestamp", ""),
                "read": alert.get("status") == "read",
                "priority": alert.get("priority", "medium"),
                "has_image": bool(alert.get("image_url") or alert.get("image_base64"))
            })
        
        # Update cache
        cache.set_user_alerts(user_id, mobile_alerts, page, limit)
        
        # Update summary
        total_alerts = await mongo_db.get_user_alert_count(user_id)
        unread_alerts = await mongo_db.get_user_unread_alert_count(user_id)
        
        cache.update_user_summary(
            user_id,
            total_alerts,
            unread_alerts,
            mobile_alerts[0] if mobile_alerts else None
        )
        
        return {
            "alerts": mobile_alerts,
            "page": page,
            "limit": limit,
            "cached": False,
            "summary": cache.get_user_summary(user_id)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch alerts: {str(e)}")

@router.get("/api/alerts/summary")
async def get_alerts_summary(current_user: dict = Depends(get_current_active_user)):
    """Fast summary for mobile dashboard"""
    try:
        user_id = str(current_user["_id"])
        summary = cache.get_user_summary(user_id)
        
        # If cache is old, refresh from database
        if (datetime.now() - summary["updated"]).seconds > 60:
            from mongodb_database import mongo_db
            total = await mongo_db.get_user_alert_count(user_id)
            unread = await mongo_db.get_user_unread_alert_count(user_id)
            
            # Get latest alert
            latest_alerts = await mongo_db.get_user_alerts_optimized(user_id, limit=1)
            latest_alert = latest_alerts[0] if latest_alerts else None
            
            cache.update_user_summary(user_id, total, unread, latest_alert)
            summary = cache.get_user_summary(user_id)
        
        return summary
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get summary: {str(e)}")

@router.post("/api/alerts/{alert_id}/read")
async def mark_alert_read(alert_id: str, current_user: dict = Depends(get_current_active_user)):
    """Mark alert as read - optimized for mobile"""
    try:
        user_id = str(current_user["_id"])
        
        # Update in database
        from mongodb_database import mongo_db
        await mongo_db.mark_alert_as_read(user_id, alert_id)
        
        # Update cache
        cache.invalidate_user_cache(user_id)
        summary = cache.get_user_summary(user_id)
        cache.update_user_summary(
            user_id,
            summary["total"],
            max(0, summary["unread"] - 1),
            summary["last_alert"]
        )
        
        return {"status": "success"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/alerts/{alert_id}/details")
async def get_alert_details(alert_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get full alert details including image"""
    try:
        user_id = str(current_user["_id"])
        from mongodb_database import mongo_db
        alert = await mongo_db.get_alert_by_id(user_id, alert_id)
        
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {
            "id": alert["alert_id"],
            "camera_id": alert.get("camera_id"),
            "type": alert["type"],
            "message": alert["message"],
            "confidence": alert.get("confidence", 0),
            "timestamp": alert["timestamp"],
            "metadata": alert.get("metadata", {}),
            "image_url": alert.get("image_url"),
            "image_base64": alert.get("image_base64"),
            "priority": alert.get("priority", "medium")
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/api/alerts/cache")
async def clear_alerts_cache(current_user: dict = Depends(get_current_active_user)):
    """Clear alerts cache for user"""
    try:
        user_id = str(current_user["_id"])
        cache.invalidate_user_cache(user_id)
        return {"status": "success", "message": "Cache cleared"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/alerts/sync")
async def sync_alerts(
    last_sync: Optional[str] = None,
    current_user: dict = Depends(get_current_active_user)
):
    """Sync alerts since last timestamp - for mobile offline support"""
    try:
        user_id = str(current_user["_id"])
        
        # Parse last sync timestamp
        since_time = None
        if last_sync:
            try:
                since_time = datetime.fromisoformat(last_sync.replace('Z', '+00:00'))
            except:
                since_time = datetime.now() - timedelta(hours=24)
        else:
            since_time = datetime.now() - timedelta(hours=24)
        
        # Get alerts since last sync
        from mongodb_database import mongo_db
        alerts = await mongo_db.get_user_alerts_since(user_id, since_time)
        
        mobile_alerts = []
        for alert in alerts:
            mobile_alerts.append({
                "id": alert["alert_id"],
                "camera_id": alert.get("camera_id"),
                "type": alert["type"],
                "message": alert["message"],
                "confidence": alert.get("confidence", 0),
                "timestamp": alert["timestamp"],
                "read": alert.get("read", False),
                "priority": alert.get("priority", "medium"),
                "has_image": bool(alert.get("image_url") or alert.get("image_base64"))
            })
        
        return {
            "alerts": mobile_alerts,
            "sync_timestamp": datetime.now().isoformat(),
            "count": len(mobile_alerts)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))