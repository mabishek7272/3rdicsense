from fastapi import FastAPI, HTTPException, Request, Depends, status, BackgroundTasks, WebSocket, WebSocketDisconnect
import asyncio
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer
from typing import Dict, Any, List
from datetime import datetime, timedelta
import os
import base64
import time
import requests
import json
import bcrypt
import queue
from dotenv import load_dotenv
from urllib.parse import quote
from jose import JWTError, jwt

# Load environment variables
load_dotenv('.env.production')

# Environment configuration
BACKEND_HOST = os.getenv('BACKEND_HOST', '127.0.0.1')
BACKEND_PORT = os.getenv('BACKEND_PORT', '8006')
FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:3000')
UNIFIED_DETECTION_ENDPOINT = os.getenv('UNIFIED_DETECTION_ENDPOINT', 'http://localhost:8007')

print(f"Backend starting on {BACKEND_HOST}:{BACKEND_PORT}")
print(f"Frontend URL: {FRONTEND_URL}")
print(f"Detection endpoint: {UNIFIED_DETECTION_ENDPOINT}")

# Import MongoDB modules
from mongodb_database import MongoDatabase
from datetime import datetime
from mongodb_auth import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES, SECRET_KEY, ALGORITHM
from notification_system import notification_system
from permission_middleware import PermissionMiddleware, require_camera_permission, require_alert_permission
from edge_api import router as edge_router
from edge_proxy_handler import edge_proxy_handler
# Import enhanced services
from usecase_registry import usecase_router, crm_router, usecase_service

# Create MongoDB instance
mongo_db = MongoDatabase()

# OAuth2 scheme for JWT tokens
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme)):
    """Get current user from JWT token"""
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Check if token is valid format
        if not token or len(token.split('.')) != 3:
            print(f"❌ Invalid token format: {token[:50] if token else 'None'}...")
            raise credentials_exception
        
        # Decode JWT token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        
        if email is None:
            print(f"❌ No email in token payload: {payload}")
            raise credentials_exception
        
        # Get user from MongoDB with fresh data
        user = await mongo_db.get_user_by_email(email)
        
        if user is None:
            print(f"❌ User not found: {email}")
            raise credentials_exception
        
        # Ensure we have the latest subscription_status from database
        from mongodb_connection import get_async_collections
        collections = get_async_collections()
        async_db = collections.get('async_db')
        if async_db is not None:
            fresh_user = await async_db.users.find_one({"_id": user["_id"]})
            if fresh_user:
                user["subscription_status"] = fresh_user.get("subscription_status", "trial")
            
        return user
        
    except JWTError as e:
        print(f"❌ JWT decode error: {e} | Token: {token[:50] if token else 'None'}...")
        raise credentials_exception
    except Exception as e:
        print(f"❌ Auth error: {e}")
        raise credentials_exception

async def get_current_active_user(current_user: dict = Depends(get_current_user)):
    """Get current active user with suspension check"""
    if not current_user.get("is_active", True):
        raise HTTPException(status_code=400, detail="Inactive user")
    
    # Check subscription status for suspended accounts
    subscription_status = current_user.get("subscription_status", "trial")
    if subscription_status == "suspended":
        raise HTTPException(status_code=403, detail="Account suspended. Please contact support.")
    
    return current_user

# Global frame counter for stats
frame_count = 0
from schemas import UserCreate, UserLogin, UserResponse, Token
from bson import ObjectId
from email_camera_storage import store_user_camera, get_user_cameras, get_user_camera, update_camera_status, get_camera_stats



# Import detection models
try:
    from detection_models_fixed import detection_manager
    print("✅ Fixed detection models loaded successfully")
    if detection_manager:
        available_models = detection_manager.get_available_models()
        print(f"✅ Available models: {available_models}")
        if 'parking_analysis' in available_models:
            print("✅ Parking analysis model is available")
        else:
            print("⚠️ Parking analysis model not found in available models")
    else:
        print("❌ Detection manager is None")
except ImportError as e:
    print(f"❌ Fixed detection models not available: {e}")
    try:
        from detection_models import detection_manager
        print("⚠️ Fallback to original detection models")
    except:
        detection_manager = None
except Exception as e:
    print(f"❌ Detection models error: {e}")
    detection_manager = None

app = FastAPI(title="C.SENSE Authentication Service")

# CORS configuration — must be added before any routes/middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "https://csense.airivu.in",
        "http://csense.airivu.in",
        "https://103.118.158.92",
        "http://103.118.158.92",
        "http://103.118.158.92:3000",
        "http://103.118.158.92:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def subscription_middleware(request: Request, call_next):
    """Check subscription status for detection endpoints"""
    if request.url.path.startswith("/api/detection/") or request.url.path.startswith("/detect"):
        try:
            # Extract user from request
            auth_header = request.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                token = auth_header.split(" ")[1]
                from mongodb_auth import get_current_user_from_token
                user = await get_current_user_from_token(token)
                if user:
                    user_id = str(user["_id"])
                    # Check subscription status
                    from mongodb_connection import get_async_collections
                    collections = get_async_collections()
                    async_db = collections.get('async_db')
                    user_doc = await async_db.users.find_one({"_id": ObjectId(user_id)})
                    if user_doc:
                        subscription_status = user_doc.get("subscription_status", "trial")
                        if subscription_status == "suspended":
                            from fastapi.responses import JSONResponse
                            return JSONResponse(
                                {"error": "Account suspended. Please contact support."},
                                status_code=403
                            )
        except Exception as e:
            print(f"⚠️ Subscription check error: {e}")
    
    return await call_next(request)

from routers.auth import router as auth_router
app.include_router(auth_router)
from routers.users import router as users_router
app.include_router(users_router)
from routers.cameras import router as cameras_router
app.include_router(cameras_router)
from routers.notifications import router as notifications_router
app.include_router(notifications_router)
from routers.management import router as management_router
app.include_router(management_router)
from routers.detection import router as detection_router
app.include_router(detection_router)
from routers.edge import router as edge_router_new
app.include_router(edge_router_new)
from routers.parking import router as parking_router
app.include_router(parking_router)
from routers.misc import router as misc_router
app.include_router(misc_router)

# Include edge device router
app.include_router(edge_router)

# Include enhanced routers
app.include_router(usecase_router)
app.include_router(crm_router)

# Include notification router
from notification_api import notification_router
app.include_router(notification_router)

# Include optimized alert API
from alert_api_optimized import router as alert_api_router
app.include_router(alert_api_router)

# Detection orchestrator removed - using detection_manager instead

# Include parking analytics router
try:
    from services.parking_analytics_api import router as parking_analytics_router
    app.include_router(parking_analytics_router)
    print("✅ Parking analytics API routes included")
except Exception as e:
    print(f"⚠️ Failed to include parking analytics API: {e}")

# Debug endpoint to check database contents
@app.on_event("startup")
async def startup_event():
    """Initialize async components on startup"""
    try:
        print("🚀 Initializing startup components...")
        
        # Initialize default use cases using new service
        try:
            from usecase_service import usecase_service
            default_usecases = usecase_service.get_default_usecases()
            print(f"✅ Default use cases available: {len(default_usecases)}")
        except Exception as usecase_error:
            print(f"⚠️ Use case service initialization error: {usecase_error}")

        
        # Initialize async MongoDB client first
        from mongodb_connection import initialize_async_client
        initialize_async_client()
        print("✅ Async MongoDB client initialized")
        
        # Test the connection properly in async context
        try:
            from mongodb_connection import test_async_connection
            connection_ok = await test_async_connection()
            if not connection_ok:
                print("❌ MongoDB connection test failed")
        except Exception as test_error:
            print(f"❌ MongoDB connection test failed: {test_error}")
        
        # Initialize FCM service and TTL index
        try:
            from fcm_notification_service import fcm_service
            print("✅ FCM service imported and initialized")
            
            # Create TTL index for automatic FCM token cleanup
            collections = get_async_collections()
            async_db = collections.get('async_db')
            if async_db:
                await async_db.fcm_tokens.create_index("expires_at", expireAfterSeconds=0)
                print("✅ FCM TTL index created for automatic cleanup")
        except Exception as fcm_error:
            print(f"⚠️ FCM service initialization error: {fcm_error}")
        
        # Initialize edge device collections
        await mongo_db.create_edge_device_tables()
        print("✅ Edge device collections initialized")
        
        # Initialize parking database
        try:
            from services.parking_database import init_parking_database
            await init_parking_database(mongo_db)
            print("✅ Parking database initialized")
        except Exception as parking_error:
            print(f"⚠️ Parking database initialization error: {parking_error}")
        
        # Restore active detections from database
        await restore_active_detections()
        print("✅ Active detections restored")
        
        # Initialize database optimization
        try:
            from database_optimization import init_database_optimization
            await init_database_optimization()
            print("✅ Database optimization completed")
        except Exception as opt_error:
            print(f"⚠️ Database optimization error: {opt_error}")
        
        # Parking optimization will be handled by detection service
        
        print("✅ Startup initialization completed")
        print(f"🔄 Auto-recovery enabled: Detection service monitoring active")
        print(f"⏰ Crowd detection configured for 2-minute intervals (120 seconds)")
        print(f"🅿️ Parking analysis configured for 2-minute intervals (120 seconds)")
        print(f"🚗 Parking management: Use assign_camera_detection() with detection_type: 'parking-analysis'")
        print(f"🧠 Memory management enabled for detection service stability")
    except Exception as e:
        print(f"❌ Startup initialization error: {e}")

# Folder to save snapshots
SNAPSHOT_DIR = "snapshots"
os.makedirs(SNAPSHOT_DIR, exist_ok=True)

# Helper function for usecase handling
def _get_primary_usecase(camera):
    """Get primary usecase from assigned_usecase array or fallback"""
    assigned_usecases = camera.get("assigned_usecase", [])
    
    # Handle legacy single string values
    if isinstance(assigned_usecases, str):
        assigned_usecases = [assigned_usecases] if assigned_usecases not in ["none", ""] else []
    
    return assigned_usecases[0] if assigned_usecases else camera.get("usecase", "general")

# Global variables for detection management - MULTIPLE DETECTIONS SUPPORT
active_detections: Dict[str, Dict[str, dict]] = {}  # camera_id -> {detection_type: detection_info}
# user_alert_connections removed - FCM only mode
active_http_streams: Dict[str, bool] = {}  # camera_id -> active status
user_stopped_streams: Dict[str, float] = {}  # camera_id -> timestamp of user stop

# Enhanced alert sending with FCM support
async def send_fcm_alert(user_id: str, alert_data: dict):
    """Send FCM notification to all user devices"""
    try:
        from mongodb_connection import async_db
        from fcm_notification_service import fcm_service
        
        # Get active, non-expired FCM tokens
        from fcm_token_cleanup import get_active_tokens
        tokens = await get_active_tokens(user_id)
        
        if tokens:
            # Send FCM notification with user_id for automatic cleanup
            result = await fcm_service.send_alert_notification(tokens, alert_data, user_id)
            print(f"✅ FCM alert sent to {len(tokens)} devices for user {user_id}")
            return result
        else:
            print(f"⚠️ No FCM tokens found for user {user_id}")
            return {"success_count": 0, "failure_count": 0}
        
    except Exception as e:
        print(f"❌ FCM alert error: {e}")
        return {"success_count": 0, "failure_count": 0}

# Helper function to send real-time alerts via FCM only
async def send_real_time_alert(user_email: str, alert_data: dict):
    """Send alert via FCM only - WebSocket removed to prevent duplicates"""
    
    # Send FCM notification only (WebSocket removed to prevent duplicates)
    try:
        # Get user by email to find user_id
        user = await mongo_db.get_user_by_email(user_email)
        if user:
            user_id = str(user["_id"])
            # Ensure alert_data has alert_id before sending FCM
            if "alert_id" not in alert_data:
                import time
                alert_data["alert_id"] = f"alert_{int(time.time() * 1000)}"
            fcm_result = await send_fcm_alert(user_id, alert_data)
            
            if fcm_result.get("success_count", 0) > 0:
                print(f"✅ FCM notification sent to user {user_email}")
            else:
                print(f"⚠️ FCM notification failed for user {user_email}")
    
    except Exception as e:
        print(f"❌ FCM alert error: {e}")

# Helper function to update camera status safely
def update_camera_status_safe(camera_id: str, is_online: bool, reason: str = "unknown"):
    """Thread-safe camera status update using synchronous MongoDB with reason tracking"""
    try:
        import pymongo
        from bson import ObjectId
        from datetime import datetime
        import time
        
        # Only update to offline if it's an actual error, not user-initiated stop
        if not is_online and reason in ["user_stop", "normal_stop", "user_initiated"]:
            print(f"⏭️ Skipping offline update for camera {camera_id} - reason: {reason}")
            return
        
        # Check if this is HTTP stream cleanup after user stop (within 10 seconds)
        if not is_online and reason == "stream_error":
            if camera_id in user_stopped_streams:
                time_since_stop = time.time() - user_stopped_streams[camera_id]
                if time_since_stop < 10:  # Within 10 seconds of user stop
                    print(f"🚫 Skipping HTTP cleanup status update for camera {camera_id} - user stopped {time_since_stop:.1f}s ago")
                    return
                else:
                    # Clean up old entries
                    del user_stopped_streams[camera_id]
        
        # Use synchronous MongoDB connection to avoid event loop conflicts
        MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017/csense_production_db')
        DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')
        
        client = pymongo.MongoClient(MONGODB_URL, serverSelectionTimeoutMS=2000)
        db = client[DATABASE_NAME]
        
        result = db.cameras.update_one(
            {"_id": ObjectId(camera_id)},
            {"$set": {
                "is_online": is_online,
                "updated_at": datetime.now(),
                "last_status_reason": reason
            }}
        )
        
        client.close()
        
        status_text = "online" if is_online else "offline"
        if result.modified_count > 0:
            print(f"✅ Camera {camera_id} status updated to {status_text} (reason: {reason})")
        
    except Exception as e:
        print(f"⚠️ Camera status update error for {camera_id}: {e}")

async def check_detection_service_health():
    """Check if detection service is ready"""
    try:
        response = requests.get(f"{UNIFIED_DETECTION_ENDPOINT}/health", timeout=2)
        return response.status_code == 200
    except:
        return False

async def wait_for_detection_service():
    """Wait for detection service to be ready with exponential backoff"""
    for attempt in range(10):  # Max 10 attempts
        if await check_detection_service_health():
            return True
        wait_time = min(2 ** attempt, 30)  # 1s, 2s, 4s, 8s, 16s, 30s...
        print(f"⏳ Detection service not ready, waiting {wait_time}s (attempt {attempt + 1}/10)")
        await asyncio.sleep(wait_time)
    return False

async def restore_active_detections():
    """Restore active detections from database on startup with health check"""
    try:
        if os.getenv('SKIP_DETECTION_RESTORE', 'false').lower() == 'true':
            print("⚠️ SKIP_DETECTION_RESTORE=true, skipping detection restoration in local run")
            return

        print("🔄 Waiting for detection service to be ready...")
        if not await wait_for_detection_service():
            print("⚠️ Detection service not ready, skipping restoration")
            return
        
        print("✅ Detection service ready, starting restoration")
        
        from mongodb_connection import get_async_collections
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            print("❌ Database not initialized for restoration")
            return
        
        cameras_cursor = async_db.cameras.find({
            "$or": [
                {"active_usecase": {"$exists": True, "$ne": [], "$ne": ["none"]}},
                {"detection_active": True}
            ]
        })
        
        restored_count = 0
        async for camera in cameras_cursor:
            camera_id = str(camera["_id"])
            # Use active_usecase instead of assigned_usecase for restoration
            active_usecases = camera.get("active_usecase", [])
            
            # Handle legacy single string values
            if isinstance(active_usecases, str):
                active_usecases = [active_usecases] if active_usecases not in ["none", ""] else []
            
            rtsp_url = camera.get("rtsp_url")
            user_id = str(camera.get("user_id"))
            
            if active_usecases and rtsp_url and rtsp_url != "None":
                user = await async_db.users.find_one({"_id": ObjectId(user_id)})
                if user:
                    user_email = user["email"]
                    # Restore ALL active detections
                    for detection_type in active_usecases:
                        from routers.cameras import start_camera_detection
                        result = await start_camera_detection(camera_id, detection_type, rtsp_url, user_email)
                        if result and result.get('success'):
                            restored_count += 1
                            print(f"✅ Restored detection for camera {camera_id}: {detection_type}")
        
        print(f"🔄 Restored {restored_count} active detections")
        
    except Exception as e:
        print(f"❌ Error restoring detections: {e}")

async def check_and_restore_missing_detections():
    """Check for missing detections and restore them"""
    try:
        print("🔍 Checking for missing detections...")
        
        from mongodb_connection import get_async_collections
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            print("❌ Database not initialized for detection check")
            return
        
        # Get cameras that should have active detection
        cameras_cursor = async_db.cameras.find({
            "$or": [
                {"active_usecase": {"$exists": True, "$ne": [], "$ne": ["none"]}},
                {"detection_active": True}
            ]
        })
        
        restored_count = 0
        async for camera in cameras_cursor:
            camera_id = str(camera["_id"])
            active_usecases = camera.get("active_usecase", [])
            
            # Handle legacy single string values
            if isinstance(active_usecases, str):
                active_usecases = [active_usecases] if active_usecases not in ["none", ""] else []
            
            # Check if detection is missing in memory but should be active
            if active_usecases and camera_id not in active_detections:
                rtsp_url = camera.get("rtsp_url")
                user_id = str(camera.get("user_id"))
                
                if rtsp_url and rtsp_url != "None":
                    user = await async_db.users.find_one({"_id": ObjectId(user_id)})
                    if user:
                        user_email = user["email"]
                        # Restore missing detections
                        for detection_type in active_usecases:
                            from routers.cameras import start_camera_detection
                            result = await start_camera_detection(camera_id, detection_type, rtsp_url, user_email)
                            if result and result.get('success'):
                                restored_count += 1
                                print(f"🔄 Restored missing detection for camera {camera_id}: {detection_type}")
        
        print(f"🔄 Restored {restored_count} missing detections")
        
    except Exception as e:
        print(f"❌ Error checking missing detections: {e}")

# Helper function to send alerts to all authorized users (including subusers)
async def send_alert_to_authorized_users(camera_id: str, alert_data: dict):
    """Send alert to all users with access to this camera (main user + subusers)"""
    try:
        from mongodb_connection import get_async_collections
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        # Get camera to find owner
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            print(f"❌ Camera {camera_id} not found for alert distribution")
            return
        
        camera_user_id = str(camera.get("user_id"))
        
        # 1. Send to main user (camera owner)
        main_user = await async_db.users.find_one({"_id": ObjectId(camera_user_id)})
        if main_user:
            await send_real_time_alert(main_user["email"], alert_data)
            print(f"✅ Alert sent to main user: {main_user['email']}")
        
        # 2. Send to all subusers with parentUserId matching camera owner
        subusers_cursor = async_db.users.find({
            "parentUserId": camera_user_id,
            "accountType": "child",
            "isActive": True
        })
        
        subuser_count = 0
        async for subuser in subusers_cursor:
            if subuser and subuser.get("isActive", True):
                await send_real_time_alert(subuser["email"], alert_data)
                subuser_count += 1
                print(f"✅ Alert sent to subuser: {subuser['email']}")
        
        print(f"📢 Alert distributed to 1 main user + {subuser_count} subusers for camera {camera_id}")
        
    except Exception as e:
        print(f"❌ Error distributing alert to authorized users: {e}")

async def process_edge_alert(alert_data: dict, camera: dict):
    """Process detection alert from edge device with proper error handling"""
    try:
        from mongodb_connection import get_async_collections
        import base64
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        async_user_alerts = collections.get('async_user_alerts')
        
        if async_db is None or async_user_alerts is None:
            print("❌ Database collections not initialized for edge alert processing")
            return
        
        print(f"🚨 Processing edge alert: {alert_data.get('alert_id', 'unknown')} from camera {camera.get('name', 'unknown')}")
        
        # Save base64 image to file if present
        image_url = None
        base64_image = alert_data.get('base64_image') or alert_data.get('image')
        if base64_image:
            try:
                # Remove data URL prefix if present
                if base64_image.startswith('data:image'):
                    base64_image = base64_image.split(',')[1]
                
                image_data = base64.b64decode(base64_image)
                timestamp_clean = str(int(time.time() * 1000))
                filename = f"{alert_data.get('type_field', alert_data.get('type', 'alert'))}_{timestamp_clean}_{camera['_id']}.jpg"
                filepath = os.path.join(SNAPSHOT_DIR, filename)
                
                with open(filepath, 'wb') as f:
                    f.write(image_data)
                image_url = f"https://csense.airivu.in/snapshots/{filename}"
                print(f"🖼️ Alert image saved: {filename} ({len(image_data)} bytes)")
            except Exception as e:
                print(f"❌ Failed to save alert image: {e}")
        
        # Get user ID from camera
        user_id = str(camera.get('user_id', ''))
        if not user_id:
            print(f"⚠️ No user_id found for camera {camera.get('_id')}")
            return
        
        # Ensure alert_id is always present and unique
        alert_id = alert_data.get('alert_id')
        if not alert_id:
            alert_id = f"alert_{int(time.time() * 1000)}"
        
        # Create alert document
        alert_doc = {
            "alert_id": str(alert_id),
            "camera_id": str(camera['_id']),
            "camera_name": alert_data.get('camera_name', camera.get('name', 'Unknown Camera')),
            "usecase": alert_data.get('usecase', 'general'),
            "type": alert_data.get('type_field', alert_data.get('type', 'unknown')),
            "message": alert_data.get('message', 'Detection alert'),
            "confidence": float(alert_data.get('confidence', 0)),
            "timestamp": alert_data.get('timestamp', datetime.utcnow().isoformat() + 'Z'),
            "location": alert_data.get('location', camera.get('location', 'Unknown Location')),
            "priority": alert_data.get('priority', 'medium'),
            "status": "unread",
            "read": False,
            "has_image": bool(image_url)
        }
        
        if image_url:
            alert_doc["image_url"] = image_url
            alert_doc["has_image"] = True
        else:
            alert_doc["has_image"] = False
        
        # Store in user-grouped alerts collection
        try:
            user_alerts_doc = await async_user_alerts.find_one({"user_id": user_id})
            
            if user_alerts_doc:
                # Add new alert to existing document
                await async_user_alerts.update_one(
                    {"user_id": user_id},
                    {
                        "$push": {"alerts": {"$each": [alert_doc], "$position": 0}},
                        "$inc": {"alert_count": 1},
                        "$set": {"last_updated": datetime.now()}
                    }
                )
            else:
                # Create new user alerts document
                new_doc = {
                    "user_id": user_id,
                    "alert_count": 1,
                    "alerts": [alert_doc],
                    "last_updated": datetime.now()
                }
                await async_user_alerts.insert_one(new_doc)
            
            print(f"✅ Edge alert stored for user {user_id}: {alert_doc['alert_id']}")
            
            # Send real-time notification to all authorized users (main user + subusers)
            await send_alert_to_authorized_users(str(camera['_id']), alert_doc)
            
        except Exception as db_error:
            print(f"❌ Database error storing edge alert: {db_error}")
            
    except Exception as e:
        print(f"❌ Error processing edge alert: {e}")
        import traceback
        print(f"❌ Full traceback: {traceback.format_exc()}")


# ============================================================
# All API routes are served by modular routers (see above).
# Routers registered: auth, users, cameras, notifications,
# management, detection, edge, parking, misc, notification_api,
# edge_router (legacy), usecase_router, crm_router
# ============================================================
