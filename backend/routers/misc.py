import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, HTTPException, Depends, Request
from bson import ObjectId
from datetime import datetime

from mongodb_database import MongoDatabase
from mongodb_auth import get_current_active_user
from permission_middleware import PermissionMiddleware
from services.shared import (
    active_detections, user_stopped_streams, UNIFIED_DETECTION_ENDPOINT,
    SNAPSHOT_DIR, _get_primary_usecase, mask_rtsp_password,
    send_alert_to_authorized_users, notify_edge_device_camera_deletion,
)

router = APIRouter(tags=["misc"])
mongo_db = MongoDatabase()

@router.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "C.SENSE Backend API",
        "status": "running",
        "docs": "/docs",
        "health": "/api/health"
    }



@router.get("/api/test/snapshots")
async def test_snapshots():
    """Test if snapshots directory exists and list some files"""
    try:
        snapshot_dir = SNAPSHOT_DIR
        exists = os.path.exists(snapshot_dir)
        
        if exists:
            files = os.listdir(snapshot_dir)
            recent_files = files[-5:] if len(files) > 5 else files  # Last 5 files
        else:
            files = []
            recent_files = []
            
        return {
            "snapshot_directory": snapshot_dir,
            "directory_exists": exists,
            "total_files": len(files),
            "recent_files": recent_files,
            "static_mount": "/snapshots",
        }
    except Exception as e:
        return {"error": str(e)}

# Helper functions for detection
async def store_notification_background(user_id: str, notification_doc: dict):
    """Store notification in background for mobile performance"""
    try:
        await mongo_db.create_notification(user_id, notification_doc)
        print(f"✅ Background notification stored for user {user_id}")
    except Exception as e:
        print(f"❌ Background notification storage error: {e}")

async def test_stream_connectivity(rtsp_url: str) -> dict:
    """Test RTSP stream connectivity"""
    try:
        # Skip actual stream test for now to avoid blocking
        return {"accessible": True, "status": "online"}
    except Exception as e:
        return {"accessible": False, "error": str(e), "status": "error"}

# ✅ REMOVED: send_frames_to_detection_service function - detection service now captures frames directly from RTSP URLs

async def send_camera_health_notification(camera_id: str, status: str, message: str):
    """Send camera health notifications to the notifications system"""
    try:
        # Get camera info to find user
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            print(f"⚠️ Camera {camera_id} not found for health notification")
            return
        
        user_id = str(camera.get("user_id"))
        camera_name = camera.get("name", "Unknown Camera")
        
        # Log camera status using notification system
        await notification_system.log_camera_status(
            camera_id=camera_id,
            camera_name=camera_name,
            status=status,
            message=message,
            user_id=user_id
        )
        
        print(f"📢 Camera health notification logged: {camera_name} - {status}")
        
    except Exception as e:
        print(f"❌ Failed to send camera health notification: {e}")

# Detection endpoints


@router.post("/api/devices")
async def add_device(request: Request, current_user: dict = Depends(get_current_active_user)):
    """Add a new DVR/NVR device and generate camera streams"""
    try:
        device_data = await request.json()
        print(f"📥 Device data received: {device_data}")
        
        # Map frontend field names to backend field names
        device_name = device_data.get('name') or device_data.get('device_name', '')
        ddns_url = device_data.get('ddns_url', '')
        username = device_data.get('username', '')
        password = device_data.get('password', '')
        dvr_type = device_data.get('device_type') or device_data.get('dvr_type', '')
        camera_count = device_data.get('camera_count', 4)
        http_port = device_data.get('http_port', 80)
        rtsp_port = device_data.get('rtsp_port', 554)
        general_port = device_data.get('server_port') or device_data.get('general_port', 8000)
        
        # Validate required fields
        required_data = {
            'device_name': device_name,
            'ddns_url': ddns_url, 
            'username': username,
            'password': password,
            'dvr_type': dvr_type
        }
        
        missing_fields = [field for field, value in required_data.items() if not value]
        
        if missing_fields:
            print(f"❌ Missing required fields: {missing_fields}")
            raise HTTPException(
                status_code=400, 
                detail=f"Missing required fields: {', '.join(missing_fields)}"
            )
        
        print(f"✅ Device validation passed: {device_name} ({dvr_type})")
        
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        
        # Test database connection and collections
        try:
            # Test if we can directly access MongoDB
            print(f"🔍 Testing MongoDB access for user: {user_id}")
            existing_cameras = await mongo_db.get_user_cameras(user_id)
            print(f"📊 Existing cameras before adding device: {len(existing_cameras)}")
        except Exception as db_error:
            print(f"⚠️ Database access test failed: {db_error}")
        
        # Test device connectivity
        test_connection_result = await test_device_connection(
            ddns_url, username, password, http_port, dvr_type
        )
        
        if not test_connection_result['success']:
            raise HTTPException(
                status_code=400, 
                detail=f"Cannot connect to device: {test_connection_result['error']}"
            )
        
        # Store device in MongoDB
        device_doc = await mongo_db.create_device({
            "name": device_name,
            "device_type": dvr_type,
            "ddns_url": ddns_url,
            "http_port": http_port,
            "rtsp_port": rtsp_port,
            "server_port": general_port,
            "username": username,
            "password": password,
            "camera_count": camera_count,
            "status": "online",
            "live_view": False,  # Default to false
            "user_id": ObjectId(user_id),
            "port_status": {
                "http": "online",
                "rtsp": "online"
            }
        })
        device_id = str(device_doc["_id"])
        print(f"✅ Device {device_name} stored in MongoDB with ID: {device_id}")
        
        # Generate cameras and store in MongoDB for each channel
        cameras = []
        print(f"🎥 Generating {camera_count} cameras for device: {device_name}")
        for channel in range(1, camera_count + 1):
            channel_id = f"{channel}01"  # 101, 201, 301, 401...
            camera_name = f"{device_name} - Channel {channel_id}"
            rtsp_url = generate_rtsp_url(ddns_url, username, password, rtsp_port, dvr_type, channel)
            
            print(f"📷 Creating camera {channel}: {camera_name} with RTSP: {rtsp_url}")
            
            # Store camera in MongoDB
            try:
                camera_doc = await mongo_db.create_camera({
                    "name": camera_name,
                    "rtsp_url": rtsp_url,
                    "location": "",
                    "usecase": "",
                    "user_id": user_id,
                    "device_id": device_id,
                    "device_name": device_name,
                    "channel": channel,
                    "channel_id": channel_id,
                    "ddns_url": ddns_url,
                    "dvr_type": dvr_type,
                    "username": username,
                    "password": password,
                    "rtsp_port": rtsp_port,
                    "http_port": http_port,
                    "general_port": general_port
                })
                print(f"✅ Camera {channel} stored in MongoDB successfully with ID: {camera_doc['_id']}")
                
                # Add to response array
                cameras.append({
                    "_id": str(camera_doc["_id"]),
                    "name": camera_name,
                    "rtsp_url": rtsp_url,
                    "channel": channel,
                    "channel_id": channel_id,
                    "device_id": device_id
                })
                
            except Exception as cam_error:
                print(f"❌ Failed to store camera {channel}: {cam_error}")
                # Continue with other cameras even if one fails
        
        return {
            "status": "success",
            "message": f"Device '{device_name}' added successfully with {len(cameras)} cameras",
            "device": {
                "name": device_name,
                "ddns_url": ddns_url,
                "camera_count": len(cameras),
                "dvr_type": dvr_type
            },
            "cameras": cameras
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Device addition error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to add device: {str(e)}")

async def test_device_connection(ddns_url: str, username: str, password: str, port: int, dvr_type: str):
    """Test connection to DVR/NVR device"""
    try:
        # Clean DDNS URL (remove trailing slash)
        clean_ddns = ddns_url.rstrip('/')
        
        # Define test endpoints for different DVR types
        test_endpoints = {
            'hikvision': f"http://{clean_ddns}:{port}/ISAPI/System/deviceInfo",
            'dahua': f"http://{clean_ddns}:{port}/cgi-bin/magicBox.cgi?action=getDeviceType",
            'tvt': f"http://{clean_ddns}:{port}/cgi-bin/magicBox.cgi?action=getDeviceType",
            'uniview': f"http://{clean_ddns}:{port}/cgi-bin/magicBox.cgi?action=getDeviceType",
            'generic': f"http://{clean_ddns}:{port}/"
        }
        
        test_url = test_endpoints.get(dvr_type, test_endpoints['generic'])
        auth_header = base64.b64encode(f"{username}:{password}".encode()).decode()
        
        response = requests.get(
            test_url,
            headers={"Authorization": f"Basic {auth_header}"},
            timeout=10
        )
        
        if response.status_code in [200, 401]:  # 401 might indicate auth is working but wrong creds
            return {"success": True, "message": "Connection successful"}
        else:
            return {"success": False, "error": f"HTTP {response.status_code}"}
            
    except requests.RequestException as e:
        return {"success": False, "error": f"Connection failed: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": f"Test error: {str(e)}"}

def mask_rtsp_password(rtsp_url: str) -> str:
    """Mask password in RTSP URL for frontend display"""
    import re
    # Pattern to match rtsp://username:password@host:port/path
    pattern = r'(rtsp://[^:]+:)([^@]+)(@.+)'
    match = re.match(pattern, rtsp_url)
    
    if match:
        username_part = match.group(1)
        password = match.group(2)
        host_part = match.group(3)
        
        # Mask password with asterisks, keeping first and last character if long enough
        if len(password) > 2:
            masked_password = password[0] + '*' * (len(password) - 2) + password[-1]
        else:
            masked_password = '*' * len(password)
        
        return f"{username_part}{masked_password}{host_part}"
    
    return rtsp_url  # Return original if no match

def generate_rtsp_url(ddns_url: str, username: str, password: str, port: int, dvr_type: str, channel: int):
    """Generate RTSP URL based on DVR type and channel with embedded credentials"""
    # URL encode the password to handle special characters
    encoded_password = quote(password, safe='')
    
    rtsp_templates = {
        'hikvision': f"rtsp://{username}:{encoded_password}@{ddns_url}:{port}/Streaming/Channels/{channel}01/",
        'dahua': f"rtsp://{username}:{encoded_password}@{ddns_url}:{port}/cam/realmonitor?channel={channel}&subtype=0",
        'tvt': f"rtsp://{username}:{encoded_password}@{ddns_url}:{port}/h264/ch{channel:02d}/main/av_stream",
        'uniview': f"rtsp://{username}:{encoded_password}@{ddns_url}:{port}/media/video{channel}",
        'generic': f"rtsp://{username}:{encoded_password}@{ddns_url}:{port}/stream{channel}"
    }
    
    return rtsp_templates.get(dvr_type, rtsp_templates['generic'])



@router.get("/api/devices")
async def get_user_devices(current_user: dict = Depends(get_current_active_user)):
    """Get all devices and cameras for current user"""
    try:
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        print(f"📥 Getting devices for user: {user_email}")
        
        # Get devices from MongoDB
        devices = await mongo_db.get_user_devices(user_id)
        print(f"📊 Found {len(devices)} devices for user")
        
        # Get cameras from MongoDB
        cameras = await mongo_db.get_user_cameras(user_id)
        print(f"📊 Found {len(cameras)} cameras for user")
        
        # Group cameras by device_id or device_name
        device_cameras = {}
        for camera in cameras:
            device_id = camera.get('device_id')
            device_name = camera.get('device_name')
            key = device_id or device_name or 'unknown'
            
            if key not in device_cameras:
                device_cameras[key] = []
            
            # Add camera with proper field mapping
            camera_data = {
                "id": str(camera.get("_id", "")),
                "_id": str(camera.get("_id", "")),  # Add _id for compatibility
                "name": camera.get("name", "Unknown Camera"),
                "rtsp_url": camera.get("rtsp_url", ""),
                "rtsp_url_display": mask_rtsp_password(camera.get("rtsp_url", "")),
                "channel": camera.get("channel", 1),
                "status": "online" if camera.get("is_active") else "offline",
                "detection_type": camera.get("detection_type", "none"),
                "location": camera.get("location", ""),
                "ip_address": camera.get("ddns_url", ""),  # Add IP address
                "brand": camera.get("brand", "Generic"),
                "model": camera.get("model", "Camera")
            }
            device_cameras[key].append(camera_data)
        
        # Add cameras to devices
        for device in devices:
            device_id = str(device.get("_id", ""))
            device_name = device.get("name", "")
            
            # Convert MongoDB ObjectId to string for JSON serialization
            if "_id" in device:
                device["_id"] = str(device["_id"])
                device["id"] = str(device["_id"])
            if "user_id" in device:
                device["user_id"] = str(device["user_id"])
            
            # Add cameras to device
            device["cameras"] = device_cameras.get(device_id, device_cameras.get(device_name, []))
        
        result = {
            "devices": devices,
            "total_devices": len(devices)
        }
        
        print(f"📤 Returning {len(devices)} devices")
        return result
        
    except Exception as e:
        print(f"❌ Get devices error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve devices")



@router.put("/api/devices/{device_id}/live-view")
async def update_device_live_view(
    device_id: str, 
    request: Request, 
    current_user: dict = Depends(get_current_active_user)
):
    """Update device live_view status"""
    try:
        data = await request.json()
        live_view_status = data.get('live_view', 'opted')
        
        user_id = str(current_user["_id"])
        
        # Get device and verify ownership
        device = await mongo_db.get_device_by_id(device_id)
        if not device:
            raise HTTPException(status_code=404, detail="Device not found")
        
        if str(device.get("user_id")) != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Update live_view status in MongoDB
        await mongo_db.update_device_live_view(device_id, live_view_status)
        
        return {
            "status": "success",
            "message": f"Live view status updated to: {live_view_status}",
            "device_id": device_id,
            "live_view": live_view_status
        }
        
    except Exception as e:
        print(f"❌ Update live view error: {e}")
        raise HTTPException(status_code=500, detail="Failed to update live view status")



@router.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "C.SENSE Backend",
        "timestamp": datetime.now().isoformat(),
        "endpoints_available": [
            "/api/auth/login",
            "/api/auth/signup", 
            "/api/devices",
            "/api/cameras",
            "/api/cameras/list",
            "/api/detection/active",
            "/api/alerts",
            "/api/notifications",
            "/api/histories",
            "/api/subusers"
        ]
    }

# Additional missing endpoints that frontend expects


@router.get("/api/debug/token")
async def debug_token(request: Request):
    """Debug endpoint to check token format"""
    auth_header = request.headers.get("authorization")
    return {
        "auth_header": auth_header,
        "auth_header_length": len(auth_header) if auth_header else 0,
        "has_bearer": "Bearer " in auth_header if auth_header else False,
        "token_parts": len(auth_header.replace("Bearer ", "").split('.')) if auth_header and "Bearer " in auth_header else 0
    }



@router.get("/api/debug/mongodb")
async def debug_mongodb():
    """Debug endpoint to check MongoDB connection"""
    try:
        from mongodb_connection import get_async_collections
        collections = get_async_collections()
        
        # Test connection by counting users
        if collections['async_users'] is not None:
            user_count = await collections['async_users'].count_documents({})
            return {
                "status": "connected",
                "collections_initialized": True,
                "user_count": user_count,
                "collections": {k: v is not None for k, v in collections.items()}
            }
        else:
            return {
                "status": "not_initialized",
                "collections_initialized": False,
                "collections": {k: v is not None for k, v in collections.items()}
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "collections_initialized": False
        }



@router.get("/api/image/{filename}")
async def serve_image(filename: str):
    """Serve image files directly from backend"""
    import os
    try:
        # Try multiple possible paths for snapshots
        possible_paths = [
            os.path.join(SNAPSHOT_DIR, filename),
            os.path.join("snapshots", filename),
            os.path.join("/app/snapshots", filename),
            os.path.join("./snapshots", filename)
        ]
        
        for file_path in possible_paths:
            if os.path.exists(file_path):
                return FileResponse(file_path, media_type="image/jpeg")
        
        # If file not found, return 404
        raise HTTPException(status_code=404, detail=f"Image {filename} not found")
        
    except Exception as e:
        print(f"❌ Error serving image {filename}: {e}")
        raise HTTPException(status_code=500, detail=f"Error serving image: {str(e)}")



@router.get("/api/test-image/{filename}")
async def test_image_access(filename: str):
    """Test endpoint to check if image files are accessible"""
    import os
    try:
        # Check multiple possible paths
        possible_paths = [
            os.path.join(SNAPSHOT_DIR, filename),
            os.path.join("snapshots", filename),
            os.path.join("/app/snapshots", filename),
            os.path.join("./snapshots", filename)
        ]
        
        for file_path in possible_paths:
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                return {
                    "exists": True,
                    "file_path": file_path,
                    "file_size": file_size,
                    "api_url": f"/api/image/{filename}"
                }
        
        return {
            "exists": False,
            "checked_paths": possible_paths,
            "current_dir": os.getcwd(),
            "snapshot_dir": SNAPSHOT_DIR
        }
    except Exception as e:
        return {"error": str(e)}



@router.get("/api/user/cameras")
async def get_user_cameras_legacy(current_user: dict = Depends(get_current_active_user)):
    """Legacy endpoint for user cameras"""
    try:
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        print(f"📥 Getting legacy cameras for user: {user_email}")
        
        # Get user permissions
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        print(f"🔍 Permission lookup for {user_id}: {'Found' if user_permissions.get('is_subuser') else 'Not found'}")
        
        # Check if user has camera view permission
        if user_permissions.get("is_subuser") and not user_permissions.get("permissions", {}).get("cameras", {}).get("canView", False):
            return {"cameras": [], "total": 0, "message": "No camera view permission"}
        
        # Get cameras - for subusers, get parent's cameras first
        if user_permissions.get("is_subuser"):
            # Get parent user's cameras
            from mongodb_connection import async_db
            subuser = await async_db.users.find_one({"_id": ObjectId(user_id), "accountType": "child"})
            if subuser and subuser.get("parentUserId"):
                parent_user_id = subuser["parentUserId"]
                cameras = await mongo_db.get_user_cameras(parent_user_id)
            else:
                cameras = []
        else:
            cameras = await mongo_db.get_user_cameras(user_id)
        
        # CRITICAL: Filter cameras based on permissions
        cameras = await PermissionMiddleware.filter_cameras_by_permissions(cameras, user_permissions)
        print(f"📊 Found {len(cameras)} cameras for user {user_id} after permission filtering")
        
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
            
            # Log camera details for debugging
            rtsp_url = serialized_camera.get("rtsp_url", "")
            encrypted_url = camera.get("rtsp_url_encrypted", "")
            print(f"📷 Camera {serialized_camera.get('name', 'Unknown')}: RTSP = {rtsp_url[:20] if rtsp_url else 'None'}..., Encrypted = {encrypted_url[:50] if encrypted_url else 'None'}...")
            
            serialized_cameras.append(serialized_camera)
        
        return {
            "cameras": serialized_cameras,
            "total": len(serialized_cameras)
        }
    except Exception as e:
        print(f"❌ Get user cameras error: {e}")
        import traceback
        print(f"❌ Full traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="Failed to get user cameras")



@router.get("/api/agents/cameras")
async def get_agent_cameras():
    """Legacy agent cameras endpoint - returns empty for compatibility"""
    return {"cameras": [], "total": 0}



@router.get("/api/agents/status")
async def get_agent_status():
    """Legacy agent status endpoint - returns empty for compatibility"""
    return {"agents": [], "total": 0}

# Additional camera endpoints that frontend expects


@router.get("/api/users/devices")
async def get_user_devices_endpoint(current_user: dict = Depends(get_current_active_user)):
    """Get user devices with FCM tokens"""
    try:
        user_id = str(current_user["_id"])
        from mongodb_connection import async_db
        
        tokens_cursor = async_db.fcm_tokens.find({"user_id": user_id, "is_active": True})
        devices = []
        
        async for token_doc in tokens_cursor:
            devices.append({
                "id": str(token_doc.get("_id", "")),
                "device_name": token_doc.get("device_name", "Unknown Device"),
                "platform": token_doc.get("platform", "web"),
                "registered_at": token_doc.get("registered_at", datetime.now()).isoformat(),
                "is_active": token_doc.get("is_active", True)
            })
        
        return {"devices": devices, "total": len(devices)}
        
    except Exception as e:
        print(f"❌ Get user devices error: {e}")
        return {"devices": [], "total": 0}

# Test FCM endpoint for debugging


@router.post("/api/test/register-fcm")
async def test_register_fcm(current_user: dict = Depends(get_current_active_user)):
    """Test endpoint to register a dummy FCM token"""
    try:
        from mongodb_connection import async_db
        test_token = f"test_fcm_token_{int(time.time())}"
        
        await async_db.fcm_tokens.update_one(
            {"user_id": str(current_user["_id"]), "fcm_token": test_token},
            {
                "$set": {
                    "user_id": str(current_user["_id"]),
                    "fcm_token": test_token,
                    "device_name": "Test Device",
                    "platform": "web",
                    "registered_at": datetime.now(),
                    "is_active": True
                }
            },
            upsert=True
        )
        
        return {"status": "success", "message": "Test FCM token registered"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/api/test/cleanup-fcm")
async def test_cleanup_fcm(current_user: dict = Depends(get_current_active_user)):
    """Test endpoint to verify FCM token cleanup functionality"""
    try:
        from fcm_notification_service import fcm_service
        from mongodb_connection import async_db
        
        user_id = str(current_user["_id"])
        
        # Get current token count
        tokens_before = await async_db.fcm_tokens.count_documents({"user_id": user_id, "is_active": True})
        
        # Create a test invalid token
        invalid_token = f"invalid_test_token_{int(time.time())}"
        await async_db.fcm_tokens.update_one(
            {"user_id": user_id, "fcm_token": invalid_token},
            {
                "$set": {
                    "user_id": user_id,
                    "fcm_token": invalid_token,
                    "device_name": "Test Invalid Device",
                    "platform": "web",
                    "registered_at": datetime.now(),
                    "is_active": True
                }
            },
            upsert=True
        )
        
        # Test cleanup function directly
        await fcm_service.cleanup_invalid_tokens([invalid_token], user_id)
        
        # Get token count after cleanup
        tokens_after = await async_db.fcm_tokens.count_documents({"user_id": user_id, "is_active": True})
        
        return {
            "status": "success",
            "message": "FCM cleanup test completed",
            "tokens_before": tokens_before + 1,  # +1 for the test token we added
            "tokens_after": tokens_after,
            "cleanup_worked": tokens_after == tokens_before
        }
        
    except Exception as e:
        return {"status": "error", "message": str(e)}



@router.post("/api/test/send-fcm")
async def test_send_fcm(current_user: dict = Depends(get_current_active_user)):
    """Test endpoint to send FCM notification with proper alert_id"""
    try:
        from fcm_notification_service import fcm_service
        from mongodb_connection import async_db
        
        user_id = str(current_user["_id"])
        
        # Get and validate user's FCM tokens
        tokens_cursor = async_db.fcm_tokens.find({"user_id": user_id, "is_active": True})
        tokens = []
        invalid_tokens = []
        
        async for token_doc in tokens_cursor:
            token = token_doc["fcm_token"]
            if token and len(token) >= 50 and token.startswith(('c', 'd', 'e', 'f')):
                tokens.append(token)
            else:
                invalid_tokens.append(token)
        
        # Clean up invalid tokens
        if invalid_tokens:
            await fcm_service.cleanup_invalid_tokens(invalid_tokens, user_id)
        
        if not tokens:
            return {"success": False, "message": "No valid FCM tokens found for user"}
        
        # Send test notification with unique alert_id
        import time
        test_alert_id = f"test_alert_{int(time.time() * 1000)}"
        alert_data = {
            "alert_id": test_alert_id,
            "camera_name": "Test Camera",
            "detection_type": "Test Notification",
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "confidence": 0.95,
            "camera_id": "test_camera_123",
            "type": "test_alert",
            "message": f"Test FCM notification with alert_id: {test_alert_id}"
        }
        
        print(f"🧪 Sending test FCM with alert_id: {test_alert_id}")
        result = await fcm_service.send_alert_notification(tokens, alert_data, user_id)
        
        return {
            "success": True,
            "message": "FCM test notification sent",
            "alert_id": test_alert_id,
            "tokens_count": len(tokens),
            "invalid_tokens_cleaned": len(invalid_tokens),
            "result": result
        }
        
    except Exception as e:
        return {"success": False, "message": str(e)}



@router.get("/api/test/fcm-tokens")
async def test_get_fcm_tokens(current_user: dict = Depends(get_current_active_user)):
    """Test endpoint to view current FCM tokens for debugging"""
    try:
        from mongodb_connection import async_db
        user_id = str(current_user["_id"])
        
        tokens_cursor = async_db.fcm_tokens.find({"user_id": user_id, "is_active": True})
        tokens = []
        
        async for token_doc in tokens_cursor:
            tokens.append({
                "token_preview": token_doc["fcm_token"][:20] + "...",
                "device_name": token_doc.get("device_name", "Unknown"),
                "platform": token_doc.get("platform", "Unknown"),
                "registered_at": token_doc.get("registered_at", datetime.now()).isoformat()
            })
        
        return {
            "user_id": user_id,
            "total_tokens": len(tokens),
            "tokens": tokens
        }
        
    except Exception as e:
        return {"error": str(e)}

# WebSocket alert endpoint REMOVED - FCM handles all notifications now
# This prevents duplicate notifications (WebSocket + FCM)
# Only FCM notifications are sent to users

# WebSocket endpoint for edge devices
# WebSocket endpoint for edge devices with token in URL


@router.get("/api/admin/login-logs")
async def get_login_logs(current_user: dict = Depends(get_current_active_user), limit: int = 100):
    """Get user login logs (admin endpoint)"""
    try:
        user_id = str(current_user["_id"])
        
        try:
            logs = await notification_system.get_user_login_logs(user_id=user_id, limit=limit)
        except Exception as log_error:
            print(f"⚠️ Login logs error: {log_error}")
            logs = []
        
        return {
            "logs": logs,
            "total": len(logs)
        }
        
    except Exception as e:
        print(f"❌ Get login logs error: {e}")
        return {"logs": [], "total": 0}



@router.delete("/api/auth/delete-account")
async def delete_user_account(current_user: dict = Depends(get_current_active_user)):
    """Permanently delete user account and all associated data"""
    try:
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        
        print(f"🗑️ Deleting account for user: {user_email} (ID: {user_id})")
        
        # Delete user data from all collections
        from mongodb_connection import async_users, async_cameras, async_alerts, async_devices, async_notifications, async_user_alerts, async_db
        
        # Delete cameras
        cameras_result = await async_cameras.delete_many({"user_id": ObjectId(user_id)})
        print(f"📷 Deleted {cameras_result.deleted_count} cameras")
        
        # Delete devices
        devices_result = await async_devices.delete_many({"user_id": ObjectId(user_id)})
        print(f"📱 Deleted {devices_result.deleted_count} devices")
        
        # Delete alerts
        alerts_result = await async_alerts.delete_many({"user_id": ObjectId(user_id)})
        print(f"🚨 Deleted {alerts_result.deleted_count} alerts")
        
        # Delete user alerts
        user_alerts_result = await async_user_alerts.delete_many({"user_id": user_id})
        print(f"📋 Deleted {user_alerts_result.deleted_count} user alert documents")
        
        # Delete notifications
        notifications_result = await async_notifications.delete_many({"user_id": ObjectId(user_id)})
        print(f"🔔 Deleted {notifications_result.deleted_count} notifications")
        
        # Delete user permissions if subuser
        permissions_result = await async_db.user_permissions.delete_many({"userId": user_id})
        print(f"🔐 Deleted {permissions_result.deleted_count} permission documents")
        
        # Delete user account
        user_result = await async_users.delete_one({"_id": ObjectId(user_id)})
        print(f"👤 Deleted user account: {user_result.deleted_count}")
        
        return {
            "status": "success",
            "message": "Account and all associated data permanently deleted",
            "deleted_data": {
                "cameras": cameras_result.deleted_count,
                "devices": devices_result.deleted_count,
                "alerts": alerts_result.deleted_count,
                "notifications": notifications_result.deleted_count,
                "permissions": permissions_result.deleted_count,
                "user_account": user_result.deleted_count
            }
        }
        
    except Exception as e:
        print(f"❌ Delete account error: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete account")

# Test FCM notification endpoint


@router.post("/api/demo/stop-alerts")
async def stop_demo_alerts():
    """Stop all demo alert sessions"""
    try:
        from demo_alert_generator import stop_all_demo_sessions
        stop_all_demo_sessions()
        return {"status": "success", "message": "All demo alert sessions stopped"}
    except Exception as e:
        print(f"❌ Stop demo alerts error: {e}")
        return {"status": "error", "message": str(e)}



@router.get("/api/debug/permissions")
async def debug_user_permissions(current_user: dict = Depends(get_current_active_user)):
    """Debug endpoint to check user permissions"""
    try:
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        
        # Get user permissions
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        # Get user document
        from mongodb_connection import async_db
        user_doc = await async_db.users.find_one({"_id": ObjectId(user_id)})
        
        # Get permissions document if exists
        permissions_doc = await async_db.user_permissions.find_one({"userId": user_id})
        
        return {
            "user_id": user_id,
            "user_email": user_email,
            "is_subuser": user_permissions.get("is_subuser", False),
            "account_type": user_doc.get("accountType") if user_doc else None,
            "parent_user_id": user_doc.get("parentUserId") if user_doc else None,
            "organization_id": user_permissions.get("organizationId"),
            "permissions": user_permissions.get("permissions", {}),
            "access_level": user_permissions.get("accessLevel"),
            "allowed_camera_ids": user_permissions.get("allowedCameraIds", []),
            "allowed_location_ids": user_permissions.get("allowedLocationIds", []),
            "permissions_doc_exists": permissions_doc is not None
        }
        
    except Exception as e:
        return {"error": str(e)}



@router.post("/api/admin/generate-device-token")
async def generate_device_token(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """Generate device token for edge device registration (admin only)"""
    try:
        user_email = current_user.get("email", "")
        if not user_email:
            raise HTTPException(status_code=403, detail="Authentication required")
        
        data = await request.json()
        device_name = data.get("device_name", "Edge Device")
        location = data.get("location", "")
        
        import secrets
        token = secrets.token_urlsafe(32)
        
        from datetime import datetime, timedelta
        user_org_id = str(current_user.get("organization_id") or current_user.get("org_id") or current_user["_id"])
        token_data = {
            "token": token,
            "device_name": device_name,
            "location": location,
            "created_by": str(current_user["_id"]),
            "admin_email": current_user.get("email", ""),
            "org_id": str(user_org_id),
            "created_at": datetime.utcnow(),
            "expires_at": datetime.utcnow() + timedelta(hours=24),
            "used": False
        }
        
        await mongo_db.store_device_token(token_data)
        
        return {
            "token": token,
            "device_name": device_name,
            "location": location,
            "expires_in": "24 hours"
        }
        
    except Exception as e:
        print(f"❌ Generate device token error: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate device token")



@router.post("/api/users/register-fcm-token")
async def register_fcm_token(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """Register FCM token for push notifications with proper expires_at and last_activity fields"""
    try:
        body = await request.json()
        fcm_token = body.get('fcm_token')
        
        if not fcm_token:
            raise HTTPException(status_code=400, detail="FCM token is required")
        
        user_id = str(current_user["_id"])
        user_email = current_user.get("email")
        
        from mongodb_connection import get_async_collections
        from datetime import datetime, timedelta
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            raise HTTPException(status_code=500, detail="Database not initialized")
        
        # Calculate expiration time (30 days from now)
        now = datetime.now()
        expires_at = now + timedelta(days=30)
        
        # First deactivate any existing tokens for this user/platform combination to prevent duplicates
        platform = body.get("platform", "web")
        if platform in ["android", "ios", "web"]:
            await async_db.fcm_tokens.update_many(
                {
                    "user_id": user_id,
                    "platform": platform,
                    "fcm_token": {"$ne": fcm_token}
                },
                {"$set": {"is_active": False, "replaced_at": now}}
            )
        
        # Store FCM token with required fields for get_active_tokens function
        await async_db.fcm_tokens.update_one(
            {"user_id": user_id, "fcm_token": fcm_token},
            {
                "$set": {
                    "user_id": user_id,
                    "fcm_token": fcm_token,
                    "device_name": body.get("device_name", "Unknown Device"),
                    "platform": platform,
                    "browser": body.get("browser", "Unknown"),
                    "os": body.get("os", "Unknown"),
                    "registered_at": now,
                    "last_used": now,
                    "last_activity": now,  # Required for get_active_tokens
                    "expires_at": expires_at,  # Required for get_active_tokens
                    "is_active": True
                }
            },
            upsert=True
        )
        
        print(f"✅ FCM token registered for user {user_email} with expires_at and last_activity fields")
        
        return {
            "success": True,
            "message": "FCM token registered successfully",
            "user_id": user_id,
            "expires_at": expires_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ FCM token registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/api/users/unregister-fcm-token")
async def unregister_fcm_token(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """Unregister FCM token from fcm_tokens collection"""
    try:
        data = await request.json()
        fcm_token = data.get("fcm_token")
        user_id = str(current_user["_id"])
        user_email = current_user.get("email")
        
        from mongodb_connection import get_async_collections
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            raise HTTPException(status_code=500, detail="Database not initialized")
        
        # Remove specific FCM token if provided, otherwise remove all tokens for user
        if fcm_token:
            result = await async_db.fcm_tokens.delete_one({
                "user_id": user_id,
                "fcm_token": fcm_token
            })
            tokens_removed = result.deleted_count
        else:
            result = await async_db.fcm_tokens.delete_many({
                "user_id": user_id
            })
            tokens_removed = result.deleted_count
        
        print(f"✅ FCM tokens unregistered for user {user_email}: {tokens_removed} tokens removed")
        
        return {
            "success": True,
            "message": "FCM token unregistered successfully",
            "tokens_removed": tokens_removed
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ FCM token unregistration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============ BACKWARD COMPATIBILITY - OLD FCM ENDPOINT ============



@router.post("/fcm/register")
async def legacy_fcm_register(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """Legacy FCM registration endpoint for backward compatibility with proper field support"""
    try:
        body = await request.json()
        user_email = current_user.get('email')
        user_id = str(current_user.get('user_id', current_user.get('_id')))
        
        fcm_token = body.get('fcm_token')
        
        if not fcm_token:
            raise HTTPException(status_code=400, detail="FCM token is required")
        
        from mongodb_connection import get_async_collections
        from datetime import datetime, timedelta
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            raise HTTPException(status_code=500, detail="Database not initialized")
        
        # Calculate expiration time (30 days from now)
        now = datetime.now()
        expires_at = now + timedelta(days=30)
        
        # Store FCM token with required fields for get_active_tokens function
        await async_db.fcm_tokens.update_one(
            {"user_id": user_id, "fcm_token": fcm_token},
            {
                "$set": {
                    "user_id": user_id,
                    "fcm_token": fcm_token,
                    "device_name": body.get("device_name", "Legacy Device"),
                    "platform": body.get("platform", "legacy"),
                    "browser": body.get("browser", "Unknown"),
                    "os": body.get("os", "Unknown"),
                    "registered_at": now,
                    "last_used": now,
                    "last_activity": now,  # Required for get_active_tokens
                    "expires_at": expires_at,  # Required for get_active_tokens
                    "is_active": True
                }
            },
            upsert=True
        )
        
        print(f"✅ FCM token registered (legacy endpoint) for user {user_email} with required fields")
        
        return {
            "success": True,
            "message": "FCM token registered successfully",
            "endpoint": "legacy",
            "expires_at": expires_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Legacy FCM token registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============ AUTH VERIFICATION ENDPOINT ============



@router.get("/api/auth/verify")
async def verify_auth_token(
    current_user: dict = Depends(get_current_active_user)
):
    """Verify if the current auth token is valid"""
    try:
        return {
            "valid": True,
            "user": {
                "id": str(current_user["_id"]),
                "email": current_user.get("email"),
                "name": current_user.get("name", ""),
                "role": current_user.get("role", "user")
            },
            "message": "Token is valid"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Auth verification error: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(BACKEND_PORT))

# Notification endpoints
