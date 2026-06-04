from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime

from app.models import Alert, AlertCreate, PaginatedResponse
from app.database import get_database
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])

async def get_alerts_from_db(skip: int = 0, limit: int = 20, search: str = None):
    """Get alerts from user_alerts collection"""
    db = get_database()
    
    # Get all alert documents from user_alerts collection
    cursor = db.user_alerts.find({})
    all_alerts = []
    
    async for alert_doc in cursor:
        user_id = alert_doc["user_id"]
        alerts = alert_doc.get("alerts", [])
        
        # Get user info
        user = await db.users.find_one({"_id": user_id})
        user_email = user.get("email", "unknown") if user else "unknown"
        user_name = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "Unknown User"
        
        for alert in alerts:
            if search:
                # Apply search filter
                search_fields = [
                    alert.get("type", ""),
                    alert.get("message", ""),
                    alert.get("camera_id", ""),
                    user_email
                ]
                if not any(search.lower() in field.lower() for field in search_fields):
                    continue
            
            # Map priority to severity
            priority = alert.get("priority", "medium")
            severity_map = {
                "low": "low",
                "medium": "medium", 
                "high": "high",
                "critical": "critical"
            }
            severity = severity_map.get(priority.lower(), "medium")
            
            # Map status to acknowledged/resolved
            status = alert.get("status", "unread")
            acknowledged = status in ["acknowledged", "resolved"]
            resolved = status == "resolved"
            
            formatted_alert = {
                "id": str(alert.get("alert_id") or ""),
                "type": str(alert.get("type") or "unknown"),
                "severity": str(severity),
                "message": str(alert.get("message") or "No message"),
                "metadata": {},
                "snapshot_url": str(alert.get("image_url") or ""),
                "video_url": str(""),
                "device_id": str(alert.get("camera_id") or "unknown"),
                "customer_id": str(user_id),
                "timestamp": str(alert.get("timestamp") or ""),
                "acknowledged": bool(acknowledged),
                "acknowledged_by": str(""),
                "acknowledged_at": str(""),
                "resolved": bool(resolved),
                "resolved_by": str(""),
                "resolved_at": str(""),
                "created_at": str(alert.get("timestamp") or ""),
                "updated_at": str(alert.get("timestamp") or "")
            }
            all_alerts.append(formatted_alert)
    
    # Sort by timestamp (newest first)
    all_alerts.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    
    # Apply pagination
    total = len(all_alerts)
    start = skip
    end = skip + limit
    alerts = all_alerts[start:end]
    
    return alerts, total

@router.get("")
async def get_alerts(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1),
    search: str = Query(None),
    current_user = Depends(get_current_user)
):
    """Get all alerts - Admin only"""
    if "admin@csense.ai" not in current_user.email:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        alerts, total = await get_alerts_from_db(skip, limit, search)
        
        return {
            "items": alerts,
            "total": total,
            "page": 1,
            "size": len(alerts),
            "pages": 1
        }
    except Exception as e:
        print(f"Error getting alerts: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get alerts: {str(e)}")

@router.get("/{alert_id}")
async def get_alert(
    alert_id: str,
    current_user = Depends(get_current_user)
):
    """Get specific alert by ID"""
    if "admin@csense.ai" not in current_user.email:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        # Find alert in user_alerts collection
        cursor = db.user_alerts.find({"alerts.alert_id": alert_id})
        alert_doc = await cursor.to_list(1)
        
        if not alert_doc:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        alert_doc = alert_doc[0]
        user_id = alert_doc["user_id"]
        
        # Find the specific alert
        alert_data = None
        for alert in alert_doc.get("alerts", []):
            if alert.get("alert_id") == alert_id:
                alert_data = alert
                break
        
        if not alert_data:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        # Get user info
        user = await db.users.find_one({"_id": user_id})
        user_email = user.get("email", "unknown") if user else "unknown"
        user_name = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "Unknown User"
        
        # Map priority to severity
        priority = alert_data.get("priority", "medium")
        severity_map = {
            "low": "low",
            "medium": "medium", 
            "high": "high",
            "critical": "critical"
        }
        severity = severity_map.get(priority.lower(), "medium")
        
        # Map status to acknowledged/resolved
        status = alert_data.get("status", "unread")
        acknowledged = status in ["acknowledged", "resolved"]
        resolved = status == "resolved"
        
        alert = {
            "id": str(alert_data.get("alert_id")),
            "type": str(alert_data.get("type", "unknown")),
            "severity": str(severity),
            "message": str(alert_data.get("message", "No message")),
            "metadata": {},
            "snapshot_url": str(alert_data.get("image_url") or ""),
            "video_url": str(""),
            "device_id": str(alert_data.get("camera_id", "unknown")),
            "customer_id": str(user_id),
            "timestamp": str(alert_data.get("timestamp")),
            "acknowledged": bool(acknowledged),
            "acknowledged_by": str(""),
            "acknowledged_at": str(""),
            "resolved": bool(resolved),
            "resolved_by": str(""),
            "resolved_at": str(""),
            "created_at": str(alert_data.get("timestamp")),
            "updated_at": str(alert_data.get("timestamp"))
        }
        
        return alert
    except Exception as e:
        print(f"Error getting alert: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get alert: {str(e)}")

@router.put("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    current_user = Depends(get_current_user)
):
    """Acknowledge alert"""
    if "admin@csense.ai" not in current_user.email:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        result = await db.user_alerts.update_one(
            {"alerts.alert_id": alert_id},
            {
                "$set": {
                    "alerts.$.status": "acknowledged"
                }
            }
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {"message": "Alert acknowledged successfully"}
    except Exception as e:
        print(f"Error acknowledging alert: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to acknowledge alert: {str(e)}")

@router.put("/{alert_id}/resolve")
async def resolve_alert(
    alert_id: str,
    current_user = Depends(get_current_user)
):
    """Resolve alert"""
    if "admin@csense.ai" not in current_user.email:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        result = await db.user_alerts.update_one(
            {"alerts.alert_id": alert_id},
            {
                "$set": {
                    "alerts.$.status": "resolved"
                }
            }
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {"message": "Alert resolved successfully"}
    except Exception as e:
        print(f"Error resolving alert: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to resolve alert: {str(e)}")