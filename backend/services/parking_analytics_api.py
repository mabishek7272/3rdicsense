"""
Parking Analytics API - Phase 3 Implementation
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from datetime import datetime, timedelta, timezone
from bson import ObjectId

router = APIRouter(prefix="/api/parking", tags=["parking-analytics"])

# Import the dependency function directly
from main import get_current_active_user
from mongodb_database import mongo_db

@router.get("/analytics/{camera_id}")
async def get_parking_analytics(camera_id: str, date: str = None, current_user: dict = Depends(get_current_active_user)):
    """Get parking analytics for camera"""
    try:
        print(f"🔍 ANALYTICS API: Request for camera {camera_id}, date: {date}")
        print(f"🔍 ANALYTICS API: User ID: {current_user.get('_id')}")
        
        from mongodb_connection import async_db
        
        # Handle "all" camera aggregation
        if camera_id == "all":
            print(f"🔍 ANALYTICS API: Aggregating data for all user cameras")
            # Get all user cameras with parking-analysis usecase
            user_cameras = await mongo_db.get_user_cameras(str(current_user["_id"]))
            parking_cameras = []
            for camera in user_cameras:
                usecases = camera.get("assigned_usecase", [])
                if isinstance(usecases, str):
                    usecases = [usecases]
                if "parking-analysis" in usecases:
                    parking_cameras.append(camera)
            
            if not parking_cameras:
                print(f"❌ ANALYTICS API: No parking cameras found for user")
                raise HTTPException(status_code=404, detail="No parking cameras found")
            
            print(f"🔍 ANALYTICS API: Found {len(parking_cameras)} parking cameras")
        else:
            # Verify single camera access
            camera = await async_db.cameras.find_one({"_id": ObjectId(camera_id)})
            print(f"🔍 ANALYTICS API: Camera found: {camera is not None}")
            if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
                print(f"❌ ANALYTICS API: Access denied - Camera user: {camera.get('user_id') if camera else 'None'}, Request user: {current_user['_id']}")
                raise HTTPException(status_code=403, detail="Access denied")
            parking_cameras = [camera]
        
        # Get date range
        if date:
            start_date = datetime.strptime(date, "%Y-%m-%d")
        else:
            start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        end_date = start_date + timedelta(days=1)
        print(f"🔍 ANALYTICS API: Date range: {start_date} to {end_date}")
        
        # Get parking events
        query = {
            "camera_id": camera_id,
            "timestamp": {"$gte": start_date, "$lt": end_date}
        }
        print(f"🔍 ANALYTICS API: Query: {query}")
        
        events_cursor = async_db.parking_events.find(query)
        events = []
        async for event in events_cursor:
            events.append(event)
        
        print(f"🔍 ANALYTICS API: Found {len(events)} parking events")
        
        # Calculate analytics
        now = datetime.now(timezone.utc)
        recent_time = now - timedelta(minutes=10)
        
        # Get recent events for current parked count
        recent_events = [e for e in events if e.get("timestamp") and 
                        (e["timestamp"] >= recent_time if hasattr(e["timestamp"], 'hour') 
                         else datetime.fromisoformat(str(e["timestamp"]).replace('Z', '+00:00')) >= recent_time)]
        
        # Current parked = unique vehicles detected in last 10 minutes
        current_parked_vehicles = set(e.get("vehicle_id") for e in recent_events 
                                    if e.get("vehicle_id") and e.get("vehicle_id") != "unknown")
        
        unique_vehicles = set(e.get("vehicle_id") for e in events if e.get("vehicle_id") and e.get("vehicle_id") != "unknown")
        total_vehicles = len(unique_vehicles)
        violations = len([e for e in events if e.get("event_type") == "violation"])
        current_parked = len(current_parked_vehicles)
        
        print(f"🔍 ANALYTICS API: Calculated - Total: {total_vehicles}, Violations: {violations}, Current: {current_parked}")
        
        # Hourly breakdown
        hourly_vehicles = {}
        for event in events:
            if event.get("timestamp") and event.get("vehicle_id") and event.get("vehicle_id") != "unknown":
                try:
                    if hasattr(event["timestamp"], 'hour'):
                        hour = event["timestamp"].hour
                    else:
                        dt = datetime.fromisoformat(str(event["timestamp"]).replace('Z', '+00:00'))
                        hour = dt.hour
                    
                    if hour not in hourly_vehicles:
                        hourly_vehicles[hour] = set()
                    hourly_vehicles[hour].add(event["vehicle_id"])
                except Exception as e:
                    print(f"⚠️ ANALYTICS API: Error processing timestamp: {e}")
        
        hourly_data = [len(hourly_vehicles.get(hour, set())) for hour in range(24)]
        
        # Convert events to JSON-serializable format
        serializable_events = []
        for event in events[-10:]:
            serializable_event = {
                "vehicle_id": event.get("vehicle_id", "unknown"),
                "event_type": event.get("event_type", "unknown"),
                "timestamp": event.get("timestamp"),
                "zone_id": event.get("zone_id"),
                "vehicle_type": event.get("vehicle_type", "car")
            }
            serializable_events.append(serializable_event)
        
        print(f"✅ ANALYTICS API: Returning analytics for camera {camera_id}")
        return {
            "camera_id": camera_id,
            "date": start_date.strftime("%Y-%m-%d"),
            "total_vehicles": total_vehicles,
            "current_parked": current_parked,
            "violations": violations,
            "peak_occupancy": max(hourly_data) if hourly_data else 0,
            "hourly_data": hourly_data,
            "recent_events": serializable_events
        }
        
    except Exception as e:
        print(f"❌ ANALYTICS API: Error: {str(e)}")
        import traceback
        print(f"❌ ANALYTICS API: Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Analytics error: {str(e)}")


@router.get("/occupancy/{camera_id}")
async def get_parking_occupancy(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get current parking occupancy"""
    try:
        from mongodb_connection import async_db
        
        # Handle "all" camera aggregation
        if camera_id == "all":
            user_cameras = await mongo_db.get_user_cameras(str(current_user["_id"]))
            parking_cameras = []
            for camera in user_cameras:
                usecases = camera.get("assigned_usecase", [])
                if isinstance(usecases, str):
                    usecases = [usecases]
                if "parking-analysis" in usecases:
                    parking_cameras.append(camera)
            
            if not parking_cameras:
                return {"occupancy": 0, "total_spaces": 0, "available_spaces": 0}
            
            # Aggregate occupancy from all parking cameras
            total_occupancy = 0
            total_spaces = 0
            
            for camera in parking_cameras:
                camera_id_str = str(camera["_id"])
                # Get recent events for this camera
                now = datetime.now(timezone.utc)
                recent_time = now - timedelta(minutes=10)
                
                events_cursor = async_db.parking_events.find({
                    "camera_id": camera_id_str,
                    "timestamp": {"$gte": recent_time}
                })
                
                events = []
                async for event in events_cursor:
                    events.append(event)
                
                # Count unique vehicles in last 10 minutes
                current_vehicles = set(e.get("vehicle_id") for e in events 
                                     if e.get("vehicle_id") and e.get("vehicle_id") != "unknown")
                
                camera_occupancy = len(current_vehicles)
                camera_spaces = camera.get("parking_spaces", 10)  # Default 10 spaces
                
                total_occupancy += camera_occupancy
                total_spaces += camera_spaces
            
            return {
                "occupancy": total_occupancy,
                "total_spaces": total_spaces,
                "available_spaces": max(0, total_spaces - total_occupancy),
                "occupancy_rate": round((total_occupancy / total_spaces * 100) if total_spaces > 0 else 0, 1)
            }
        
        else:
            # Single camera occupancy
            camera = await async_db.cameras.find_one({"_id": ObjectId(camera_id)})
            if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
                raise HTTPException(status_code=403, detail="Access denied")
            
            # Get recent events
            now = datetime.now(timezone.utc)
            recent_time = now - timedelta(minutes=10)
            
            events_cursor = async_db.parking_events.find({
                "camera_id": camera_id,
                "timestamp": {"$gte": recent_time}
            })
            
            events = []
            async for event in events_cursor:
                events.append(event)
            
            # Count unique vehicles
            current_vehicles = set(e.get("vehicle_id") for e in events 
                                 if e.get("vehicle_id") and e.get("vehicle_id") != "unknown")
            
            occupancy = len(current_vehicles)
            total_spaces = camera.get("parking_spaces", 10)
            
            return {
                "occupancy": occupancy,
                "total_spaces": total_spaces,
                "available_spaces": max(0, total_spaces - occupancy),
                "occupancy_rate": round((occupancy / total_spaces * 100) if total_spaces > 0 else 0, 1)
            }
            
    except Exception as e:
        print(f"❌ OCCUPANCY API: Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Occupancy error: {str(e)}")


@router.get("/violations/{camera_id}")
async def get_parking_violations(camera_id: str, limit: int = 20, current_user: dict = Depends(get_current_active_user)):
    """Get parking violations"""
    try:
        print(f"🔍 VIOLATIONS API: Request for camera {camera_id}, limit: {limit}")
        from mongodb_connection import async_db
        
        # Handle "all" camera aggregation
        if camera_id == "all":
            user_cameras = await mongo_db.get_user_cameras(str(current_user["_id"]))
            parking_cameras = []
            for camera in user_cameras:
                usecases = camera.get("assigned_usecase", [])
                if isinstance(usecases, str):
                    usecases = [usecases]
                if "parking-analysis" in usecases:
                    parking_cameras.append(str(camera["_id"]))
            
            if not parking_cameras:
                print(f"🔍 VIOLATIONS API: No parking cameras found")
                return {"violations": [], "total": 0}
            
            # Get violations from all parking cameras
            violations_cursor = async_db.parking_events.find({
                "camera_id": {"$in": parking_cameras},
                "event_type": "violation"
            }).sort("timestamp", -1).limit(limit)
            
        else:
            # Single camera violations
            camera = await async_db.cameras.find_one({"_id": ObjectId(camera_id)})
            if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
                raise HTTPException(status_code=403, detail="Access denied")
            
            violations_cursor = async_db.parking_events.find({
                "camera_id": camera_id,
                "event_type": "violation"
            }).sort("timestamp", -1).limit(limit)
        
        violations = []
        async for violation in violations_cursor:
            violations.append({
                "id": str(violation.get("_id", "")),
                "vehicle_id": violation.get("vehicle_id", "unknown"),
                "timestamp": violation.get("timestamp"),
                "camera_id": violation.get("camera_id"),
                "zone_id": violation.get("zone_id"),
                "vehicle_type": violation.get("vehicle_type", "car"),
                "violation_type": violation.get("violation_type", "parking")
            })
        
        print(f"🔍 VIOLATIONS API: Found {len(violations)} violations")
        print(f"✅ VIOLATIONS API: Returning: {{'violations': [], 'total': {len(violations)}}}")
        
        return {
            "violations": violations,
            "total": len(violations)
        }
        
    except Exception as e:
        print(f"❌ VIOLATIONS API: Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Violations error: {str(e)}")