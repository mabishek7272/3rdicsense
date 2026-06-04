"""
services/shared.py
==================
Canonical shared state, configuration, and utility functions for the
CSense backend.  All routers import from here instead of referencing
module-level globals in main.py.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
import time
import base64
import asyncio
import requests
from datetime import datetime
from typing import Dict
from bson import ObjectId
from dotenv import load_dotenv

load_dotenv('.env.production')

# ---------------------------------------------------------------------------
# Configuration constants
# ---------------------------------------------------------------------------
BACKEND_HOST = os.getenv('BACKEND_HOST', '127.0.0.1')
BACKEND_PORT = os.getenv('BACKEND_PORT', '8006')
FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:3000')
UNIFIED_DETECTION_ENDPOINT = os.getenv('UNIFIED_DETECTION_ENDPOINT', 'http://localhost:8007')
SNAPSHOT_DIR = "snapshots"

os.makedirs(SNAPSHOT_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Shared in-memory state (module-level singletons)
# ---------------------------------------------------------------------------
# camera_id -> {detection_type: detection_info}
active_detections: Dict[str, Dict[str, dict]] = {}
# camera_id -> active status
active_http_streams: Dict[str, bool] = {}
# camera_id -> timestamp of user-initiated stop
user_stopped_streams: Dict[str, float] = {}

# ---------------------------------------------------------------------------
# Lazy-loaded MongoDB database helper
# ---------------------------------------------------------------------------
_mongo_db = None

def get_mongo_db():
    global _mongo_db
    if _mongo_db is None:
        from mongodb_database import MongoDatabase
        _mongo_db = MongoDatabase()
    return _mongo_db

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _get_primary_usecase(camera: dict) -> str:
    """Return the primary usecase string from a camera document."""
    assigned = camera.get("assigned_usecase", [])
    if isinstance(assigned, str):
        assigned = [assigned] if assigned not in ["none", ""] else []
    return assigned[0] if assigned else camera.get("usecase", "general")


def mask_rtsp_password(rtsp_url: str) -> str:
    """Replace RTSP password with *** for safe frontend display."""
    if not rtsp_url:
        return rtsp_url
    import re
    return re.sub(r'(rtsp://[^:]+:)[^@]+(@)', r'\1***\2', rtsp_url)


def update_camera_status_safe(camera_id: str, is_online: bool, reason: str = "unknown"):
    """Synchronous camera status update (thread-safe, for use in threads)."""
    try:
        import pymongo

        if not is_online and reason in ["user_stop", "normal_stop", "user_initiated"]:
            return

        if not is_online and reason == "stream_error":
            if camera_id in user_stopped_streams:
                if time.time() - user_stopped_streams[camera_id] < 10:
                    return
                del user_stopped_streams[camera_id]

        MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017/csense_production_db')
        DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')

        client = pymongo.MongoClient(MONGODB_URL, serverSelectionTimeoutMS=2000)
        db = client[DATABASE_NAME]
        db.cameras.update_one(
            {"_id": ObjectId(camera_id)},
            {"$set": {"is_online": is_online, "updated_at": datetime.now(),
                      "last_status_reason": reason}}
        )
        client.close()
    except Exception as e:
        print(f"⚠️ Camera status update error for {camera_id}: {e}")


# ---------------------------------------------------------------------------
# Async FCM / alert helpers
# ---------------------------------------------------------------------------

async def send_fcm_alert(user_id: str, alert_data: dict) -> dict:
    """Send FCM push notification to all user devices."""
    try:
        from fcm_token_cleanup import get_active_tokens
        from fcm_notification_service import fcm_service

        tokens = await get_active_tokens(user_id)
        if tokens:
            result = await fcm_service.send_alert_notification(tokens, alert_data, user_id)
            print(f"✅ FCM alert sent to {len(tokens)} devices for user {user_id}")
            return result
        print(f"⚠️ No FCM tokens for user {user_id}")
        return {"success_count": 0, "failure_count": 0}
    except Exception as e:
        print(f"❌ FCM alert error: {e}")
        return {"success_count": 0, "failure_count": 0}


async def send_real_time_alert(user_email: str, alert_data: dict):
    """Send alert via FCM only."""
    try:
        mongo_db = get_mongo_db()
        user = await mongo_db.get_user_by_email(user_email)
        if user:
            user_id = str(user["_id"])
            if "alert_id" not in alert_data:
                alert_data["alert_id"] = f"alert_{int(time.time() * 1000)}"
            await send_fcm_alert(user_id, alert_data)
    except Exception as e:
        print(f"❌ FCM alert error: {e}")


async def send_alert_to_authorized_users(camera_id: str, alert_data: dict):
    """Broadcast an alert to the camera owner and all their active subusers."""
    try:
        from mongodb_connection import get_async_collections
        mongo_db = get_mongo_db()

        collections = get_async_collections()
        async_db = collections.get('async_db')
        if async_db is None:
            return

        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            return

        camera_user_id = str(camera.get("user_id"))

        main_user = await async_db.users.find_one({"_id": ObjectId(camera_user_id)})
        if main_user:
            await send_real_time_alert(main_user["email"], alert_data)

        subuser_count = 0
        async for subuser in async_db.users.find(
            {"parentUserId": camera_user_id, "accountType": "child", "isActive": True}
        ):
            await send_real_time_alert(subuser["email"], alert_data)
            subuser_count += 1

        print(f"📢 Alert sent to 1 owner + {subuser_count} subusers for camera {camera_id}")
    except Exception as e:
        print(f"❌ Error distributing alert: {e}")


async def notify_edge_device_camera_deletion(device_id: str, edge_camera_id: str):
    """Notify edge device that a camera was deleted."""
    try:
        from edge_device_manager import get_edge_device_ws
        ws = get_edge_device_ws(device_id)
        if ws:
            import json
            await ws.send_json({"type": "camera_deleted", "camera_id": edge_camera_id})
    except Exception as e:
        print(f"⚠️ Edge camera deletion notification failed: {e}")


# ---------------------------------------------------------------------------
# Detection service health / restore
# ---------------------------------------------------------------------------

async def check_detection_service_health() -> bool:
    try:
        r = requests.get(f"{UNIFIED_DETECTION_ENDPOINT}/health", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


async def wait_for_detection_service() -> bool:
    for attempt in range(10):
        if await check_detection_service_health():
            return True
        wait = min(2 ** attempt, 30)
        print(f"⏳ Detection service not ready, retrying in {wait}s ({attempt+1}/10)")
        await asyncio.sleep(wait)
    return False


async def restore_active_detections():
    """Restore all active detections from MongoDB on startup."""
    try:
        if os.getenv('SKIP_DETECTION_RESTORE', 'false').lower() == 'true':
            print("⚠️ SKIP_DETECTION_RESTORE=true, skipping.")
            return

        if not await wait_for_detection_service():
            print("⚠️ Detection service unavailable; skipping restore.")
            return

        from mongodb_connection import get_async_collections
        collections = get_async_collections()
        async_db = collections.get('async_db')
        if async_db is None:
            return

        restored = 0
        async for camera in async_db.cameras.find({
            "$or": [
                {"active_usecase": {"$exists": True, "$ne": [], "$ne": ["none"]}},
                {"detection_active": True}
            ]
        }):
            camera_id = str(camera["_id"])
            active_usecases = camera.get("active_usecase", [])
            if isinstance(active_usecases, str):
                active_usecases = [active_usecases] if active_usecases not in ["none", ""] else []

            rtsp_url = camera.get("rtsp_url")
            user_id = str(camera.get("user_id"))

            if active_usecases and rtsp_url and rtsp_url != "None":
                user = await async_db.users.find_one({"_id": ObjectId(user_id)})
                if user:
                    from services.camera_service import start_camera_detection
                    for det in active_usecases:
                        result = await start_camera_detection(camera_id, det, rtsp_url, user["email"])
                        if result and result.get('success'):
                            restored += 1

        print(f"🔄 Restored {restored} active detections.")
    except Exception as e:
        print(f"❌ Error restoring detections: {e}")


async def check_and_restore_missing_detections():
    """Check and restore any detections that dropped out of memory."""
    try:
        from mongodb_connection import get_async_collections
        collections = get_async_collections()
        async_db = collections.get('async_db')
        if async_db is None:
            return

        restored = 0
        async for camera in async_db.cameras.find({
            "$or": [
                {"active_usecase": {"$exists": True, "$ne": [], "$ne": ["none"]}},
                {"detection_active": True}
            ]
        }):
            camera_id = str(camera["_id"])
            active_usecases = camera.get("active_usecase", [])
            if isinstance(active_usecases, str):
                active_usecases = [active_usecases] if active_usecases not in ["none", ""] else []

            if active_usecases and camera_id not in active_detections:
                rtsp_url = camera.get("rtsp_url")
                user_id = str(camera.get("user_id"))
                if rtsp_url and rtsp_url != "None":
                    user = await async_db.users.find_one({"_id": ObjectId(user_id)})
                    if user:
                        from services.camera_service import start_camera_detection
                        for det in active_usecases:
                            result = await start_camera_detection(camera_id, det, rtsp_url, user["email"])
                            if result and result.get('success'):
                                restored += 1
        print(f"🔄 Restored {restored} missing detections.")
    except Exception as e:
        print(f"❌ Error in check_and_restore: {e}")
