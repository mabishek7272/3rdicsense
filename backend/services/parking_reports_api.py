"""
Parking Reports API - Phase 4 Implementation
"""
from fastapi import APIRouter, HTTPException, Depends, Response
from typing import Dict, Any
from datetime import datetime, timedelta
from bson import ObjectId
import io
import json

router = APIRouter(prefix="/api/parking", tags=["parking-reports"])

async def get_current_user():
    from main import get_current_active_user
    return get_current_active_user

@router.get("/reports/{camera_id}")
async def generate_parking_report(
    camera_id: str, 
    start_date: str, 
    end_date: str, 
    format: str = "json",
    current_user: dict = Depends(get_current_user)
):
    """Generate parking report for date range"""
    try:
        from mongodb_connection import async_db
        
        # Verify camera access
        camera = await async_db.cameras.find_one({"_id": ObjectId(camera_id)})
        if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Parse dates
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
        
        # Get events
        events_cursor = async_db.parking_events.find({
            "camera_id": camera_id,
            "timestamp": {"$gte": start, "$lt": end}
        })
        
        events = []
        async for event in events_cursor:
            event["_id"] = str(event["_id"])
            events.append(event)
        
        # Calculate summary
        total_vehicles = len([e for e in events if e.get("event_type") == "vehicle_parked"])
        violations = len([e for e in events if e.get("event_type") == "parking_violation"])
        avg_duration = sum([e.get("duration_minutes", 0) for e in events]) / len(events) if events else 0
        
        report_data = {
            "camera_id": camera_id,
            "camera_name": camera.get("name", "Unknown"),
            "period": {"start": start_date, "end": end_date},
            "summary": {
                "total_vehicles": total_vehicles,
                "violations": violations,
                "avg_duration_minutes": round(avg_duration, 1)
            },
            "events": events,
            "generated_at": datetime.now().isoformat()
        }
        
        if format == "csv":
            # Generate CSV
            import csv
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["Timestamp", "Event Type", "Vehicle ID", "Duration", "Zone"])
            
            for event in events:
                writer.writerow([
                    event.get("timestamp", ""),
                    event.get("event_type", ""),
                    event.get("vehicle_id", ""),
                    event.get("duration_minutes", ""),
                    event.get("zone_id", "")
                ])
            
            csv_content = output.getvalue()
            return Response(
                content=csv_content,
                media_type="text/csv",
                headers={"Content-Disposition": f"attachment; filename=parking_report_{camera_id}_{start_date}_{end_date}.csv"}
            )
        
        return report_data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/notifications/mobile")
async def send_mobile_notification(notification_data: Dict[str, Any], current_user: dict = Depends(get_current_user)):
    """Send mobile push notification for parking events"""
    try:
        from fcm_notification_service import fcm_service
        from mongodb_connection import async_db
        
        user_id = str(current_user["_id"])
        
        # Get user's FCM tokens
        tokens_cursor = async_db.fcm_tokens.find({"user_id": user_id, "is_active": True})
        tokens = []
        async for token_doc in tokens_cursor:
            tokens.append(token_doc["fcm_token"])
        
        if tokens:
            alert_data = {
                "type": "parking_notification",
                "message": notification_data.get("message", "Parking notification"),
                "camera_name": notification_data.get("camera_name", "Camera"),
                "timestamp": datetime.now().isoformat()
            }
            
            result = await fcm_service.send_alert_notification(tokens, alert_data, user_id)
            return {"success": True, "sent_to": result.get("success_count", 0)}
        
        return {"success": False, "message": "No mobile devices registered"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/zones/{zone_id}/duration-limit")
async def set_duration_limit(zone_id: str, limit_data: Dict[str, Any], current_user: dict = Depends(get_current_user)):
    """Set parking duration limit for zone"""
    try:
        from mongodb_connection import async_db
        
        # Verify zone ownership
        zone = await async_db.parking_zones.find_one({"_id": ObjectId(zone_id)})
        if not zone:
            raise HTTPException(status_code=404, detail="Zone not found")
        
        camera = await async_db.cameras.find_one({"_id": ObjectId(zone["camera_id"])})
        if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
            raise HTTPException(status_code=403, detail="Access denied")
        
        duration_limit = limit_data.get("duration_limit_hours", 2)
        
        await async_db.parking_zones.update_one(
            {"_id": ObjectId(zone_id)},
            {"$set": {"duration_limit_hours": duration_limit}}
        )
        
        return {"success": True, "duration_limit_hours": duration_limit}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))