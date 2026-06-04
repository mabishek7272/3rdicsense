import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, HTTPException, Depends, Request, WebSocket
from bson import ObjectId
from datetime import datetime

from mongodb_database import MongoDatabase
from mongodb_auth import get_current_active_user

router = APIRouter(tags=["edge"])
mongo_db = MongoDatabase()

@router.post("/api/edge/resync-cameras/{device_id}")
async def resync_edge_cameras(device_id: str):
    """Force resync all cameras for a device"""
    try:
        # This would trigger the edge device to resync all its cameras
        # For now, just return success - the actual implementation would
        # send a WebSocket message to the edge device
        return {
            "device_id": device_id,
            "message": "Resync request sent to edge device",
            "status": "success"
        }
    except Exception as e:
        return {"error": str(e)}



@router.post("/api/edge/test-sync")
async def test_edge_sync():
    """Test endpoint to manually trigger camera sync"""
    try:
        # Test data
        test_data = {
            "device_id": "test-device-123",
            "camera": {
                "name": "Test Camera",
                "id": "test-cam-456",
                "rtsp_url": "rtsp://test:test@192.168.1.100:554/stream",
                "location": "Test Location",
                "status": "active",
                "active": True,
                "detection_type": "general"
            }
        }
        
        from edge_device_management import edge_device_manager
        result = await edge_device_manager.sync_device_camera(
            test_data["device_id"], 
            test_data["camera"]
        )
        
        return {
            "test_data": test_data,
            "sync_result": result,
            "camera_id_extracted": result.get("camera_id"),
            "status": "success" if result.get("camera_id") else "failed"
        }
        
    except Exception as e:
        return {"error": str(e)}





@router.post("/api/edge/sync-camera")
async def sync_edge_camera(request: Request):
    """Sync camera from edge device to cloud"""
    try:
        data = await request.json()
        device_id = data.get('device_id')
        camera_data = data.get('camera')
        
        print(f"🔍 DEBUG: Syncing camera from device {device_id}")
        print(f"🔍 DEBUG: Camera data: {camera_data}")
        
        if not device_id or not camera_data:
            raise HTTPException(status_code=400, detail="device_id and camera data required")
        
        # Use edge device manager to sync camera
        from edge_device_management import edge_device_manager
        result = await edge_device_manager.sync_device_camera(device_id, camera_data)
        
        print(f"🔍 DEBUG: Sync result: {result}")
        
        # Return camera_id at top level - this is the key fix
        if result.get("status") == "success":
            camera_id = result.get("camera_id")
            print(f"🔍 DEBUG: Extracted camera_id: {camera_id}")
            
            return {
                "success": True,
                "camera_id": camera_id,  # This should not be null anymore
                "message": result.get("message", "Camera synced successfully")
            }
        else:
            return {
                "success": False,
                "camera_id": None,
                "message": result.get("message", "Failed to sync camera")
            }
        
    except Exception as e:
        print(f"❌ Edge camera sync error: {e}")
        return {
            "success": False,
            "camera_id": None,
            "message": f"Failed to sync camera: {str(e)}"
        }



@router.post("/api/edge/sync-cameras-bulk")
async def sync_edge_cameras_bulk(request: Request):
    """Sync multiple cameras from edge device to cloud"""
    try:
        data = await request.json()
        device_id = data.get('device_id')
        cameras_list = data.get('cameras', [])
        
        if not device_id or not cameras_list:
            raise HTTPException(status_code=400, detail="device_id and cameras list required")
        
        # Use edge device manager to sync each camera
        from edge_device_management import edge_device_manager
        results = []
        
        for camera_data in cameras_list:
            result = await edge_device_manager.sync_device_camera(device_id, camera_data)
            results.append({
                "camera_name": camera_data.get('name', 'Unknown'),
                "edge_camera_id": camera_data.get('id'),
                "cloud_camera_id": result.get('camera_id'),
                "result": result
            })
        
        success_count = len([r for r in results if r["result"].get("status") == "success"])
        
        return {
            "status": "success" if success_count > 0 else "error",
            "device_id": device_id,
            "total_cameras": len(cameras_list),
            "successful_syncs": success_count,
            "results": results
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to sync cameras")



@router.get("/api/edge/debug/cameras/{device_id}")
async def debug_edge_cameras(device_id: str):
    """Debug endpoint to check edge device cameras in database"""
    try:
        from mongodb_connection import async_db
        
        # Get all cameras for this device
        cameras_cursor = async_db.cameras.find({"device_id": device_id})
        cameras = []
        
        async for camera in cameras_cursor:
            cameras.append({
                "_id": str(camera["_id"]),
                "name": camera.get("name"),
                "edge_camera_id": camera.get("edge_camera_id"),
                "device_id": camera.get("device_id"),
                "source": camera.get("source"),
                "created_at": camera.get("created_at").isoformat() if camera.get("created_at") else None
            })
        
        return {
            "device_id": device_id,
            "total_cameras": len(cameras),
            "cameras": cameras
        }
        
    except Exception as e:
        return {"error": str(e)}



@router.post("/api/edge/fix-camera-ids/{device_id}")
async def fix_edge_camera_ids(device_id: str):
    """Fix missing edge_camera_id for existing cameras"""
    try:
        from mongodb_connection import async_db
        
        # Get cameras with missing edge_camera_id
        cameras_cursor = async_db.cameras.find({
            "device_id": device_id,
            "source": "edge_device",
            "$or": [
                {"edge_camera_id": None},
                {"edge_camera_id": {"$exists": False}}
            ]
        })
        
        fixed_count = 0
        async for camera in cameras_cursor:
            camera_name = camera.get("name", "")
            
            # Try to extract edge camera ID from camera name (like "1701", "401", etc.)
            if camera_name.isdigit():
                edge_camera_id = f"cam_{camera_name}_{device_id.replace(':', '')}"
            else:
                # Generate a unique edge camera ID
                edge_camera_id = f"cam_{str(camera['_id'])}_{device_id.replace(':', '')}"
            
            # Update the camera
            await async_db.cameras.update_one(
                {"_id": camera["_id"]},
                {"$set": {"edge_camera_id": edge_camera_id}}
            )
            
            print(f"🔧 Fixed camera {camera_name}: edge_camera_id = {edge_camera_id}")
            fixed_count += 1
        
        return {
            "device_id": device_id,
            "fixed_cameras": fixed_count,
            "message": f"Fixed {fixed_count} cameras with missing edge_camera_id"
        }
        
    except Exception as e:
        return {"error": str(e)}





@router.post("/api/edge/register")
async def register_edge_device(request: Request):
    """Register edge device with token - creates pending approval request"""
    try:
        data = await request.json()
        device_id = data.get("device_id")
        token = data.get("token")
        
        if not device_id or not token:
            raise HTTPException(status_code=400, detail="Device ID and token required")
        
        # Verify token
        token_data = await mongo_db.verify_device_token(token)
        if not token_data:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        
        # Mark token as used
        await mongo_db.mark_token_used(token)
        
        # Create pending device registration (requires admin approval)
        from edge_device_management import edge_device_manager
        device_request_data = {
            "device_id": device_id,
            "org_id": str(token_data.get("org_id", "1")),
            "admin_email": token_data.get("admin_email", ""),
            "device_info": {
                "name": token_data.get("device_name", "Edge Device"),
                "location": token_data.get("location", ""),
                "mac_address": device_id,
                "ip_address": "unknown",
                "hostname": "edge-device"
            }
        }
        
        result = await edge_device_manager.register_device_request(device_request_data)
        
        print(f"✅ Device registration request created: {device_id} for org_id: {token_data.get('org_id', '1')}")
        return {
            "status": "success",
            "message": "Edge device registration submitted. Waiting for admin approval.",
            "device_id": device_id,
            "device_name": token_data.get("device_name", "Edge Device")
        }
        
    except Exception as e:
        print(f"❌ Register edge device error: {e}")
        raise HTTPException(status_code=500, detail="Failed to register edge device")



@router.get("/api/edge/status/{device_id}")
async def get_edge_device_status(device_id: str):
    """Get edge device approval status with authentication credentials"""
    try:
        from edge_device_management import edge_device_manager
        status_result = await edge_device_manager.get_device_status(device_id)
        
        # If device is approved, ensure we return the authentication credentials
        if status_result.get("status") == "APPROVED":
            # Get the device from approved_devices collection to get credentials
            from mongodb_connection import async_db
            approved_device = await async_db.approved_devices.find_one({"device_id": device_id})
            
            if approved_device:
                # Return complete authentication information
                return {
                    "status": "APPROVED",
                    "device_id": device_id,
                    "device_token": approved_device.get("agent_token"),
                    "user_id": approved_device.get("user_id"),
                    "org_id": approved_device.get("org_id"),
                    "device_info": approved_device.get("device_info", {}),
                    "approved_at": approved_device.get("approved_at"),
                    "message": "Device approved and ready for authentication"
                }
        
        return status_result
        
    except Exception as e:
        print(f"❌ Get device status error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/api/edge/devices/pending")
async def get_pending_edge_devices(current_user: dict = Depends(get_current_active_user)):
    """Get pending edge device registrations for admin approval"""
    try:
        from edge_device_management import edge_device_manager
        user_id = str(current_user["_id"])
        # Use the user's actual org_id from their profile
        user_org_id = current_user.get("organization_id") or current_user.get("org_id") or user_id
        print(f"🔍 Looking for pending devices with org_id: {user_org_id} for user: {user_id}")
        pending_devices = await edge_device_manager.get_pending_devices(user_org_id)
        return {"devices": pending_devices}
        
    except Exception as e:
        print(f"❌ Get pending devices error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/api/edge/devices")
async def get_edge_devices(current_user: dict = Depends(get_current_active_user)):
    """Get approved edge devices for admin"""
    try:
        from edge_device_management import edge_device_manager
        user_id = str(current_user["_id"])
        # Use the user's actual org_id from their profile
        user_org_id = current_user.get("organization_id") or current_user.get("org_id") or user_id
        print(f"🔍 Looking for approved devices with org_id: {user_org_id} for user: {user_id}")
        approved_devices = await edge_device_manager.get_approved_devices(user_org_id)
        print(f"📊 Found {len(approved_devices)} approved devices: {[d.get('device_id') for d in approved_devices]}")
        
        # Debug: Check database directly for the known device
        from mongodb_connection import async_db
        direct_device_check = await async_db.approved_devices.find_one({"device_id": "ca:2a:ab:ad:b4:d2"})
        print(f"🔍 Direct DB check for ca:2a:ab:ad:b4:d2: {direct_device_check is not None}")
        if direct_device_check:
            print(f"   org_id: {direct_device_check.get('org_id')}, status: {direct_device_check.get('status')}")
        
        # Get device status from edge_device_state collection
        for device in approved_devices:
            device_id = device.get("device_id")
            print(f"🔍 Checking status for device: {device_id}")
            if device_id:
                device_state = await async_db.edge_device_state.find_one({"device_id": device_id})
                print(f"📊 Device state for {device_id}: {device_state}")
                if device_state:
                    status = device_state.get("status", "OFFLINE")
                    websocket_connected = device_state.get("websocket_connected", False)
                    last_heartbeat = device_state.get("last_heartbeat")
                    
                    # Normalize status to lowercase for frontend compatibility
                    device["status"] = status.lower() if status else "offline"
                    device["last_heartbeat"] = last_heartbeat
                    device["websocket_connected"] = websocket_connected
                    device["is_online"] = status == "ONLINE" and websocket_connected
                    
                    print(f"✅ Device {device_id} status: {status} -> {device['status']}, WebSocket: {websocket_connected}, Online: {device['is_online']}")
                else:
                    print(f"❌ No device state found for {device_id}")
                    device["status"] = "offline"
                    device["websocket_connected"] = False
                    device["is_online"] = False
        
        return {"devices": approved_devices}
        
    except Exception as e:
        print(f"❌ Get edge devices error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/api/edge/devices/{device_id}/approve")
async def approve_edge_device(device_id: str, current_user: dict = Depends(get_current_active_user)):
    """Approve pending edge device"""
    try:
        from edge_device_management import edge_device_manager
        user_id = str(current_user["_id"])
        # Use the user's actual org_id from their profile
        user_org_id = current_user.get("organization_id") or current_user.get("org_id") or user_id
        result = await edge_device_manager.approve_device(device_id, user_org_id)
        return result
        
    except Exception as e:
        print(f"❌ Approve device error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/api/edge/devices/{device_id}/reject")
async def reject_edge_device(device_id: str, request: Request, current_user: dict = Depends(get_current_active_user)):
    """Reject pending edge device"""
    try:
        from edge_device_management import edge_device_manager
        data = await request.json()
        reason = data.get("reason", "")
        user_id = str(current_user["_id"])
        # Use the user's actual org_id from their profile
        user_org_id = current_user.get("organization_id") or current_user.get("org_id") or user_id
        result = await edge_device_manager.reject_device(device_id, user_org_id, reason)
        return result
        
    except Exception as e:
        print(f"❌ Reject device error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/api/edge/heartbeat")
async def device_heartbeat(request: Request):
    """Keep device online status updated"""
    try:
        data = await request.json()
        device_id = data.get('device_id')
        local_ip = data.get('local_ip')
        active_cameras = data.get('active_cameras', 0)
        system_stats = data.get('system_stats', {})
        
        if not device_id:
            raise HTTPException(status_code=400, detail="device_id required")
        
        from edge_device_management import edge_device_manager
        await edge_device_manager.update_device_status(
            device_id=device_id,
            status='online',
            system_stats=system_stats,
            local_ip=local_ip,
            active_cameras=active_cameras
        )
        
        return {"success": True, "timestamp": datetime.now().isoformat()}
        
    except Exception as e:
        print(f"❌ Heartbeat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))






@router.post("/api/edge/alerts/push")
async def push_edge_alert(request: Request):
    """Receive alert from edge device"""
    try:
        from edge_device_management import edge_device_manager
        alert_data = await request.json()
        device_id = alert_data.get("device_id")
        
        if not device_id:
            raise HTTPException(status_code=400, detail="device_id required")
        
        result = await edge_device_manager.process_device_alert(device_id, alert_data)
        return result
        
    except Exception as e:
        print(f"❌ Push alert error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/api/edge/sync/config")
async def get_edge_config(device_id: str = None):
    """Get configuration for edge device"""
    try:
        if not device_id:
            raise HTTPException(status_code=400, detail="device_id required")
        
        from mongodb_connection import async_db
        config = await async_db.edge_configurations.find_one({"device_id": device_id})
        
        if not config:
            # Return default config
            return {
                "device_id": device_id,
                "detection_settings": {
                    "confidence_threshold": 0.5,
                    "supported_types": ["fire-detection", "fall-detection", "intrusion-detection", "theft-detection", "enhanced-loitering"]
                },
                "camera_streams": [],
                "connection_settings": {
                    "heartbeat_interval": 30,
                    "max_alert_queue": 100
                }
            }
        
        return config
        
    except Exception as e:
        print(f"❌ Get edge config error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Edge Device Routing Endpoints


@router.get("/api/edge/cameras")
async def get_edge_cameras(current_user: dict = Depends(get_current_active_user)):
    """Get cameras from edge devices"""
    try:
        user_id = str(current_user["_id"])
        # For now, return empty list - edge cameras will be implemented later
        return {"cameras": [], "total": 0}
        
    except Exception as e:
        print(f"❌ Get edge cameras error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Duplicate endpoint removed - already defined above



@router.post("/api/edge/detection/start")
async def start_edge_detection(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """Start detection on edge device"""
    try:
        data = await request.json()
        user_id = str(current_user["_id"])
        camera_id = data.get("camera_id")
        detection_type = data.get("detection_type")
        
        if not camera_id or not detection_type:
            raise HTTPException(status_code=400, detail="camera_id and detection_type required")
        
        result = await edge_proxy_handler.start_detection_on_device(
            user_id, camera_id, detection_type
        )
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Start edge detection error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/api/edge/detection/stop")
async def stop_edge_detection(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """Stop detection on edge device"""
    try:
        data = await request.json()
        user_id = str(current_user["_id"])
        camera_id = data.get("camera_id")
        detection_type = data.get("detection_type")
        
        if not camera_id or not detection_type:
            raise HTTPException(status_code=400, detail="camera_id and detection_type required")
        
        result = await edge_proxy_handler.stop_detection_on_device(
            user_id, camera_id, detection_type
        )
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Stop edge detection error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/api/edge/camera/{camera_id}/stream")
async def get_edge_camera_stream(
    camera_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Get camera stream URL from edge device"""
    try:
        user_id = str(current_user["_id"])
        result = await edge_proxy_handler.get_camera_stream_url(user_id, camera_id)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Get edge camera stream error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============ FCM TOKEN MANAGEMENT ENDPOINTS ============

