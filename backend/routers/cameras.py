import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, HTTPException, Depends, Request
from bson import ObjectId
from datetime import datetime
import jwt
from jose import JWTError
import time
import requests
import json

from mongodb_database import MongoDatabase
from mongodb_auth import create_access_token, get_current_active_user, SECRET_KEY, ALGORITHM
from permission_middleware import PermissionMiddleware
from services.shared import (
    active_detections,
    _get_primary_usecase,
    mask_rtsp_password,
    notify_edge_device_camera_deletion,
)
from services.detection_service import (
    stop_camera_stream_logic,
    start_individual_detection,
    stop_individual_detection,
    request_edge_stream,
    edge_websockets,
    is_edge_device_connected,
    wait_for_edge_device_reconnection,
)

# Legacy email-based camera storage helpers
try:
    from email_camera_storage import store_user_camera, get_user_cameras
except ImportError:
    def store_user_camera(*args, **kwargs): pass
    def get_user_cameras(email): return []


router = APIRouter(tags=["cameras"])
mongo_db = MongoDatabase()

# Internal state for HTTP streams
active_http_streams = {}

def update_camera_status_safe(camera_id: str, status: bool, reason: str = "unknown"):
    """Helper to update camera status asynchronously in a way that handles sync contexts"""
    try:
        import asyncio
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.create_task(mongo_db.update_camera_status(camera_id, status))
        else:
            # Fallback if no loop is running
            pass
    except Exception as e:
        print(f"⚠️ Failed to update camera status ({reason}): {e}")

@router.post("/api/cameras/{camera_id}/stop-stream")
async def stop_camera_stream_simple(camera_id: str, request: Request, current_user: dict = Depends(get_current_active_user)):
    """Simple endpoint to stop camera streaming using centralized logic"""
    try:
        print(f"🛑 Stopping stream for camera: {camera_id}")
        
        # Call centralized logic
        success = await stop_camera_stream_logic(
            camera_id=camera_id, 
            mongo_db=mongo_db, 
            app_state=request.app.state
        )
        
        if success:
            return {"status": "success", "message": "Stream stopped"}
        else:
            return {"status": "error", "message": "Failed to stop stream"}
        
    except Exception as e:
        print(f"❌ Error stopping stream: {e}")
        # Only update to offline if it's an actual stream error, not user stop
        try:
            await mongo_db.update_camera_status(camera_id, False)
            print(f"✅ Camera {camera_id} status updated to offline (stream error)")
        except Exception as status_error:
            print(f"⚠️ Camera status update error: {status_error}")
        return {"status": "error", "message": str(e)}

async def get_current_user_from_token(token: str):
    """Get current user from JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            return None
        user = await mongo_db.get_user_by_email(email)
        return user
    except JWTError:
        return None



@router.get("/api/cameras/{camera_id}/detection-status")
async def get_camera_detection_status(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get current detection status for a specific camera"""
    try:
        user_id = str(current_user["_id"])
        
        # Check permissions
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "view")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to view this camera")
        
        # Get camera from database
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")
        
        # Get current detection status from database
        assigned_usecase = camera.get("assigned_usecase", [])
        active_usecase = camera.get("active_usecase", [])
        
        # Handle legacy single string values
        if isinstance(assigned_usecase, str):
            assigned_usecase = [assigned_usecase] if assigned_usecase not in ["none", ""] else []
        if isinstance(active_usecase, str):
            active_usecase = [active_usecase] if active_usecase not in ["none", ""] else []
        
        return {
            "camera_id": camera_id,
            "camera_name": camera.get("name", "Unknown Camera"),
            "assigned_usecase": assigned_usecase,
            "active_usecase": active_usecase,
            "detection_active": len(active_usecase) > 0,
            "detection_updated_at": camera.get("detection_updated_at").isoformat() if camera.get("detection_updated_at") and hasattr(camera.get("detection_updated_at"), 'isoformat') else None,
            "status": "active" if len(active_usecase) > 0 else "inactive"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Get detection status error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get detection status")



@router.get("/api/cameras/status")
async def get_cameras_status(current_user: dict = Depends(get_current_active_user)):
    """Get camera status overview for dashboard"""
    try:
        user_id = str(current_user["_id"])
        
        # Get user permissions
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        # Get cameras based on permissions
        if user_permissions.get("is_subuser"):
            organization_id = user_permissions.get("organizationId")
            if organization_id:
                cameras = await mongo_db.get_user_cameras(organization_id)
            else:
                cameras = []
        else:
            cameras = await mongo_db.get_user_cameras(user_id)
        
        # Filter cameras based on permissions
        cameras = await PermissionMiddleware.filter_cameras_by_permissions(cameras, user_permissions)
        
        # Calculate stats
        total = len(cameras)
        online = len([c for c in cameras if c.get("is_online", False)])
        offline = total - online
        
        # Format cameras for frontend
        formatted_cameras = []
        for camera in cameras:
            # Handle active_usecase array
            active_usecase = camera.get("active_usecase", [])
            if isinstance(active_usecase, str):
                active_usecase = [active_usecase] if active_usecase not in ["none", ""] else []
            
            # Get primary usecase
            assigned_usecase = active_usecase[0] if active_usecase else camera.get("assigned_usecase", "none")
            if isinstance(assigned_usecase, list):
                assigned_usecase = assigned_usecase[0] if assigned_usecase else "none"
            
            formatted_cameras.append({
                "id": str(camera["_id"]),
                "name": camera.get("name", "Unknown Camera"),
                "location": camera.get("location", ""),
                "is_online": camera.get("is_online", False),
                "assigned_usecase": assigned_usecase,
                "detection_active": len(active_usecase) > 0,
                "rtsp_url": camera.get("rtsp_url", "")
            })
        
        return {
            "cameras": formatted_cameras,
            "total": total,
            "online": online,
            "offline": offline
        }
        
    except Exception as e:
        print(f"❌ Get camera status error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get camera status")



@router.get("/api/cameras")
async def get_user_cameras_endpoint(current_user: dict = Depends(get_current_active_user)):
    """Get all cameras for current user with streaming support and detection status"""
    try:
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        print(f"📥 Getting cameras for user: {user_email} (ID: {user_id})")
        
        # Get user permissions
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        # Check if user has camera view permission
        camera_perms = user_permissions.get("permissions", {}).get("cameras", {})
        can_view = camera_perms.get("canView", True)  # Default to True
        
        if user_permissions.get("is_subuser") and not can_view:
            return {"cameras": [], "total": 0, "message": "No camera view permission"}
        
        # Get cameras - for subusers, get parent's cameras first
        if user_permissions.get("is_subuser"):
            # Get parent user's cameras using organizationId from permissions
            organization_id = user_permissions.get("organizationId")
            if organization_id:
                cameras = await mongo_db.get_user_cameras(organization_id)
            else:
                # Fallback to old method
                from mongodb_connection import async_db
                subuser = await async_db.users.find_one({"_id": ObjectId(user_id), "accountType": "child"})
                if subuser and subuser.get("parentUserId"):
                    parent_user_id = subuser["parentUserId"]
                    cameras = await mongo_db.get_user_cameras(parent_user_id)
                else:
                    cameras = []
        else:
            cameras = await mongo_db.get_user_cameras(user_id)
        
        # If no cameras found through organization, try direct query with allowed IDs
        if len(cameras) == 0 and user_permissions.get('is_subuser') and user_permissions.get('allowedCameraIds'):
            # Try direct query with allowed camera IDs
            from mongodb_connection import async_db
            allowed_obj_ids = []
            for cam_id in user_permissions.get('allowedCameraIds', []):
                try:
                    allowed_obj_ids.append(ObjectId(cam_id))
                except:
                    continue
            
            if allowed_obj_ids:
                direct_cameras_cursor = async_db.cameras.find({"_id": {"$in": allowed_obj_ids}})
                direct_cameras = await direct_cameras_cursor.to_list(length=None)
                
                if direct_cameras:
                    cameras = direct_cameras
        
        # CRITICAL: Filter cameras based on permissions
        cameras = await PermissionMiddleware.filter_cameras_by_permissions(cameras, user_permissions)
        
        # Convert MongoDB ObjectId to string for JSON serialization
        serialized_cameras = []
        for camera in cameras:
            serialized_camera = {}
            for key, value in camera.items():
                if isinstance(value, ObjectId):
                    serialized_camera[key] = str(value)
                elif hasattr(value, 'isoformat'):  # datetime objects
                    serialized_camera[key] = value.isoformat()
                else:
                    serialized_camera[key] = value
            
            # Add id field for frontend compatibility
            if "_id" in serialized_camera:
                serialized_camera["id"] = serialized_camera["_id"]
            
            # Add masked RTSP URL for frontend display
            if "rtsp_url" in serialized_camera:
                serialized_camera["rtsp_url_display"] = mask_rtsp_password(serialized_camera["rtsp_url"])
            
            # Add missing fields for frontend compatibility
            if "ddns_url" in serialized_camera and not serialized_camera.get("ip_address"):
                serialized_camera["ip_address"] = serialized_camera["ddns_url"]
            if not serialized_camera.get("brand"):
                serialized_camera["brand"] = "Generic"
            if not serialized_camera.get("model"):
                serialized_camera["model"] = "Camera"
            
            # Ensure active_usecase is properly formatted for frontend
            active_usecase = serialized_camera.get("active_usecase", [])
            if isinstance(active_usecase, str):
                active_usecase = [active_usecase] if active_usecase not in ["none", ""] else []
            serialized_camera["active_usecase"] = active_usecase
            
            # Ensure assigned_usecase is properly formatted for frontend
            assigned_usecase = serialized_camera.get("assigned_usecase", [])
            if isinstance(assigned_usecase, str):
                assigned_usecase = [assigned_usecase] if assigned_usecase not in ["none", ""] else []
            serialized_camera["assigned_usecase"] = assigned_usecase
            
            serialized_cameras.append(serialized_camera)
        return {
            "cameras": serialized_cameras,
            "total": len(serialized_cameras)
        }
        
    except Exception as e:
        print(f"❌ Get cameras error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve cameras")



@router.delete("/api/cameras/{camera_id}")
async def delete_camera(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    try:
        user_id = str(current_user["_id"])
        
        # Get camera to verify ownership
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")
        
        # Verify user has permission to delete
        is_owner = str(camera.get("user_id")) == user_id
        is_admin = current_user.get("role") in ["admin", "super_admin"] or current_user.get("accountType") in ["admin", "super_admin"]
        
        if not is_owner and not is_admin:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Delete from MongoDB
        await mongo_db.delete_camera(camera_id)
        
        # Notify edge device if camera is from edge device
        device_id = camera.get("device_id")
        edge_camera_id = camera.get("edge_camera_id") or camera.get("id")
        
        if device_id and edge_camera_id:
            # Send deletion notification to edge device
            await notify_edge_device_camera_deletion(device_id, edge_camera_id)
        
        return {"success": True, "message": "Camera deleted successfully"}
        
    except Exception as e:
        print(f"❌ Delete camera error: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete camera")


@router.put("/api/cameras/{camera_id}")
async def update_camera(camera_id: str, request: Request, current_user: dict = Depends(get_current_active_user)):
    try:
        user_id = str(current_user["_id"])
        data = await request.json()
        
        # Get camera
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")
            
        # Check permissions
        is_owner = str(camera.get("user_id")) == user_id
        is_admin = current_user.get("role") in ["admin", "super_admin"] or current_user.get("accountType") in ["admin", "super_admin"]
        
        if not is_owner and not is_admin:
            from permission_middleware import PermissionMiddleware
            has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "modify")
            if not has_permission:
                raise HTTPException(status_code=403, detail="Access denied")
                
        # Build update query
        update_data = {}
        if "name" in data and data["name"]:
            update_data["name"] = data["name"]
        if "location" in data and data["location"]:
            update_data["location"] = data["location"]
        if "rtsp_url" in data and data["rtsp_url"]:
            new_rtsp_url = data["rtsp_url"].strip()
            if not new_rtsp_url.startswith("rtsp://"):
                raise HTTPException(status_code=400, detail="RTSP URL must start with rtsp://")
            update_data["rtsp_url"] = new_rtsp_url
            
            # Encrypt the new RTSP URL
            from encryption_utils import encrypt_rtsp_url
            encrypted_url = encrypt_rtsp_url(new_rtsp_url)
            update_data["rtsp_url_encrypted"] = encrypted_url
            
        if not update_data:
            return {"success": True, "message": "No changes provided"}
            
        update_data["updated_at"] = datetime.now()
        
        # Update in database
        from mongodb_connection import async_cameras
        await async_cameras.update_one(
            {"_id": ObjectId(camera_id)},
            {"$set": update_data}
        )
        
        # Test connection if RTSP URL changed
        if "rtsp_url" in update_data:
            connection_test_passed = False
            try:
                import cv2
                cap = cv2.VideoCapture(update_data["rtsp_url"])
                if cap.isOpened():
                    connection_test_passed = True
                cap.release()
            except Exception as e:
                print(f"⚠️ RTSP connection test error: {e}")
            
            # Update camera online status
            await mongo_db.update_camera_status(camera_id, connection_test_passed)
            
        return {"success": True, "message": "Camera updated successfully"}
        
    except Exception as e:
        print(f"❌ Update camera error: {e}")
        raise HTTPException(status_code=500, detail=str(e))




@router.get("/api/cameras/{camera_id}/test-connection")
async def test_camera_connection(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Test camera RTSP connection without streaming"""
    try:
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")
        
        rtsp_url = camera.get('rtsp_url')
        if not rtsp_url or rtsp_url == "None" or rtsp_url.strip() == "":
            return {
                "camera_id": camera_id,
                "status": "error",
                "message": "No RTSP URL configured",
                "rtsp_url": rtsp_url
            }
        
        # Test connection with OpenCV
        import cv2
        try:
            cap = cv2.VideoCapture(rtsp_url)
            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                if ret and frame is not None:
                    # Update camera status to online on successful test
                    await mongo_db.update_camera_status(camera_id, True)
                    return {
                        "camera_id": camera_id,
                        "status": "success",
                        "message": "Camera connection successful",
                        "frame_size": f"{frame.shape[1]}x{frame.shape[0]}"
                    }
                else:
                    # Update camera status to offline if no frames
                    await mongo_db.update_camera_status(camera_id, False)
                    return {
                        "camera_id": camera_id,
                        "status": "error",
                        "message": "Connected but no frames received"
                    }
            else:
                # Update camera status to offline if can't open stream
                await mongo_db.update_camera_status(camera_id, False)
                return {
                    "camera_id": camera_id,
                    "status": "error",
                    "message": "Failed to open RTSP stream"
                }
        except Exception as cv_error:
            # Update camera status to offline on error
            await mongo_db.update_camera_status(camera_id, False)
            return {
                "camera_id": camera_id,
                "status": "error",
                "message": f"OpenCV error: {str(cv_error)}"
            }
            
    except Exception as e:
        return {
            "camera_id": camera_id,
            "status": "error",
            "message": f"Test failed: {str(e)}"
        }


@router.get("/api/cameras/{camera_id}/stream")
async def get_camera_stream(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get camera stream URL with validation and permission checks."""
    try:
        # Get the camera from the database
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")

        # Get the RTSP URL from the camera document
        rtsp_url = camera.get('rtsp_url')
        if not rtsp_url:
            raise HTTPException(status_code=404, detail="RTSP URL not configured for this camera")

        return {
            "camera_id": camera_id,
            "rtsp_url": rtsp_url,
            "name": camera.get('name'),
            "device_name": camera.get('device_name'),
            "status": "online",
            "stream_accessible": True,
            "http_stream_url": f"https://csense.airivu.in/api/cameras/{camera_id}/live-stream",
            "mjpeg_url": f"https://csense.airivu.in/api/cameras/{camera_id}/live-stream"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Get camera stream error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get camera stream")

# Edge device helper functions moved to services/detection_service.py



@router.post("/api/cameras/{camera_id}/request-stream")
async def request_camera_stream(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Request live stream from edge camera via WebSocket with reconnection wait"""
    try:
        from mongodb_connection import async_db
        from bson import ObjectId
        
        # Find camera
        camera = await async_db.cameras.find_one({"_id": ObjectId(camera_id)})
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")
        
        device_id = camera.get('device_id')
        if not device_id:
            raise HTTPException(status_code=404, detail="Camera not from edge device")
        
        edge_camera_id = camera.get('edge_camera_id')
        if not edge_camera_id:
            raise HTTPException(status_code=404, detail="Edge camera ID not found")
        
        # Check if device is connected, wait for reconnection if needed
        if not is_edge_device_connected(device_id):
            print(f"⏳ Edge device {device_id} offline, waiting for reconnection...")
            reconnected = await wait_for_edge_device_reconnection(device_id, timeout=30)
            
            if not reconnected:
                return {
                    "success": False,
                    "message": "Edge device offline, waiting for next heartbeat",
                    "status": "waiting_reconnection",
                    "device_id": device_id
                }
        
        # Send stream request to edge device
        success = await request_edge_stream(device_id, camera_id, edge_camera_id)
        
        if success:
            return {
                "success": True,
                "message": "Stream requested from edge device",
                "device_id": device_id,
                "camera_id": edge_camera_id
            }
        else:
            return {
                "success": False,
                "message": "Failed to request stream, device may be reconnecting",
                "status": "retry_later"
            }
            
    except Exception as e:
        print(f"❌ Request stream error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/api/cameras/{camera_id}/live-stream")
async def get_camera_live_stream(camera_id: str, request: Request, token: str = None):
    """HTTP live stream endpoint - uses existing edge WebSocket connection"""
    print(f"🎥 Live stream request for camera {camera_id}")
    try:
        from fastapi.responses import StreamingResponse
        import cv2
        import asyncio
        import queue
        import threading
        import numpy as np
        
        # Authentication: Support both Bearer token and query parameter token
        auth_token = None
        if token:
            # Token from query parameter (WebView compatibility)
            auth_token = token
        else:
            # Token from Authorization header
            auth_header = request.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                auth_token = auth_header.split(" ")[1]
        
        if not auth_token:
            print(f"❌ Live stream HTTP error: Authentication required")
            raise HTTPException(status_code=401, detail="Authentication required")
        
        # Validate token and get user
        try:
            user = await get_current_user_from_token(auth_token)
            if not user:
                print(f"❌ Stream auth: Invalid token provided")
                raise HTTPException(status_code=401, detail="Invalid token")
            print(f"✅ Stream auth successful for user: {user.get('email', 'unknown')}")
        except HTTPException:
            raise
        except Exception as e:
            print(f"❌ Stream auth error: {e}")
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        try:
            camera = await mongo_db.get_camera_by_id(camera_id)
        except Exception as db_error:
            print(f"❌ Database error getting camera {camera_id}: {db_error}")
            raise HTTPException(status_code=500, detail="Database error")
        
        if not camera:
            print(f"❌ Camera not found: {camera_id}")
            raise HTTPException(status_code=404, detail="Camera not found")
        
        # Check camera ownership/permissions
        camera_user_id = camera.get("user_id")
        if isinstance(camera_user_id, ObjectId):
            camera_user_id = str(camera_user_id)
        
        user_id = str(user["_id"])
        if str(camera_user_id) != user_id:
            # Check if user has permission to view this camera
            user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
            has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "view")
            if not has_permission:
                print(f"❌ User {user_id} has no permission to view camera {camera_id}")
                raise HTTPException(status_code=403, detail="Access denied")
        
        print(f"✅ Camera access granted for {camera_id} to user {user_id}")
        
        # Check if this is an edge camera
        is_edge_camera = camera.get('source') == 'edge_device'
        device_id = camera.get('device_id')
        
        if is_edge_camera and device_id:
            print(f"🌐 Edge camera detected: {camera_id} from device {device_id}")
            
            # Check if we have an active WebSocket connection for this device
            if device_id not in edge_websockets:
                print(f"❌ Device {device_id} not connected via WebSocket - Edge cameras require WebSocket connection")
                raise HTTPException(
                    status_code=503, 
                    detail=f"Edge device {device_id} not connected. Please ensure the edge device is online and connected to the cloud."
                )
            else:
                edge_camera_id = camera.get('edge_camera_id', camera_id)
                print(f"� Camera data: {camera}")
                print(f"🔍 Camera fields: edge_camera_id={camera.get('edge_camera_id')}, _id={camera.get('_id')}")
                print(f"�🔗 Using WebSocket connection for device {device_id}, camera {edge_camera_id}")
                
                # Create frame queue for this stream
                frame_queue = queue.Queue(maxsize=30)
                stream_id = f"{device_id}_{edge_camera_id}"
                
                # Store queue globally so WebSocket handler can access it
                if not hasattr(request.app.state, 'camera_streams'):
                    request.app.state.camera_streams = {}
                request.app.state.camera_streams[stream_id] = frame_queue
                
                # Request stream from edge device via WebSocket
                stream_requested = await request_edge_stream(device_id, camera_id, edge_camera_id)
                if not stream_requested:
                    print(f"❌ Failed to request stream from device {device_id}, falling back to RTSP")
                    # Fall back to direct RTSP
                    rtsp_url = camera.get('rtsp_url')
                    if rtsp_url and rtsp_url != "None" and rtsp_url.strip():
                        is_edge_camera = False
                    else:
                        raise HTTPException(status_code=503, detail="Failed to request stream from edge device")
                else:
                    # Update camera status to online when edge stream is requested successfully
                    try:
                        await mongo_db.update_camera_status(camera_id, True)
                        print(f"✅ Edge camera {camera_id} status updated to online")
                    except Exception as status_error:
                        print(f"⚠️ Edge camera status update error: {status_error}")
            
                def generate_edge_frames():
                    import cv2
                    import numpy as np
                    import base64
                    
                    frame_count = 0
                    timeout_count = 0
                    max_timeout = 30
                    
                    try:
                        while timeout_count < max_timeout:
                            try:
                                frame_data = frame_queue.get(timeout=1.0)
                                
                                if frame_data:
                                    frame_count += 1
                                    timeout_count = 0
                                    
                                    if frame_count % 30 == 0:
                                        print(f"📹 Edge stream: {frame_count} frames for {camera_id}")
                                    
                                    # Decode base64 frame
                                    img_data = base64.b64decode(frame_data)
                                    
                                    yield (b'--frame\r\n'
                                           b'Content-Type: image/jpeg\r\n\r\n' + img_data + b'\r\n')
                                
                            except queue.Empty:
                                timeout_count += 1
                                # Generate waiting frame
                                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                                cv2.putText(frame, "Waiting for Edge Stream...", (150, 200), 
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                                cv2.putText(frame, f"Camera: {edge_camera_id}", (200, 250), 
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                                _, buffer = cv2.imencode('.jpg', frame)
                                frame_bytes = buffer.tobytes()
                                yield (b'--frame\r\n'
                                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                                continue
                        
                        # Timeout reached
                        frame = np.zeros((480, 640, 3), dtype=np.uint8)
                        cv2.putText(frame, "Stream Timeout", (200, 200), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                        _, buffer = cv2.imencode('.jpg', frame)
                        frame_bytes = buffer.tobytes()
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                        
                    finally:
                        # Cleanup
                        if hasattr(request.app.state, 'camera_streams') and stream_id in request.app.state.camera_streams:
                            del request.app.state.camera_streams[stream_id]
                        
                        # Update camera status to offline when edge stream ends
                        try:
                            update_camera_status_safe(camera_id, False, "edge_stream_ended")
                        except Exception as status_error:
                            print(f"⚠️ Status update error: {status_error}")
                        
                        # Send stop stream request
                        try:
                            if device_id in edge_websockets:
                                websocket = edge_websockets[device_id]
                                # Use asyncio.create_task for async operation in sync context
                                import asyncio
                                loop = asyncio.get_event_loop()
                                if loop.is_running():
                                    # Schedule the async operation
                                    asyncio.create_task(websocket.send_text(json.dumps({
                                        "type": "stop_stream",
                                        "camera_id": edge_camera_id,
                                        "stream_id": stream_id
                                    })))
                        except:
                            pass
                
                return StreamingResponse(
                    generate_edge_frames(),
                    media_type="multipart/x-mixed-replace; boundary=frame",
                    headers={
                        "Cache-Control": "no-cache, no-store, must-revalidate",
                        "Pragma": "no-cache",
                        "Expires": "0",
                        "Access-Control-Allow-Origin": "*"
                    }
                )
        
        # Handle regular (non-edge) cameras or edge cameras with RTSP fallback
        if not is_edge_camera:
            rtsp_url = camera.get('rtsp_url')
            print(f"🎥 Starting direct RTSP stream for {camera_id}: {rtsp_url}")
        
            # Check if RTSP URL is None or empty
            if not rtsp_url or rtsp_url == "None" or rtsp_url.strip() == "":
                print(f"❌ No valid RTSP URL for camera {camera_id}: rtsp_url='{rtsp_url}'")
                # Generate error frame for invalid RTSP URL
                def generate_error_frame():
                    import numpy as np
                    frame = np.zeros((480, 640, 3), dtype=np.uint8)
                    cv2.putText(frame, "No RTSP URL Configured", (120, 200), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                    cv2.putText(frame, f"Camera: {camera_id}", (200, 250), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                    cv2.putText(frame, "Please configure RTSP URL", (140, 300), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                    _, buffer = cv2.imencode('.jpg', frame)
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                
                return StreamingResponse(
                    generate_error_frame(),
                    media_type="multipart/x-mixed-replace; boundary=frame",
                    headers={
                        "Cache-Control": "no-cache, no-store, must-revalidate",
                        "Pragma": "no-cache",
                        "Expires": "0",
                        "Access-Control-Allow-Origin": "*"
                    }
                )
        
            def generate_frames():
                import numpy as np
                cap = None
                frame_count = 0
                try:
                    # Mark stream as active
                    active_http_streams[camera_id] = True
                    
                    print(f"🔗 Attempting to connect to RTSP: {rtsp_url}")
                    cap = cv2.VideoCapture(rtsp_url)
                    if not cap.isOpened():
                        print(f"❌ Failed to open RTSP stream: {rtsp_url}")
                        # Generate error frame instead of returning empty
                        frame = np.zeros((480, 640, 3), dtype=np.uint8)
                        cv2.putText(frame, "RTSP Connection Failed", (150, 200), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                        cv2.putText(frame, f"Camera: {camera_id}", (200, 250), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                        _, buffer = cv2.imencode('.jpg', frame)
                        frame_bytes = buffer.tobytes()
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                        return
                    
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    cap.set(cv2.CAP_PROP_FPS, 10)
                    print(f"✅ RTSP stream opened for {camera_id}")
                    
                    # Update camera status to online when stream is successfully opened
                    update_camera_status_safe(camera_id, True, "stream_started")
                    
                    frame_error_count = 0
                    max_frame_errors = 10
                    
                    while frame_error_count < max_frame_errors and active_http_streams.get(camera_id, False):
                        ret, frame = cap.read()
                        if not ret:
                            frame_error_count += 1
                            print(f"❌ Failed to read frame from {camera_id} (error {frame_error_count}/{max_frame_errors})")
                            if frame_error_count >= max_frame_errors:
                                print(f"❌ Too many frame errors for {camera_id}, stopping stream")
                                break
                            # Wait a bit before retrying
                            import time
                            time.sleep(0.1)
                            continue
                        
                        # Reset error count on successful frame read
                        frame_error_count = 0
                        
                        frame_count += 1
                        if frame_count % 30 == 0:
                            print(f"📹 Streaming frame {frame_count} for {camera_id}")
                        
                        # Resize frame for better performance
                        frame = cv2.resize(frame, (640, 480))
                        
                        # Encode as JPEG with compression
                        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 80]
                        _, buffer = cv2.imencode('.jpg', frame, encode_param)
                        frame_bytes = buffer.tobytes()
                        
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                        
                except Exception as e:
                    print(f"❌ Stream error for {camera_id}: {e}")
                finally:
                    if cap:
                        cap.release()
                    # Clean up stream status and update camera to offline
                    if camera_id in active_http_streams:
                        del active_http_streams[camera_id]
                    
                    # Update camera status to offline only for errors, not user stops
                    try:
                        update_camera_status_safe(camera_id, False, "stream_error")
                    except Exception as status_error:
                        print(f"⚠️ Status update error: {status_error}")
                    
                    print(f"🛑 Stopping stream for camera: {camera_id}")
                    print(f"🏁 Stream ended for {camera_id} (streamed {frame_count} frames)")
        
            return StreamingResponse(
                generate_frames(),
                media_type="multipart/x-mixed-replace; boundary=frame",
                headers={
                    "Cache-Control": "no-cache, no-store, must-revalidate",
                    "Pragma": "no-cache",
                    "Expires": "0",
                    "Access-Control-Allow-Origin": "*"
                }
            )
        
    except HTTPException as http_exc:
        # Re-raise HTTP exceptions as-is
        print(f"❌ Live stream HTTP error: {http_exc.detail}")
        raise http_exc
    except Exception as e:
        print(f"❌ Live stream error: {e}")
        import traceback
        print(f"❌ Live stream traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Failed to start live stream: {str(e)}")



@router.put("/api/cameras/{camera_id}/assign-detection")
async def assign_camera_detection(
    camera_id: str, 
    request: Request, 
    current_user: dict = Depends(get_current_active_user)
):
    """Assign detection type to a camera and start detection"""
    try:
        data = await request.json()
        detection_type = data.get('detection_type')
        
        if not detection_type:
            raise HTTPException(status_code=400, detail="Detection type is required")
        
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        
        # CRITICAL: Check if user is subuser and has modify permission
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        if user_permissions.get("is_subuser"):
            camera_access = user_permissions.get("cameraAccess", "view_only")
            if camera_access == "view_only":
                raise HTTPException(status_code=403, detail="View-only subusers cannot modify camera detection settings")
        
        # Check camera modify permission
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "modify")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to modify this camera")
        
        # Get camera from MongoDB
        camera = await mongo_db.get_camera_by_id(camera_id)
        
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")
        
        # Verify camera belongs to current user (for main users) or is in allowed list (for subusers)
        camera_user_id = camera.get("user_id")
        if isinstance(camera_user_id, ObjectId):
            camera_user_id = str(camera_user_id)
        
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        if not user_permissions.get("is_subuser") and str(camera_user_id) != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        rtsp_url = camera.get('rtsp_url')
        
        print(f"🎯 Detection request for camera {camera_id}: {detection_type}, RTSP: {rtsp_url}")
        
        # Check if RTSP URL is valid
        if not rtsp_url or rtsp_url == "None" or rtsp_url.strip() == "":
            raise HTTPException(status_code=400, detail="Camera has no valid RTSP URL configured. Please update the camera with a valid RTSP URL first.")
        
        # Handle stop detection request
        if detection_type == 'none':
            # Step 1: Stop ALL detections for this camera
            stopped_detections = []
            if camera_id in active_detections:
                for det_type in list(active_detections[camera_id].keys()):
                    success = await stop_individual_detection(camera_id, det_type)
                    if success:
                        stopped_detections.append(det_type)
                        # Update database to remove from active_usecase
                        await mongo_db.update_camera_detection(camera_id, det_type, False)
            
            # Step 2: Stop camera stream using existing function
            try:
                await stop_camera_stream_simple(camera_id, current_user)
                stream_stopped = True
                print(f"✅ Camera stream stopped for {camera_id}")
            except Exception as stream_error:
                print(f"⚠️ Stream stop error: {stream_error}")
                stream_stopped = False
            
            # Step 3: Clear active_usecase array in database
            from mongodb_connection import get_async_collections
            collections = get_async_collections()
            async_db = collections.get('async_db')
            await async_db.cameras.update_one(
                {"_id": ObjectId(camera_id)},
                {"$set": {
                    "active_usecase": [],
                    "detection_active": False,
                    "detection_type": "none",
                    "detection_updated_at": datetime.now()
                }}
            )
            
            return {
                "status": "success",
                "message": f"All detections stopped for camera {camera_id}",
                "stopped_detections": stopped_detections,
                "stream_stopped": stream_stopped
            }
        
        # Check if this specific detection type is already running for this camera
        if camera_id in active_detections and detection_type in active_detections[camera_id]:
            # Stop existing detection of this type
            success = await stop_individual_detection(camera_id, detection_type)
            
            # Update database to remove from active_usecase
            await mongo_db.update_camera_detection(camera_id, detection_type, False)
            
            return {
                "status": "success",
                "message": f"Detection '{detection_type}' stopped for camera {camera_id}",
                "detection_stopped": success
            }
        
        # Check concurrent detection limit - now allows 10 detections total
        total_active_detections = sum(len(detections) for detections in active_detections.values())
        if total_active_detections >= 128:
            raise HTTPException(status_code=429, detail="Maximum 128 concurrent detections allowed. Please stop another detection first.")
        
        # Start detection on the unified detection service
        try:
            # Use the fixed detection service endpoint (port 8007)
            callback_url = "https://csense.airivu.in/api/alerts/detection-callback"
            
            # Get user from database to get user_id
            user = await mongo_db.get_user_by_email(user_email)
            user_id = str(user["_id"]) if user else "unknown"
            
            start_url = "http://localhost:8007/process-stream"
            request_data = {
                "stream_id": camera_id,
                "http_url": rtsp_url,
                "callback_url": callback_url,
                "detection_type": detection_type,
                "user_id": user_id
            }
            
            print(f"🔗 Calling unified detection service: {start_url} with data: {request_data}")
            # Create JWT token with proper user context and longer expiration
            access_token = create_access_token(data={
                "sub": user_email,
                "user_id": user_id,
                "iat": time.time()
            })
            response = requests.post(
                start_url, 
                json=request_data, 
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json"
                },
                timeout=30
            )
            print(f"📡 Detection service response: {response.status_code} - {response.text}")
            
            if response.status_code == 200:
                # Track active detection - MULTIPLE DETECTIONS SUPPORT
                if camera_id not in active_detections:
                    active_detections[camera_id] = {}
                
                active_detections[camera_id][detection_type] = {
                    "user_email": user_email,
                    "started_at": datetime.now().isoformat(),
                    "status": "active",
                    "rtsp_url": rtsp_url
                }
                
                # Update camera detection status in MongoDB - adds to active_usecase array
                await mongo_db.update_camera_detection(camera_id, detection_type, True)
                
                print(f"✅ Detection service will capture frames directly from RTSP for {camera_id}")
                
                return {
                    "status": "success",
                    "message": f"Detection '{detection_type}' assigned to camera {camera_id}",
                    "detection_type": detection_type,
                    "active_detections": list(active_detections[camera_id].keys()) if camera_id in active_detections else [],
                    "frame_streaming": "detection_service_direct"
                }
            else:
                error_msg = f"Detection service error: HTTP {response.status_code} - {response.text}"
                print(f"❌ Detection failed: {error_msg}")
                raise HTTPException(status_code=500, detail=error_msg)
        except HTTPException:
            raise
        except Exception as start_error:
            print(f"❌ Start detection error: {start_error}")
            import traceback
            print(f"❌ Full traceback: {traceback.format_exc()}")
            raise HTTPException(status_code=500, detail=f"Detection start failed: {str(start_error)}")
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Assign detection error: {e}")
        import traceback
        print(f"❌ Full traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Failed to assign detection: {str(e)}")

# Detection helper functions moved to services/detection_service.py

async def start_camera_detection(camera_id: str, detection_type: str, rtsp_url: str, user_email: str):
    """Start detection on camera stream using unified detection service - LEGACY COMPATIBILITY"""
    success = await start_individual_detection(camera_id, detection_type, rtsp_url, user_email)
    
    if success:
        # Track active detection in new format
        if camera_id not in active_detections:
            active_detections[camera_id] = {}
        
        active_detections[camera_id][detection_type] = {
            "user_email": user_email,
            "started_at": datetime.now().isoformat(),
            "status": "active",
            "rtsp_url": rtsp_url
        }
        
        return {"success": True, "message": f"{detection_type} detection started"}
    else:
        return {"success": False, "error": "Failed to start detection"}



@router.post("/api/cameras/add-simple")
async def add_simple_camera(request: Request, current_user: dict = Depends(get_current_active_user)):
    """Add a simple camera - frontend expects this endpoint"""
    try:
        camera_data = await request.json()
        user_id = str(current_user["_id"])
        
        # Check if user has permission to add cameras
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        if user_permissions.get("is_subuser"):
            camera_access = user_permissions.get("cameraAccess", "view_only")
            if camera_access == "view_only":
                raise HTTPException(status_code=403, detail="View-only subusers cannot add cameras")
        
        # Create camera using existing MongoDB method
        camera_doc = await mongo_db.create_camera({
            "name": camera_data.get("name", "New Camera"),
            "rtsp_url": camera_data.get("rtsp_url", ""),
            "location": camera_data.get("location", ""),
            "usecase": camera_data.get("usecase", ""),
            "user_id": user_id,
            "ip_address": camera_data.get("ip_address", ""),
            "brand": camera_data.get("brand", "Generic"),
            "model": camera_data.get("model", "Camera"),
            "username": camera_data.get("username", ""),
            "password": camera_data.get("password", ""),
            "status": "active"
        })
        
        return {
            "success": True,
            "message": "Camera added successfully",
            "camera": {
                "id": str(camera_doc["_id"]),
                "name": camera_doc["name"],
                "rtsp_url": camera_doc.get("rtsp_url", ""),
                "location": camera_doc.get("location", ""),
                "status": "active"
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Add simple camera error: {e}")
        raise HTTPException(status_code=500, detail="Failed to add camera")



@router.post("/api/cameras/{camera_id}/assign-usecase")
async def assign_camera_usecase(camera_id: str, request: Request, current_user: dict = Depends(get_current_active_user)):
    """Assign usecase to camera - frontend expects this endpoint"""
    try:
        data = await request.json()
        usecase = data.get("usecase")
        
        if not usecase:
            raise HTTPException(status_code=400, detail="Usecase is required")
        
        user_id = str(current_user["_id"])
        
        # Check permissions
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "modify")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to modify this camera")
        
        # Update camera usecase
        from mongodb_connection import async_db
        # Get current assigned usecases
        camera = await mongo_db.get_camera_by_id(camera_id)
        current_usecases = camera.get("assigned_usecase", [])
        
        # Handle legacy single string values
        if isinstance(current_usecases, str):
            current_usecases = [current_usecases] if current_usecases not in ["none", ""] else []
        
        # Add usecase if not already present
        if usecase not in current_usecases:
            current_usecases.append(usecase)
        
        result = await async_db.cameras.update_one(
            {"_id": ObjectId(camera_id)},
            {"$set": {"usecase": usecase, "assigned_usecase": current_usecases}}
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Camera not found")
        
        return {
            "success": True,
            "message": f"Usecase '{usecase}' assigned to camera",
            "camera_id": camera_id,
            "usecase": usecase
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Assign usecase error: {e}")
        raise HTTPException(status_code=500, detail="Failed to assign usecase")



@router.post("/api/cameras/{camera_id}/start-detection")
async def start_camera_detection_endpoint(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Start detection for camera - frontend expects this endpoint"""
    try:
        user_id = str(current_user["_id"])
        
        # Check permissions
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "modify")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to modify this camera")
        
        # Get camera
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")
        
        usecase = camera.get("usecase") or _get_primary_usecase(camera)
        rtsp_url = camera.get("rtsp_url")
        
        if not rtsp_url:
            raise HTTPException(status_code=400, detail="Camera has no RTSP URL configured")
        
        # Start detection using existing method
        result = await start_camera_detection(camera_id, usecase, rtsp_url, current_user["email"])
        
        if result and result.get('success'):
            return {
                "success": True,
                "message": f"Detection started for camera {camera_id}",
                "detection_type": usecase
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to start detection")
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Start detection error: {e}")
        raise HTTPException(status_code=500, detail="Failed to start detection")



@router.post("/api/cameras/{camera_id}/stop-detection")
async def stop_camera_detection_endpoint(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Stop detection for camera - frontend expects this endpoint"""
    try:
        user_id = str(current_user["_id"])
        
        # Check permissions
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "modify")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to modify this camera")
        
        # Stop detection if running
        if camera_id in active_detections:
            try:
                access_token = create_access_token(data={
                    "sub": current_user["email"],
                    "iat": time.time()
                })
                stop_url = "http://localhost:8007/stop-stream"
                response = requests.post(
                    stop_url, 
                    json={"stream_id": camera_id},
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Content-Type": "application/json"
                    },
                    timeout=5
                )
                if response.status_code == 200:
                    print(f"✅ Detection service stopped for {camera_id}")
                del active_detections[camera_id]
            except Exception as e:
                print(f"⚠️ Failed to stop detection service for {camera_id}: {e}")
        
        # Add parking zone cleanup
        try:
            from detection_models_fixed import detection_manager
            if detection_manager and hasattr(detection_manager, 'models'):
                parking_model = detection_manager.models.get('parking_analysis')
                if parking_model and hasattr(parking_model, 'cleanup_parking_zones'):
                    parking_model.cleanup_parking_zones(camera_id)
                    print(f"🧹 Cleaned up parking zones for camera {camera_id}")
        except Exception as cleanup_error:
            print(f"⚠️ Zone cleanup error: {cleanup_error}")
        
        # Update camera detection status
        await mongo_db.update_camera_detection(camera_id, 'none', False)
        
        return {
            "success": True,
            "message": f"Detection stopped for camera {camera_id}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Stop detection error: {e}")
        raise HTTPException(status_code=500, detail="Failed to stop detection")



@router.get("/api/cameras/list")
async def list_cameras(current_user: dict = Depends(get_current_active_user)):
    """List all cameras for user - frontend expects this endpoint"""
    try:
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        
        cameras = await mongo_db.get_user_cameras(user_id)
        
        # Convert MongoDB ObjectId to string for JSON serialization
        for camera in cameras:
            if "_id" in camera:
                camera["_id"] = str(camera["_id"])
            if "user_id" in camera:
                camera["user_id"] = str(camera["user_id"])
        
        return {
            "cameras": cameras,
            "total": len(cameras)
        }
    except Exception as e:
        print(f"❌ List cameras error: {e}")
        raise HTTPException(status_code=500, detail="Failed to list cameras")



@router.get("/api/cameras/ddns-devices")
async def get_ddns_devices(current_user: dict = Depends(get_current_active_user)):
    """Get DDNS devices - frontend expects this endpoint"""
    try:
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        
        devices = await mongo_db.get_user_devices(user_id)
        
        # Convert MongoDB ObjectId to string for JSON serialization
        for device in devices:
            if "_id" in device:
                device["_id"] = str(device["_id"])
            if "user_id" in device:
                device["user_id"] = str(device["user_id"])
        
        return {
            "devices": devices,
            "total": len(devices)
        }
        
    except Exception as e:
        print(f"❌ Get DDNS devices error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get DDNS devices")



@router.get("/api/cameras/ddns-cameras")
async def get_ddns_cameras(current_user: dict = Depends(get_current_active_user)):
    """Get DDNS cameras - frontend expects this endpoint"""
    try:
        user_email = current_user["email"]
        cameras = get_user_cameras(user_email)
        
        # Convert to dict format for JSON response
        ddns_cameras = []
        for camera in cameras:
            camera_data = {
                "id": camera.camera_id,
                "name": f"{camera.brand} {camera.model}",
                "ip_address": camera.ip_address,
                "rtsp_url": camera.rtsp_url,
                "rtsp_url_display": mask_rtsp_password(camera.rtsp_url),
                "brand": camera.brand,
                "model": camera.model,
                "status": camera.status,
                "lastSnapshot": None
            }
            ddns_cameras.append(camera_data)
        
        return {
            "cameras": ddns_cameras,
            "total": len(ddns_cameras)
        }
    except Exception as e:
        print(f"❌ Get DDNS cameras error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get DDNS cameras")



@router.post("/api/cameras/discover")
async def discover_cameras(request: Request, current_user: dict = Depends(get_current_active_user)):
    """Camera discovery endpoint - returns empty for now"""
    try:
        data = await request.json()
        network_range = data.get('network_range', '192.168.1.0/24')
        
        # For now, return empty result
        # You can implement actual network discovery later
        return {
            "cameras": [],
            "total": 0,
            "network_range": network_range,
            "status": "completed"
        }
    except Exception as e:
        print(f"❌ Camera discovery error: {e}")
        raise HTTPException(status_code=500, detail="Failed to discover cameras")



@router.post("/api/cameras/add")
async def add_single_camera(request: Request, current_user: dict = Depends(get_current_active_user)):
    """Add a single camera"""
    try:
        camera_data = await request.json()
        user_email = current_user["email"]
        user_id = str(current_user["_id"])
        
        # Generate camera ID
        camera_id = f"camera_{int(time.time())}"
        
        camera_record = {
            "id": camera_id,
            "name": camera_data.get('name', f"Camera {camera_id}"),
            "rtsp_url": camera_data.get('rtsp_url', ''),
            "ip": camera_data.get('ip', ''),
            "brand": camera_data.get('brand', 'Generic'),
            "model": camera_data.get('model', 'Unknown'),
            "username": camera_data.get('username', 'admin'),
            "password": camera_data.get('password', ''),
            "user_id": user_id,
            "user_email": user_email,
            "status": "active",
            "created_at": datetime.now().isoformat(),
            "detection_assigned": False,
            "detection_type": None
        }
        
        # Store camera
        # Store camera using email storage
        store_user_camera(
            user_email=user_email,
            camera_id=camera_record["id"],
            brand=camera_record["brand"],
            model=camera_record["model"],
            ip_address=camera_record.get("ip", ""),
            rtsp_url=camera_record["rtsp_url"]
        )
        
        return {
            "status": "success",
            "message": "Camera added successfully",
            "camera": camera_record
        }
        
    except Exception as e:
        print(f"❌ Add camera error: {e}")
        raise HTTPException(status_code=500, detail="Failed to add camera")



@router.post("/api/cameras/add-hikvision-multi")
async def add_hikvision_multi_camera(request: Request, current_user: dict = Depends(get_current_active_user)):
    """Add multiple Hikvision cameras from DVR"""
    try:
        data = await request.json()
        user_email = current_user["email"]
        user_id = str(current_user["_id"])
        
        dvr_ip = data.get('ip', '')
        username = data.get('username', 'admin')
        password = data.get('password', '')
        camera_count = data.get('cameraCount', 4)
        
        cameras = []
        for channel in range(1, camera_count + 1):
            camera_id = f"hikvision_{dvr_ip}_ch{channel}"
            rtsp_url = f"rtsp://{username}:{password}@{dvr_ip}:554/Streaming/Channels/{channel}01/"
            
            camera_record = {
                "id": camera_id,
                "name": f"Hikvision DVR {dvr_ip} - Channel {channel}",
                "rtsp_url": rtsp_url,
                "ip": dvr_ip,
                "brand": "Hikvision",
                "model": "DVR Channel",
                "channel": channel,
                "username": username,
                "password": password,
                "user_id": user_id,
                "user_email": user_email,
                "status": "active",
                "created_at": datetime.now().isoformat(),
                "detection_assigned": False,
                "detection_type": None
            }
            
            # Store camera using email storage
            store_user_camera(
                user_email=user_email,
                camera_id=camera_record["id"],
                brand=camera_record["brand"],
                model=camera_record["model"],
                ip_address=camera_record.get("ip", dvr_ip),
                rtsp_url=camera_record["rtsp_url"]
            )
            cameras.append(camera_record)
        
        return {
            "status": "success",
            "message": f"Added {len(cameras)} Hikvision cameras",
            "cameras": cameras
        }
        
    except Exception as e:
        print(f"❌ Add Hikvision multi camera error: {e}")
        raise HTTPException(status_code=500, detail="Failed to add Hikvision cameras")

# FCM Token Registration - REMOVED DUPLICATE
# The correct FCM registration endpoint is located later in the file with proper expires_at and last_activity fields



@router.get("/api/cameras/debug")
async def debug_cameras(current_user: dict = Depends(get_current_active_user)):
    """Debug endpoint to check camera RTSP URLs"""
    try:
        user_id = str(current_user["_id"])
        
        # Get raw cameras without decryption first
        from mongodb_connection import async_cameras
        raw_cameras = await async_cameras.find({"user_id": ObjectId(user_id), "is_active": True}).to_list(length=None)
        
        # Then get cameras with decryption
        cameras = await mongo_db.get_user_cameras(user_id)
        
        debug_info = []
        for i, camera in enumerate(cameras):
            raw_camera = raw_cameras[i] if i < len(raw_cameras) else {}
            
            rtsp_url = camera.get("rtsp_url")
            encrypted_url = raw_camera.get("rtsp_url_encrypted", "")
            
            # Test decryption
            from encryption_utils import decrypt_rtsp_url
            test_decrypt = ""
            if encrypted_url:
                test_decrypt = decrypt_rtsp_url(encrypted_url)
            
            debug_info.append({
                "id": str(camera["_id"]),
                "name": camera.get("name", "Unknown"),
                "rtsp_url": rtsp_url,
                "rtsp_url_encrypted": encrypted_url[:50] + "..." if encrypted_url else "",
                "decryption_test": test_decrypt[:50] + "..." if test_decrypt else "FAILED",
                "rtsp_url_type": type(rtsp_url).__name__,
                "rtsp_url_length": len(str(rtsp_url)) if rtsp_url else 0,
                "is_none": rtsp_url is None,
                "is_empty": rtsp_url == "",
                "is_none_string": rtsp_url == "None",
                "has_encrypted": bool(encrypted_url)
            })
        
        return {
            "user_id": user_id,
            "total_cameras": len(cameras),
            "cameras": debug_info
        }
        
    except Exception as e:
        print(f"❌ Debug cameras error: {e}")
        return {"error": str(e)}



@router.put("/api/cameras/{camera_id}/rtsp-url")
async def update_camera_rtsp_url(
    camera_id: str, 
    request: Request, 
    current_user: dict = Depends(get_current_active_user)
):
    """Update camera RTSP URL"""
    try:
        data = await request.json()
        new_rtsp_url = data.get("rtsp_url", "").strip()
        
        if not new_rtsp_url:
            raise HTTPException(status_code=400, detail="RTSP URL is required")
        
        if not new_rtsp_url.startswith("rtsp://"):
            raise HTTPException(status_code=400, detail="RTSP URL must start with rtsp://")
        
        # Verify camera belongs to user
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera or str(camera["user_id"]) != str(current_user["_id"]):
            raise HTTPException(status_code=404, detail="Camera not found")
        
        # Encrypt the new RTSP URL
        from encryption_utils import encrypt_rtsp_url
        encrypted_url = encrypt_rtsp_url(new_rtsp_url)
        
        # Update RTSP URL in database
        from mongodb_connection import async_cameras
        await async_cameras.update_one(
            {"_id": ObjectId(camera_id)},
            {"$set": {
                "rtsp_url_encrypted": encrypted_url,
                "updated_at": datetime.now()
            }}
        )
        
        # Test connection
        connection_test_passed = False
        try:
            import cv2
            cap = cv2.VideoCapture(new_rtsp_url)
            if cap.isOpened():
                connection_test_passed = True
                print(f"✅ RTSP connection test passed for {new_rtsp_url}")
            else:
                print(f"⚠️ RTSP connection test failed for {new_rtsp_url}")
            cap.release()
        except Exception as e:
            print(f"⚠️ RTSP connection test error: {e}")
        
        # Update camera online status
        await mongo_db.update_camera_status(camera_id, connection_test_passed)
        
        return {
            "status": "success",
            "message": "RTSP URL updated successfully",
            "camera_id": camera_id,
            "rtsp_url": new_rtsp_url,
            "connection_test_passed": connection_test_passed
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Update RTSP URL error: {e}")
        raise HTTPException(status_code=500, detail="Failed to update RTSP URL")

# SIMPLIFIED CAMERA MANAGEMENT ENDPOINTS


@router.get("/api/cameras/simple")
async def get_simple_cameras(current_user: dict = Depends(get_current_active_user)):
    """Get user cameras in simplified format"""
    try:
        user_id = str(current_user["_id"])
        
        # Get user permissions
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        # Check if user has camera view permission
        if user_permissions.get("is_subuser") and not user_permissions.get("permissions", {}).get("cameras", {}).get("canView", False):
            return {
                "status": "success",
                "cameras": [],
                "total": 0,
                "message": "No camera view permission"
            }
        
        cameras = await mongo_db.get_user_cameras(user_id)
        
        # Filter cameras based on permissions
        cameras = await PermissionMiddleware.filter_cameras_by_permissions(cameras, user_permissions)
        
        print(f"📊 Found {len(cameras)} cameras for user {user_id} after permission filtering")
        
        # Format cameras for simplified UI
        formatted_cameras = []
        for camera in cameras:
            rtsp_url = camera.get("rtsp_url", "")
            
            # Debug camera data
            encrypted_url = camera.get("rtsp_url_encrypted", "")
            print(f"📷 Camera {camera.get('name', 'Unknown')}: RTSP = {rtsp_url}, Encrypted = {encrypted_url[:30]}..." if encrypted_url else f"📷 Camera {camera.get('name', 'Unknown')}: RTSP = {rtsp_url}")
            
            # Check if RTSP URL is valid
            has_valid_rtsp = bool(rtsp_url and rtsp_url != "None" and rtsp_url.strip() != "")
            
            formatted_camera = {
                "id": str(camera["_id"]),
                "name": camera.get("name", "Unknown Camera"),
                "rtsp_url": rtsp_url,
                "location": camera.get("location", ""),
                "status": camera.get("status", "active"),
                "is_online": has_valid_rtsp and camera.get("is_online"),
                "assigned_usecase": camera.get("assigned_usecase", "none"),
                "detection_active": camera.get("detection_active", False),
                "has_valid_rtsp": has_valid_rtsp,
                "created_at": camera.get("created_at", "").isoformat() if hasattr(camera.get("created_at", ""), 'isoformat') else str(camera.get("created_at", ""))
            }
            formatted_cameras.append(formatted_camera)
        
        return {
            "status": "success",
            "cameras": formatted_cameras,
            "total": len(formatted_cameras),
            "active": len([c for c in formatted_cameras if c["status"] == "active"]),
            "online": len([c for c in formatted_cameras if c["is_online"]]),
            "detecting": len([c for c in formatted_cameras if c["detection_active"]]),
            "valid_rtsp": len([c for c in formatted_cameras if c["has_valid_rtsp"]])
        }
        
    except Exception as e:
        print(f"❌ Get simple cameras error: {e}")
        return {
            "status": "error",
            "cameras": [],
            "total": 0,
            "active": 0,
            "online": 0,
            "detecting": 0,
            "valid_rtsp": 0
        }

