import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import List, Set
from fastapi import APIRouter, HTTPException, Depends, Request
from datetime import datetime

from mongodb_auth import get_current_active_user

router = APIRouter(tags=["parking"])

@router.get("/api/debug/parking/{camera_id}")
async def debug_parking_data(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Debug endpoint to check parking data in database"""
    try:
        from mongodb_connection import get_async_collections
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            return {"error": "Database not initialized"}
        
        # Check parking zones
        zones_cursor = async_db.parking_zones.find({"camera_id": camera_id})
        zones = await zones_cursor.to_list(length=None)
        
        # Check parking events
        events_cursor = async_db.parking_events.find({"camera_id": camera_id}).sort("timestamp", -1).limit(10)
        events = await events_cursor.to_list(length=None)
        
        # Check parking analytics
        analytics_cursor = async_db.parking_analytics.find({"camera_id": camera_id}).sort("date", -1).limit(5)
        analytics = await analytics_cursor.to_list(length=None)
        
        # Convert ObjectIds to strings for JSON serialization
        for zone in zones:
            zone["_id"] = str(zone["_id"])
        for event in events:
            event["_id"] = str(event["_id"])
        for analytic in analytics:
            analytic["_id"] = str(analytic["_id"])
        
        debug_data = {
            "camera_id": camera_id,
            "zones_count": len(zones),
            "zones": zones,
            "events_count": len(events),
            "recent_events": events,
            "analytics_count": len(analytics),
            "analytics": analytics,
            "timestamp": datetime.now().isoformat()
        }
        
        print(f"🔍 DEBUG: Parking data for camera {camera_id}: {debug_data}")
        return debug_data
        
    except Exception as e:
        print(f"❌ DEBUG: Error getting parking data: {e}")
        return {"error": str(e)}



@router.post("/api/debug/parking/{camera_id}/create-test-events")
async def create_test_parking_events(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Create test parking events for debugging"""
    try:
        from mongodb_connection import get_async_collections
        from datetime import datetime, timedelta
        import random
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            return {"error": "Database not initialized"}
        
        # Create some test events
        test_events = []
        base_time = datetime.now()
        
        for i in range(5):
            event_time = base_time - timedelta(hours=i)
            event_types = ["parked", "violation", "left"]
            event_type = random.choice(event_types)
            
            event = {
                "camera_id": camera_id,
                "vehicle_id": f"test_vehicle_{i}",
                "zone_id": f"zone_{i % 2}",
                "event_type": event_type,
                "vehicle_type": "car",
                "timestamp": event_time,
                "confidence": random.uniform(0.8, 0.95),
                "metadata": {"test": True}
            }
            
            result = await async_db.parking_events.insert_one(event)
            event["_id"] = str(result.inserted_id)
            test_events.append(event)
        
        print(f"🔍 DEBUG: Created {len(test_events)} test parking events for camera {camera_id}")
        
        # Also update analytics
        await mongo_db._update_parking_analytics(camera_id)
        
        return {
            "success": True,
            "message": f"Created {len(test_events)} test events",
            "events": test_events
        }
        
    except Exception as e:
        print(f"❌ DEBUG: Error creating test events: {e}")
        return {"error": str(e)}

# Parking API endpoints


@router.get("/api/parking/analytics/{camera_id}")
async def get_parking_analytics_main(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get parking analytics for a camera - fallback endpoint"""
    try:
        print(f"🔍 MAIN ANALYTICS: Request for camera {camera_id}")
        
        # Use the same logic as the parking_analytics_api
        from mongodb_connection import get_async_collections
        from datetime import datetime, timedelta
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            return {"error": "Database not initialized"}
        
        # Get today's date range
        start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = start_date + timedelta(days=1)
        
        # Get parking events
        events_cursor = async_db.parking_events.find({
            "camera_id": camera_id,
            "timestamp": {"$gte": start_date, "$lt": end_date}
        })
        events = await events_cursor.to_list(length=None)
        
        # If no parking events, use violations
        if len(events) == 0:
            violations_cursor = async_db.parking_events.find({
                "camera_id": camera_id,
                "event_type": "violation"
            }).limit(50)
            
            violations_list = await violations_cursor.to_list(length=None)
            
            # Convert violations to events format
            for violation in violations_list:
                events.append({
                    "vehicle_id": violation.get("vehicle_id", "unknown"),
                    "event_type": "violation",
                    "timestamp": violation.get("timestamp", datetime.now()),
                    "zone_id": violation.get("zone_id"),
                    "vehicle_type": violation.get("vehicle_type", "car")
                })
        
        # Calculate analytics
        total_vehicles = len(set(e.get("vehicle_id") for e in events if e.get("event_type") in ["parked", "violation"]))
        violations = len([e for e in events if e.get("event_type") == "violation"])
        parked_count = len([e for e in events if e.get("event_type") == "parked"])
        left_count = len([e for e in events if e.get("event_type") == "left"])
        current_parked = max(0, parked_count - left_count)
        
        # Use violations as base data if no proper events
        if total_vehicles == 0 and violations > 0:
            total_vehicles = violations
            current_parked = min(violations, 5)
        
        # Hourly breakdown
        hourly_data = [0] * 24
        for event in events:
            if event.get("timestamp"):
                try:
                    if hasattr(event["timestamp"], 'hour'):
                        hour = event["timestamp"].hour
                    else:
                        dt = datetime.fromisoformat(str(event["timestamp"]).replace('Z', '+00:00'))
                        hour = dt.hour
                    hourly_data[hour] += 1
                except:
                    continue
        
        response = {
            "camera_id": camera_id,
            "date": start_date.strftime("%Y-%m-%d"),
            "total_vehicles": total_vehicles,
            "violations": violations,
            "current_parked": max(0, current_parked),
            "peak_occupancy": max(hourly_data) if hourly_data else 0,
            "hourly_data": hourly_data,
            "events": events[-10:] if events else []
        }
        
        print(f"✅ MAIN ANALYTICS: Returning: {response}")
        return response
        
    except Exception as e:
        print(f"❌ MAIN ANALYTICS: Error: {e}")
        # Return default data instead of error
        return {
            "camera_id": camera_id,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "total_vehicles": 0,
            "violations": 0,
            "current_parked": 0,
            "peak_occupancy": 0,
            "hourly_data": [0] * 24,
            "events": []
        }



@router.get("/api/parking/occupancy/{camera_id}")
async def get_parking_occupancy(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get current parking zone occupancy"""
    try:
        from services.parking_database import parking_db
        if not parking_db:
            raise HTTPException(status_code=500, detail="Parking database not initialized")
        
        zones = await parking_db.get_parking_zones(camera_id)
        # Add occupancy calculation
        for zone in zones:
            zone["current_vehicles"] = 2  # Mock data
            zone["occupancy_rate"] = (zone["current_vehicles"] / zone.get("max_vehicles", 10)) * 100
        
        return {"zones": zones}
    except Exception as e:
        print(f"Error getting parking occupancy: {e}")
        raise HTTPException(status_code=500, detail="Failed to get parking occupancy")



@router.get("/api/parking/violations/{camera_id}")
async def get_parking_violations(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get recent parking violations"""
    try:
        from mongodb_connection import get_async_collections
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            return {"violations": []}
        
        # Get recent violations from alerts
        violations_cursor = async_db.alerts.find({
            "cameraId": camera_id,
            "type": "no_parking_violation",
            "timestamp": {"$gte": datetime.now() - timedelta(days=7)}
        }).sort("timestamp", -1).limit(10)
        
        violations = []
        async for violation in violations_cursor:
            violations.append({
                "vehicle_id": violation.get("metadata", {}).get("vehicle_id", "Unknown"),
                "message": violation.get("message", "Parking violation"),
                "timestamp": violation.get("timestamp", datetime.now().isoformat())
            })
        
        return {"violations": violations}
    except Exception as e:
        print(f"Error getting parking violations: {e}")
        raise HTTPException(status_code=500, detail="Failed to get parking violations")



@router.post("/api/parking/zones/{camera_id}")
async def set_parking_zones(camera_id: str, zones: List[dict], current_user: dict = Depends(get_current_active_user)):
    """Set parking zones for a camera with auto-restart detection and stream cleanup"""
    try:
        print(f"🎯 API: Setting {len(zones)} parking zones for camera {camera_id}")
        
        # Save to database
        await mongo_db.save_parking_zones(camera_id, zones)
        print(f"✅ API: Zones saved to database for camera {camera_id}")
        
        # Auto-stop camera stream after zone configuration
        stream_stopped = False
        try:
            await stop_camera_stream_simple(camera_id, current_user)
            stream_stopped = True
            print(f"✅ Auto-stopped camera stream after zone configuration")
        except Exception as stream_error:
            print(f"⚠️ Auto-stream stop failed: {stream_error}")
        
        # Check if parking detection is currently running
        camera = await mongo_db.get_camera_by_id(camera_id)
        active_usecase = camera.get("active_usecase", [])
        
        # Handle legacy single string values
        if isinstance(active_usecase, str):
            active_usecase = [active_usecase] if active_usecase not in ["none", ""] else []
        
        detection_restarted = False
        
        if "parking_analysis" in active_usecase:
            print(f"🔄 Parking detection active - restarting with new zones")
            
            try:
                # 1. Stop current detection
                await stop_individual_detection(camera_id, "parking_analysis")
                print(f"🛑 Stopped parking detection for {camera_id}")
                
                # 2. Update zones in model
                from detection_models_fixed import detection_manager
                if detection_manager and hasattr(detection_manager, 'models'):
                    parking_model = detection_manager.models.get('parking_analysis')
                    if parking_model and hasattr(parking_model, 'restart_detection_with_new_zones'):
                        parking_model.restart_detection_with_new_zones(camera_id, zones)
                        print(f"✅ Updated parking model with new zones")
                
                # 3. Restart detection with new zones
                rtsp_url = camera.get('rtsp_url')
                user_email = current_user["email"]
                
                if rtsp_url and rtsp_url != "None":
                    result = await start_individual_detection(camera_id, "parking_analysis", rtsp_url, user_email)
                    if result:
                        detection_restarted = True
                        print(f"✅ Restarted parking detection with new zones")
                    else:
                        print(f"❌ Failed to restart parking detection")
                else:
                    print(f"⚠️ No valid RTSP URL for restart")
                    
            except Exception as restart_error:
                print(f"❌ Error restarting detection: {restart_error}")
        else:
            # Just update zones in model for future use
            from detection_models_fixed import detection_manager
            if detection_manager and hasattr(detection_manager, 'models'):
                parking_model = detection_manager.models.get('parking_analysis')
                if parking_model and hasattr(parking_model, 'set_parking_zones'):
                    parking_model.set_parking_zones(camera_id, zones)
                    print(f"✅ Updated zones in model for future use")
        
        return {
            "status": "success", 
            "message": "Zones updated and detection restarted" if detection_restarted else "Zones updated",
            "zones_count": len(zones),
            "detection_restarted": detection_restarted,
            "stream_auto_stopped": stream_stopped,
            "camera_id": camera_id
        }
        
    except Exception as e:
        print(f"❌ API: Error setting parking zones: {e}")
        raise HTTPException(status_code=500, detail=str(e))

