import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Set
from fastapi import APIRouter, HTTPException, Depends, Request, BackgroundTasks
from datetime import datetime
import base64
import time
import os
import requests

from mongodb_database import MongoDatabase
from mongodb_auth import create_access_token, get_current_active_user
from permission_middleware import PermissionMiddleware

# Import all shared state and utilities from the services layer
from services.shared import (
    active_detections,
    user_stopped_streams,
    UNIFIED_DETECTION_ENDPOINT,
    SNAPSHOT_DIR,
    _get_primary_usecase,
    send_alert_to_authorized_users,
    restore_active_detections,
    check_and_restore_missing_detections,
)

# Detection manager — loaded lazily at module level from the global init
try:
    from detection_models_fixed import detection_manager
except Exception:
    detection_manager = None

# Camera stream helpers — moved to service layer
try:
    from services.detection_service import (
        stop_camera_stream_logic as stop_camera_stream_simple,
        stop_individual_detection,
        start_individual_detection,
    )
except Exception as e:
    print(f"⚠️ Failed to import detection service helpers: {e}")
    stop_camera_stream_simple = None
    stop_individual_detection = None
    start_individual_detection = None

router = APIRouter(tags=["detection"])
mongo_db = MongoDatabase()

@router.post("/api/restricted-area-ph/set-zone/{camera_id}")
async def set_restricted_area_ph_zone(camera_id: str, request: Request, current_user: dict = Depends(get_current_active_user)):
    """Set restricted area PH zone for a camera with auto-stream cleanup"""
    try:
        data = await request.json()
        polygon_points = data.get("polygon_points", [])
        
        if len(polygon_points) < 3:
            raise HTTPException(status_code=400, detail="Zone must have at least 3 points")
        
        user_id = str(current_user["_id"])
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "modify")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to modify this camera")
        
        # Auto-stop camera stream after zone configuration
        stream_stopped = False
        try:
            await stop_camera_stream_simple(camera_id, current_user)
            stream_stopped = True
            print(f"✅ Auto-stopped camera stream after zone configuration")
        except Exception as stream_error:
            print(f"⚠️ Auto-stream stop failed: {stream_error}")
        
        # Import and update the model
        from restricted_area_ph_detection import restricted_area_ph_detector
        restricted_area_ph_detector.set_zone(camera_id, polygon_points)
        
        # Check if detection is active and restart if needed
        camera = await mongo_db.get_camera_by_id(camera_id)
        active_usecase = camera.get("active_usecase", [])
        if isinstance(active_usecase, str):
            active_usecase = [active_usecase] if active_usecase not in ["none", ""] else []
        
        detection_restarted = False
        if "restricted_area_ph" in active_usecase:
            try:
                await stop_individual_detection(camera_id, "restricted_area_ph")
                rtsp_url = camera.get('rtsp_url')
                if rtsp_url and rtsp_url != "None":
                    result = await start_individual_detection(camera_id, "restricted_area_ph", rtsp_url, current_user["email"])
                    detection_restarted = result
            except Exception as e:
                print(f"❌ Error restarting restricted area detection: {e}")
        
        return {
            "status": "success",
            "message": "Restricted area zone updated" + (" and detection restarted" if detection_restarted else ""),
            "camera_id": camera_id,
            "zone_points": len(polygon_points),
            "detection_restarted": detection_restarted,
            "stream_auto_stopped": stream_stopped
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error setting restricted area zone: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/api/restricted-area-ph/get-zone/{camera_id}")
async def get_restricted_area_ph_zone(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get restricted area PH zone for a camera"""
    try:
        user_id = str(current_user["_id"])
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "view")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to view this camera")
        
        from restricted_area_ph_detection import restricted_area_ph_detector
        zone = restricted_area_ph_detector.get_zone(camera_id)
        
        return {
            "camera_id": camera_id,
            "polygon_points": zone if zone else [],
            "has_zone": zone is not None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error getting restricted area zone: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/api/detection/zone-intrusion/set-zone/{camera_id}")
async def set_zone_intrusion_zone(camera_id: str, request: Request, current_user: dict = Depends(get_current_active_user)):
    """Set intrusion zone for zone-based intrusion detection with auto-stream cleanup"""
    try:
        data = await request.json()
        polygon_points = data.get("polygon_points", [])
        
        if len(polygon_points) < 3:
            raise HTTPException(status_code=400, detail="Intrusion zone must have at least 3 points")
        
        user_id = str(current_user["_id"])
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "modify")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to modify this camera")
        
        # Auto-stop camera stream after zone configuration
        stream_stopped = False
        try:
            await stop_camera_stream_simple(camera_id, current_user)
            stream_stopped = True
            print(f"✅ Auto-stopped camera stream after zone configuration")
        except Exception as stream_error:
            print(f"⚠️ Auto-stream stop failed: {stream_error}")
        
        # Update the zone-based intrusion detection model
        from detection_models_fixed import detection_manager
        if detection_manager and 'zone_intrusion_detection' in detection_manager.models:
            intrusion_model = detection_manager.models['zone_intrusion_detection']
            intrusion_model.set_intrusion_zone(camera_id, polygon_points)
        
        # Check if detection is active and restart if needed
        camera = await mongo_db.get_camera_by_id(camera_id)
        active_usecase = camera.get("active_usecase", [])
        if isinstance(active_usecase, str):
            active_usecase = [active_usecase] if active_usecase not in ["none", ""] else []
        
        detection_restarted = False
        if "zone_intrusion_detection" in active_usecase:
            try:
                await stop_individual_detection(camera_id, "zone_intrusion_detection")
                rtsp_url = camera.get('rtsp_url')
                if rtsp_url and rtsp_url != "None":
                    result = await start_individual_detection(camera_id, "zone_intrusion_detection", rtsp_url, current_user["email"])
                    detection_restarted = result
            except Exception as e:
                print(f"❌ Error restarting zone intrusion detection: {e}")
        
        return {
            "status": "success",
            "message": "Zone-based intrusion zone updated" + (" and detection restarted" if detection_restarted else ""),
            "camera_id": camera_id,
            "zone_points": len(polygon_points),
            "detection_restarted": detection_restarted,
            "stream_auto_stopped": stream_stopped
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error setting zone intrusion zone: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/api/detection/zone-intrusion/get-zone/{camera_id}")
async def get_zone_intrusion_zone(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get intrusion zone for zone-based intrusion detection"""
    try:
        user_id = str(current_user["_id"])
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "view")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to view this camera")
        
        from detection_models_fixed import detection_manager
        zone = None
        if detection_manager and 'zone_intrusion_detection' in detection_manager.models:
            intrusion_model = detection_manager.models['zone_intrusion_detection']
            zone = intrusion_model.get_intrusion_zone(camera_id)
        
        return {
            "camera_id": camera_id,
            "polygon_points": zone if zone else [],
            "has_zone": zone is not None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error getting zone intrusion zone: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Startup event handler


@router.post("/api/alerts/detection-callback")
async def handle_detection_alert(request: Request, background_tasks: BackgroundTasks):
    """Handle detection alerts and store in user-grouped format"""
    try:
        alert_data = await request.json()
        camera_id = alert_data.get("cameraId")
        
        print(f"🚨 DETECTION ALERT RECEIVED: {alert_data.get('type')} from {camera_id}")
        
        # Get camera and user info
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            print(f"❌ Camera {camera_id} not found in database")
            return {"status": "ignored", "reason": "Camera not found"}
        
        user_id = str(camera.get("user_id"))
        camera_name = camera.get("name", "Unknown Camera")
        
        print(f"💾 Storing alert for user {user_id}, camera {camera_name}")
        
        # Handle image_url if present (detection service should save images and send URLs)
        image_url = None
        
        # Check for image_url first (preferred method)
        if alert_data.get("image_url"):
            image_url = alert_data["image_url"]
            print(f"🖼️ Using provided image URL: {image_url}")
        elif alert_data.get("metadata", {}).get("image_url"):
            image_url = alert_data["metadata"]["image_url"]
            print(f"🖼️ Using metadata image URL: {image_url}")
        
        # Fallback: Handle base64 image if no URL provided (for backward compatibility)
        image_data_b64 = None
        if not image_url:
            if alert_data.get("image_base64"):
                image_data_b64 = alert_data["image_base64"]
            elif alert_data.get("metadata", {}).get("image_base64"):
                image_data_b64 = alert_data["metadata"]["image_base64"]
            elif alert_data.get("image"):
                image_data_b64 = alert_data["image"]
        
        if image_data_b64 and not image_url:
            try:
                # Remove data URL prefix if present
                if image_data_b64.startswith('data:image'):
                    image_data_b64 = image_data_b64.split(',')[1]
                
                image_data = base64.b64decode(image_data_b64)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{alert_data.get('type', 'alert')}_{timestamp}_{camera_id}.jpg"
                image_path = os.path.join(SNAPSHOT_DIR, filename)
                
                with open(image_path, "wb") as f:
                    f.write(image_data)
                
                # Create full URL for frontend access - use backend URL for static files
                image_url = f"https://csense.airivu.in/snapshots/{filename}"
                print(f"🖼️ Image saved from base64: {filename} -> {image_url}")
            except Exception as e:
                print(f"❌ Image save error: {e}")
        
        # Ensure alert_id is present or generate one
        alert_id = alert_data.get("alert_id")
        if not alert_id:
            alert_id = f"alert_{int(time.time() * 1000)}"
        
        # Create alert in user-grouped format with usecase
        alert_item = {
            "alert_id": str(alert_id),
            "camera_id": camera_id,
            "camera_name": camera_name,
            "usecase": _get_primary_usecase(camera),
            "type": alert_data.get("type"),
            "message": alert_data.get("message"),
            "confidence": alert_data.get("confidence", 0),
            "timestamp": datetime.utcnow().isoformat() + 'Z',  # UTC timestamp with Z suffix
            "location": camera.get("location", "Unknown Location"),
            "priority": "critical" if alert_data.get("type") in ["fall_detected", "fire_detected", "restricted_area_violation"] else "medium",
            "status": "unread",
            "read": False
        }
        
        if image_url:
            alert_item["image_url"] = image_url
            alert_item["has_image"] = True
            # 🚫 REMOVED: Do not store base64 to prevent 16MB MongoDB limit
            # Base64 images are too large and cause BSONObj size errors
        
        # Store in user-grouped alerts collection
        try:
            from mongodb_connection import get_async_collections
            
            collections = get_async_collections()
            async_user_alerts = collections.get('async_user_alerts')
            
            if async_user_alerts is None:
                print("❌ User alerts collection not initialized")
                return {"status": "error", "message": "Database error: User alerts collection not available"}
            
            # Get or create user alerts document
            user_alerts_doc = await async_user_alerts.find_one({"user_id": user_id})
            
            if user_alerts_doc:
                # Add new alert to existing document
                await async_user_alerts.update_one(
                    {"user_id": user_id},
                    {
                        "$push": {"alerts": {"$each": [alert_item], "$position": 0}},
                        "$inc": {"alert_count": 1},
                        "$set": {"last_updated": datetime.now()}
                    }
                )
            else:
                # Create new user alerts document
                new_doc = {
                    "user_id": user_id,
                    "alert_count": 1,
                    "alerts": [alert_item],
                    "last_updated": datetime.now()
                }
                await async_user_alerts.insert_one(new_doc)
            
            print(f"✅ Alert stored in user-grouped format for user {user_id} (without base64 to avoid size limit)")
            
            # Also store as notification for backward compatibility
            notification_doc = {
                "camera_id": camera_id,
                "type": alert_data.get("type"),
                "message": alert_data.get("message"),
                "confidence": alert_data.get("confidence", 0),
                "metadata": {"camera_name": camera_name},
                "priority": alert_item["priority"]
            }
            
            if image_url:
                notification_doc["image_url"] = image_url
                # 🚫 REMOVED: Base64 storage causes MongoDB size errors
            
            await mongo_db.create_notification(user_id, notification_doc)
            print(f"✅ Notification also stored for user {user_id}")
            
            # Send real-time WebSocket alert to all authorized users
            try:
                # Prepare WebSocket alert data (without base64 to reduce payload size)
                websocket_alert = {
                    "alert_id": str(alert_item["alert_id"]),
                    "type": alert_item["type"],
                    "message": alert_item["message"],
                    "camera_name": camera_name,
                    "location": alert_item["location"],
                    "confidence": alert_item["confidence"],
                    "priority": alert_item["priority"],
                    "timestamp": alert_item["timestamp"],
                    "image_url": image_url if image_url else None  # Use image_url instead of base64
                }
                
                # Send to all authorized users (main user + subusers)
                await send_alert_to_authorized_users(camera_id, websocket_alert)
            except Exception as ws_error:
                print(f"❌ WebSocket alert error: {ws_error}")
            
        except Exception as db_error:
            print(f"❌ Database storage error: {db_error}")
            return {"status": "error", "message": f"Database error: {str(db_error)}"}
        
        return {"status": "success", "message": "Alert processed and stored"}
        
    except Exception as e:
        print(f"❌ Alert callback error: {e}")
        return {"status": "error", "message": str(e)}



@router.post("/api/detection/start")
async def start_detection(request_data: dict, current_user: dict = Depends(get_current_active_user)):
    try:
        stream_id = request_data.get("camera_id")
        detection_type = request_data.get("detection_type")
        stream_url = request_data.get("stream_url")
        
        callback_url = "https://csense.airivu.in/api/alerts/detection-callback"
        
        start_url = f"{UNIFIED_DETECTION_ENDPOINT}/process-stream"
        params = {
            "http_url": stream_url,
            "callback_url": callback_url,
            "stream_id": stream_id,
            "detection_type": detection_type
        }
        
        access_token = create_access_token(data={"sub": "system"})
        response = requests.post(
            start_url, 
            params=params, 
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            active_detections[stream_id] = {
                "detection_type": detection_type,
                "started_at": datetime.now().isoformat(),
                "status": "active"
            }
            # ✅ REMOVED: Frame sending task - detection service captures frames directly from RTSP
            print(f"✅ Detection service will capture frames directly from RTSP for {stream_id}")
            return {"status": "success", "message": f"{detection_type} detection started"}
        else:
            raise HTTPException(status_code=500, detail="Failed to start detection")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/api/detection/intrusion/configure/{camera_id}")
async def configure_general_intrusion_detection(camera_id: str, request: Request, current_user: dict = Depends(get_current_active_user)):
    """Configure general intrusion detection timezone and office hours"""
    try:
        config_data = await request.json()
        user_id = str(current_user["_id"])
        
        # Check permissions
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "modify")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to modify this camera")
        
        # Save configuration to database first
        await mongo_db.save_intrusion_config(camera_id, config_data)
        
        # Configure the general intrusion detection model
        if detection_manager and 'intrusion_detection' in detection_manager.models:
            intrusion_model = detection_manager.models['intrusion_detection']
            if intrusion_model and hasattr(intrusion_model, 'configure_camera_schedule'):
                intrusion_model.configure_camera_schedule(camera_id, config_data)
        
        return {
            "success": True,
            "message": "General intrusion detection configured successfully",
            "camera_id": camera_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Configure general intrusion detection error: {e}")
        raise HTTPException(status_code=500, detail=f"Configuration failed: {str(e)}")



@router.post("/api/detection/zone-intrusion/configure/{camera_id}")
async def configure_zone_intrusion_detection(camera_id: str, request: Request, current_user: dict = Depends(get_current_active_user)):
    """Configure zone-based intrusion detection timezone and office hours"""
    try:
        config_data = await request.json()
        user_id = str(current_user["_id"])
        
        # Check permissions
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "modify")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to modify this camera")
        
        # Save configuration to database first
        await mongo_db.save_intrusion_config(camera_id, config_data)
        
        # Configure the zone-based intrusion detection model
        if detection_manager and 'zone_intrusion_detection' in detection_manager.models:
            intrusion_model = detection_manager.models['zone_intrusion_detection']
            if intrusion_model and hasattr(intrusion_model, 'configure_camera_schedule'):
                intrusion_model.configure_camera_schedule(camera_id, config_data)
        
        return {
            "success": True,
            "message": "Zone-based intrusion detection configured successfully",
            "camera_id": camera_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Configure zone intrusion detection error: {e}")
        raise HTTPException(status_code=500, detail=f"Configuration failed: {str(e)}")



@router.get("/api/detection/intrusion/config/{camera_id}")
async def get_general_intrusion_config(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get general intrusion detection configuration"""
    try:
        user_id = str(current_user["_id"])
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "view")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to view this camera")
        
        config = await mongo_db.get_intrusion_config(camera_id)
        
        if config:
            return {
                "camera_id": camera_id,
                **config
            }
        
        return {
            "camera_id": camera_id,
            "timezone": "UTC",
            "office_start_hour": 8,
            "office_end_hour": 18,
            "weekend_detection": True,
            "holiday_detection": True,
            "custom_holidays": []
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Get general intrusion config error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get configuration: {str(e)}")



@router.get("/api/detection/zone-intrusion/config/{camera_id}")
async def get_zone_intrusion_config(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get zone-based intrusion detection configuration"""
    try:
        user_id = str(current_user["_id"])
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "view")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to view this camera")
        
        config = await mongo_db.get_intrusion_config(camera_id)
        
        if config:
            return {
                "camera_id": camera_id,
                **config
            }
        
        return {
            "camera_id": camera_id,
            "timezone": "UTC",
            "office_start_hour": 8,
            "office_end_hour": 18,
            "weekend_detection": True,
            "holiday_detection": True,
            "custom_holidays": []
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Get zone intrusion config error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get configuration: {str(e)}")



@router.get("/api/detection/models")
async def get_available_detection_models():
    """Get available detection models with metadata"""
    try:
        if detection_manager is None:
            return {"error": "Detection manager not available", "models": []}
        
        available_models = detection_manager.get_available_models()
        
        # Model metadata for frontend
        model_metadata = {
            "anpr": {
                "name": "License Plate Recognition",
                "description": "Automatic number plate recognition for vehicle identification",
                "requires_setup": False
            },
            "worker_time_tracking": {
                "name": "Worker Time Tracking", 
                "description": "Track worker entry/exit times using license plate recognition",
                "requires_setup": False
            },
            "fall_detection": {
                "name": "Fall Detection",
                "description": "Monitors for human falls and accidents, critical for elderly care",
                "requires_setup": False
            },
            "fire_detection": {
                "name": "Fire & Smoke Detection",
                "description": "Detects fire and smoke in real-time for immediate emergency response",
                "requires_setup": False
            },
            "crowd_detection": {
                "name": "Crowd Detection",
                "description": "Monitors crowd density and detects overcrowding situations",
                "requires_setup": False
            },
            "restricted_area_ph": {
                "name": "Restricted Area - PH",
                "description": "Advanced restricted area detection with polygon zones",
                "requires_setup": True
            },
            "parking_analysis": {
                "name": "Parking Management",
                "description": "Monitor parking zones and detect violations with zone-based analysis",
                "requires_setup": True
            },
            "loitering_detection": {
                "name": "Loitering Detection",
                "description": "Detect people staying in areas for extended periods",
                "requires_setup": False
            },
            "intrusion_detection": {
                "name": "General Intrusion Detection (After Hours)",
                "description": "Detect any person during after-hours with timezone support - no zones required",
                "requires_setup": True
            },
            "zone_intrusion_detection": {
                "name": "Zone-Based Intrusion Detection (After Hours)",
                "description": "Detect people entering specific protected zones during after-hours with timezone support",
                "requires_setup": True
            }
        }
        
        models_with_metadata = []
        for model_id in available_models:
            metadata = model_metadata.get(model_id, {
                "name": model_id.replace("_", " ").title(),
                "description": f"{model_id.replace('_', ' ').title()} detection",
                "requires_setup": False
            })
            models_with_metadata.append({
                "id": model_id,
                **metadata
            })
        
        return {
            "models": models_with_metadata,
            "total_models": len(available_models),
            "detection_manager_status": "loaded"
        }
    except Exception as e:
        return {"error": str(e), "models": []}



@router.post("/api/detection/test-models")
async def test_detection_models():
    """Test available detection models"""
    try:
        if detection_manager is None:
            return {"error": "Detection manager not available"}
        
        available_models = detection_manager.get_available_models()
        
        return {
            "available_models": available_models,
            "enhanced_fall_detection": "fall_detection" in available_models,
            "detection_manager_status": "loaded"
        }
    except Exception as e:
        return {"error": str(e)}



@router.get("/api/detection/active")
async def get_active_detections(current_user: dict = Depends(get_current_active_user)):
    """Get active detection streams for current user - MULTIPLE DETECTIONS SUPPORT"""
    try:
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        
        # Get user's cameras with active_usecase from database
        cameras = await mongo_db.get_user_cameras(user_id)
        
        # Filter cameras based on permissions
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        cameras = await PermissionMiddleware.filter_cameras_by_permissions(cameras, user_permissions)
        
        # Build response from database active_usecase arrays
        combined_streams = {}
        
        for camera in cameras:
            camera_id = str(camera["_id"])
            active_usecase = camera.get("active_usecase", [])
            
            # Handle legacy single string values
            if isinstance(active_usecase, str):
                active_usecase = [active_usecase] if active_usecase not in ["none", ""] else []
            
            if active_usecase:
                combined_streams[camera_id] = {
                    "detection_types": active_usecase,
                    "status": "active",
                    "started_at": camera.get("detection_updated_at", datetime.now()).isoformat() if hasattr(camera.get("detection_updated_at"), 'isoformat') else datetime.now().isoformat(),
                    "user_email": user_email,
                    "camera_name": camera.get("name", "Unknown Camera")
                }
        
        # Also check detection service status for additional info
        detection_service_status = "disconnected"
        service_stats = {}
        try:
            response = requests.get(f"{UNIFIED_DETECTION_ENDPOINT}/stats", timeout=5)
            if response.status_code == 200:
                detection_service_status = "connected"
                stats_data = response.json()
                service_stats = {
                    "total_active_streams": stats_data.get("total_active_streams", 0),
                    "unique_cameras_with_detection": stats_data.get("unique_cameras_with_detection", 0)
                }
        except Exception as service_error:
            print(f"⚠️ Detection service check failed: {service_error}")
        
        return {
            "active_streams": len(combined_streams),
            "streams": combined_streams,
            "detection_service_status": detection_service_status,
            "multiple_detections_support": True,
            "service_stats": service_stats,
            "data_source": "database_active_usecase"
        }
        
    except Exception as e:
        print(f"❌ Error getting active detections: {e}")
        
        # Fallback: return local active_detections
        user_streams = {}
        user_email = current_user["email"]
        
        for camera_id, detections in active_detections.items():
            if isinstance(detections, dict):
                # Check if any detection belongs to current user
                user_detections = {}
                for detection_type, detection_info in detections.items():
                    if detection_info.get("user_email") == user_email:
                        user_detections[detection_type] = detection_info
                
                if user_detections:
                    user_streams[camera_id] = {
                        "detection_types": list(user_detections.keys()),
                        "status": "active",
                        "started_at": list(user_detections.values())[0].get("started_at"),
                        "user_email": user_email
                    }
        
        return {
            "active_streams": len(user_streams),
            "streams": user_streams,
            "detection_service_status": "disconnected",
            "multiple_detections_support": True,
            "data_source": "fallback_memory"
        }



@router.post("/api/detection/recover-all")
async def recover_all_detections(current_user: dict = Depends(get_current_active_user)):
    """Manually trigger recovery of all active detections"""
    try:
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            raise HTTPException(status_code=403, detail="Subusers cannot trigger detection recovery")
        
        print(f"🔄 Manual detection recovery triggered by {current_user['email']}")
        
        # Check detection service status first
        try:
            response = requests.get(f"{UNIFIED_DETECTION_ENDPOINT}/health", timeout=5)
            if response.status_code != 200:
                return {
                    "success": False,
                    "message": "Detection service is not healthy",
                    "service_status": "unhealthy"
                }
            
            health_data = response.json()
            if not health_data.get("models_initialized", False):
                return {
                    "success": False,
                    "message": "Detection service models not initialized",
                    "service_status": "initializing"
                }
        except Exception as health_error:
            return {
                "success": False,
                "message": f"Cannot reach detection service: {str(health_error)}",
                "service_status": "unreachable"
            }
        
        # Trigger recovery
        await check_and_restore_missing_detections()
        
        # Get updated stats
        try:
            stats_response = requests.get(f"{UNIFIED_DETECTION_ENDPOINT}/stats", timeout=5)
            if stats_response.status_code == 200:
                stats = stats_response.json()
                active_count = stats.get("total_active_streams", 0)
            else:
                active_count = len(active_detections)
        except:
            active_count = len(active_detections)
        
        return {
            "success": True,
            "message": "Detection recovery completed",
            "active_detections": active_count,
            "service_status": "healthy",
            "recovery_timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Manual recovery error: {e}")
        raise HTTPException(status_code=500, detail=f"Recovery failed: {str(e)}")



@router.post("/api/detection/service-restarted")
async def detection_service_restarted():
    """Endpoint for detection service to notify when it restarts - triggers auto-recovery"""
    try:
        print(f"🔄 Detection service restart notification received")
        
        # Trigger automatic recovery
        await restore_active_detections()
        
        return {
            "success": True,
            "message": "Detection recovery triggered",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"❌ Auto-recovery error: {e}")
        return {
            "success": False,
            "message": f"Recovery failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }



@router.get("/api/detection/service-status")
async def get_detection_service_status():
    """Check if detection service is running and accessible"""
    try:
        # Test detection service health
        health_response = requests.get(f"{UNIFIED_DETECTION_ENDPOINT}/health", timeout=5)
        
        if health_response.status_code == 200:
            return {
                "status": "healthy",
                "endpoint": UNIFIED_DETECTION_ENDPOINT,
                "response_time": "< 5s",
                "service_data": health_response.json()
            }
        else:
            return {
                "status": "unhealthy",
                "endpoint": UNIFIED_DETECTION_ENDPOINT,
                "response_time": "> 5s",
                "error": f"HTTP {health_response.status_code}"
            }
    except requests.RequestException as e:
        return {
            "status": "unreachable",
            "endpoint": UNIFIED_DETECTION_ENDPOINT,
            "error": str(e)
        }
    except Exception as e:
        return {
            "status": "error",
            "endpoint": UNIFIED_DETECTION_ENDPOINT,
            "error": str(e)
        }

# Device and Camera Management endpoints


@router.post("/api/restricted-area/set-zone")
async def set_restricted_zone(
    request: Request, 
    current_user: dict = Depends(get_current_active_user)
):
    """Set restricted zone for camera"""
    try:
        data = await request.json()
        camera_id = data.get("camera_id")
        polygon_points = data.get("polygon_points")  # normalized coordinates
        
        if not camera_id or not polygon_points:
            raise HTTPException(status_code=400, detail="Missing camera_id or polygon_points")
        
        # Verify camera ownership
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
            raise HTTPException(status_code=403, detail="Camera not found or access denied")
        
        # Set zone in detector
        try:
            from restricted_area_ph_original import restricted_area_ph_original
            restricted_area_ph_original.set_zone(camera_id, polygon_points)
        except Exception as detector_error:
            print(f"⚠️ Detector zone setting error: {detector_error}")
        
        # Save zone to database
        await mongo_db.update_camera_zone(camera_id, polygon_points)
        
        # Update camera to enable restricted area PH detection
        await mongo_db.update_camera_detection(camera_id, "restricted-area-ph", True)
        
        return {
            "status": "success",
            "message": "Restricted Area - PH zone set successfully",
            "camera_id": camera_id
        }
    except Exception as e:
        print(f"❌ Set zone error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/api/restricted-area-ph/stream/{camera_id}")
async def get_restricted_area_ph_stream(
    camera_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Get camera stream for restricted area PH zone selection"""
    try:
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
            raise HTTPException(status_code=403, detail="Camera not found or access denied")
        
        return {
            "camera_id": camera_id,
            "rtsp_url": camera.get("rtsp_url"),
            "name": camera.get("name"),
            "stream_url": f"/api/cameras/{camera_id}/live-stream",
            "detection_type": "restricted-area-ph"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/api/restricted-area-ph/set-zone")
async def set_restricted_area_ph_zone(
    request: Request, 
    current_user: dict = Depends(get_current_active_user)
):
    """Set restricted area PH zone for camera"""
    try:
        data = await request.json()
        camera_id = data.get("camera_id")
        polygon_points = data.get("polygon_points")  # normalized coordinates
        
        if not camera_id or not polygon_points:
            raise HTTPException(status_code=400, detail="Missing camera_id or polygon_points")
        
        # Verify camera ownership
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
            raise HTTPException(status_code=403, detail="Camera not found or access denied")
        
        # Set zone in detector and save to file for detection service
        try:
            # Write zone to file for detection service
            import json
            zone_file = f"zones_{camera_id}.json"
            zone_data = {"polygon_norm": polygon_points}
            
            with open(zone_file, 'w') as f:
                json.dump(zone_data, f, indent=2)
            print(f"✅ Zone file created: {zone_file} with {len(polygon_points)} points")
            
            # Also set in standalone detector
            try:
                import restricted_area_standalone
                restricted_area_standalone.set_camera_zone(camera_id, polygon_points)
                print(f"✅ Zone set in standalone detector for {camera_id}")
            except Exception as e:
                print(f"⚠️ Standalone zone set error: {e}")
                
        except Exception as detector_error:
            print(f"⚠️ Zone setting error: {detector_error}")
        
        # Save zone to database
        await mongo_db.update_camera_zone(camera_id, polygon_points)
        
        # Update camera to enable restricted area PH detection
        await mongo_db.update_camera_detection(camera_id, "restricted-area-ph", True)
        
        return {
            "status": "success",
            "message": "Restricted Area - PH zone set successfully",
            "camera_id": camera_id,
            "zone_points": len(polygon_points),
            "polygon_points": polygon_points,
            "zone_file": f"zones_{camera_id}.json"
        }
    except Exception as e:
        print(f"❌ Set Restricted Area PH zone error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

