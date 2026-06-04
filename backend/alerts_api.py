from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, List
from datetime import datetime, timedelta
import pymongo
from bson import ObjectId
from mongodb_connection import get_database
from auth import get_current_user
from mongodb_models import MongoAlert

router = APIRouter(prefix="/api/alerts", tags=["alerts"])

@router.get("/")
async def get_alerts(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    camera_id: Optional[str] = Query(None),
    usecase: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    current_user = Depends(get_current_user)
):
    """
    Get alerts with advanced filtering and pagination
    """
    try:
        db = get_database()
        
        # Build filter query
        filter_query = {"user_id": ObjectId(current_user["_id"])}
        
        if camera_id:
            filter_query["camera_id"] = ObjectId(camera_id)
        
        if usecase and usecase != "all":
            filter_query["usecase"] = usecase
            
        if priority and priority != "all":
            if priority == "critical":
                filter_query["priority"] = "critical"
            elif priority == "high":
                filter_query["priority"] = {"$in": ["critical", "high"]}
            elif priority == "medium":
                filter_query["priority"] = {"$in": ["critical", "high", "medium"]}
        
        if status and status != "all":
            filter_query["status"] = status
            
        # Date range filter
        if start_date or end_date:
            date_filter = {}
            if start_date:
                date_filter["$gte"] = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            if end_date:
                date_filter["$lte"] = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            filter_query["timestamp"] = date_filter
        
        # Get total count
        total_count = db.alerts.count_documents(filter_query)
        
        # Calculate pagination
        skip = (page - 1) * limit
        total_pages = (total_count + limit - 1) // limit
        
        # Get alerts with pagination
        alerts_cursor = db.alerts.find(filter_query).sort("timestamp", -1).skip(skip).limit(limit)
        alerts = list(alerts_cursor)
        
        # Convert ObjectIds to strings
        for alert in alerts:
            alert["_id"] = str(alert["_id"])
            alert["user_id"] = str(alert["user_id"])
            alert["camera_id"] = str(alert["camera_id"])
            
        return {
            "alerts": alerts,
            "total": total_count,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch alerts: {str(e)}")

@router.get("/stats")
async def get_alert_stats(
    current_user = Depends(get_current_user)
):
    """
    Get alert statistics for dashboard
    """
    try:
        db = get_database()
        user_id = ObjectId(current_user["_id"])
        
        # Get counts by status
        pipeline = [
            {"$match": {"user_id": user_id}},
            {"$group": {
                "_id": "$status",
                "count": {"$sum": 1}
            }}
        ]
        status_stats = list(db.alerts.aggregate(pipeline))
        
        # Get counts by usecase
        pipeline = [
            {"$match": {"user_id": user_id}},
            {"$group": {
                "_id": "$usecase",
                "count": {"$sum": 1}
            }}
        ]
        usecase_stats = list(db.alerts.aggregate(pipeline))
        
        # Get counts by priority
        pipeline = [
            {"$match": {"user_id": user_id}},
            {"$group": {
                "_id": "$priority",
                "count": {"$sum": 1}
            }}
        ]
        priority_stats = list(db.alerts.aggregate(pipeline))
        
        # Get recent alerts count (last 24 hours)
        yesterday = datetime.utcnow() - timedelta(days=1)
        recent_count = db.alerts.count_documents({
            "user_id": user_id,
            "timestamp": {"$gte": yesterday}
        })
        
        return {
            "status_stats": {stat["_id"]: stat["count"] for stat in status_stats},
            "usecase_stats": {stat["_id"]: stat["count"] for stat in usecase_stats},
            "priority_stats": {stat["_id"]: stat["count"] for stat in priority_stats},
            "recent_count": recent_count,
            "total_count": db.alerts.count_documents({"user_id": user_id})
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch alert stats: {str(e)}")

@router.put("/{alert_id}/status")
async def update_alert_status(
    alert_id: str,
    status: str,
    current_user = Depends(get_current_user)
):
    """
    Update alert status (read, acknowledged, resolved)
    """
    try:
        db = get_database()
        
        if status not in ["unread", "read", "acknowledged", "resolved"]:
            raise HTTPException(status_code=400, detail="Invalid status")
        
        result = db.alerts.update_one(
            {
                "_id": ObjectId(alert_id),
                "user_id": ObjectId(current_user["_id"])
            },
            {"$set": {"status": status}}
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Alert not found")
            
        return {"message": "Alert status updated successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update alert status: {str(e)}")

@router.get("/usecases")
async def get_available_usecases(
    current_user = Depends(get_current_user)
):
    """
    Get available usecases for filtering
    """
    try:
        db = get_database()
        user_id = ObjectId(current_user["_id"])
        
        # Get distinct usecases for this user
        usecases = db.alerts.distinct("usecase", {"user_id": user_id})
        
        # Get cameras with their assigned usecases
        cameras = list(db.cameras.find(
            {"user_id": user_id, "is_active": True},
            {"name": 1, "assigned_usecase": 1, "detection_active": 1}
        ))
        
        for camera in cameras:
            camera["_id"] = str(camera["_id"])
        
        return {
            "usecases": usecases,
            "cameras": cameras
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch usecases: {str(e)}")

@router.delete("/{alert_id}")
async def delete_alert(
    alert_id: str,
    current_user = Depends(get_current_user)
):
    """
    Delete an alert
    """
    try:
        db = get_database()
        
        result = db.alerts.delete_one({
            "_id": ObjectId(alert_id),
            "user_id": ObjectId(current_user["_id"])
        })
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Alert not found")
            
        return {"message": "Alert deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete alert: {str(e)}")

@router.post("/bulk-update")
async def bulk_update_alerts(
    alert_ids: List[str],
    status: str,
    current_user = Depends(get_current_user)
):
    """
    Bulk update alert status
    """
    try:
        db = get_database()
        
        if status not in ["unread", "read", "acknowledged", "resolved"]:
            raise HTTPException(status_code=400, detail="Invalid status")
        
        object_ids = [ObjectId(aid) for aid in alert_ids]
        
        result = db.alerts.update_many(
            {
                "_id": {"$in": object_ids},
                "user_id": ObjectId(current_user["_id"])
            },
            {"$set": {"status": status}}
        )
        
        return {
            "message": f"Updated {result.modified_count} alerts",
            "modified_count": result.modified_count
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to bulk update alerts: {str(e)}")