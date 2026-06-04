import time
import requests
import json
from datetime import datetime
from bson import ObjectId
from typing import Dict, List, Optional
import os

# Import shared state
from services.shared import (
    active_detections, 
    user_stopped_streams,
)

# create_access_token lives in mongodb_auth, not services.shared
from mongodb_auth import create_access_token


# Global storage for edge device WebSocket connections (moved from cameras.py)
edge_websockets = {}
edge_device_status = {}

def is_edge_device_connected(device_id: str) -> bool:
    return device_id in edge_websockets and edge_websockets[device_id] is not None

async def wait_for_edge_device_reconnection(device_id: str, timeout: int = 30) -> bool:
    import asyncio
    start_time = time.time()
    while (time.time() - start_time) < timeout:
        if is_edge_device_connected(device_id):
            return True
        await asyncio.sleep(1)
    return False

async def request_edge_stream(device_id: str, camera_id: str, edge_camera_id: str):
    try:
        if not is_edge_device_connected(device_id):
            reconnected = await wait_for_edge_device_reconnection(device_id, timeout=30)
            if not reconnected:
                return False
        
        websocket = edge_websockets[device_id]
        await websocket.send_text(json.dumps({
            "type": "start_stream",
            "camera_id": edge_camera_id,
            "stream_id": f"{device_id}_{edge_camera_id}",
            "timestamp": datetime.now().isoformat()
        }))
        return True
    except Exception as e:
        print(f"❌ Error requesting edge stream: {e}")
        return False

async def stop_edge_stream(device_id: str, edge_camera_id: str):
    try:
        if not is_edge_device_connected(device_id):
            reconnected = await wait_for_edge_device_reconnection(device_id, timeout=15)
            if not reconnected:
                return False
        
        websocket = edge_websockets[device_id]
        await websocket.send_text(json.dumps({
            "type": "stop_stream",
            "camera_id": edge_camera_id,
            "stream_id": f"{device_id}_{edge_camera_id}",
            "timestamp": datetime.now().isoformat()
        }))
        return True
    except Exception as e:
        print(f"❌ Error stopping edge stream: {e}")
        return False

async def start_individual_detection(camera_id: str, detection_type: str, rtsp_url: str, user_email: str, mongo_db=None):
    try:
        if not rtsp_url or rtsp_url == "None" or rtsp_url.strip() == "":
            return False
            
        callback_url = "https://csense.airivu.in/api/alerts/detection-callback"
        user_id = "unknown"
        if mongo_db:
            user = await mongo_db.get_user_by_email(user_email)
            if user:
                user_id = str(user["_id"])
        
        unique_stream_id = f"{camera_id}_{detection_type}"
        
        new_advanced_models = [
            "barista_analytics", "atm_face_cover", "ppe_hairnet_gloves", 
            "advanced_face_recognition", "harassment_detection"
        ]
        
        # Determine routing based on usecase
        # Map internal usecase ID to the wrapper detection type 
        type_mapping = {
            "barista_analytics": "barista-analytics",
            "atm_face_cover": "atm-face-cover",
            "ppe_hairnet_gloves": "ppe-hairnet-gloves",
            "advanced_face_recognition": "advanced-face-recognition",
            "harassment_detection": "harassment-detection"
        }
        
        if detection_type in new_advanced_models:
            start_url = "http://localhost:8008/start_inference"
            actual_type = type_mapping.get(detection_type, detection_type)
            request_data = {
                "stream_id": unique_stream_id,
                "rtsp_url": rtsp_url,
                "callback_url": callback_url,
                "detection_type": actual_type
            }
        else:
            start_url = "http://localhost:8007/process-stream"
            request_data = {
                "stream_id": unique_stream_id,
                "http_url": rtsp_url,
                "callback_url": callback_url,
                "detection_type": detection_type,
                "user_id": user_id
            }
        
        access_token = create_access_token(data={"sub": user_email, "user_id": user_id, "iat": time.time()})
        response = requests.post(
            start_url, 
            json=request_data, 
            headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
            timeout=10
        )
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Start individual detection error: {e}")
        return False

async def stop_individual_detection(camera_id: str, detection_type: str):
    try:
        unique_stream_id = f"{camera_id}_{detection_type}"
        try:
            stop_url = f"http://localhost:8007/stop-stream"
            access_token = create_access_token(data={"sub": "system", "user_id": "system", "permissions": "admin", "iat": time.time()})
            requests.post(
                stop_url, 
                json={"stream_id": unique_stream_id, "force": True},
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {access_token}"},
                timeout=3
            )
        except:
            pass
        
        if camera_id in active_detections:
            if detection_type in active_detections[camera_id]:
                del active_detections[camera_id][detection_type]
            if not active_detections[camera_id]:
                del active_detections[camera_id]
        return True
    except Exception as e:
        print(f"❌ Stop detection error: {e}")
        return True

async def stop_camera_stream_logic(camera_id: str, mongo_db=None, app_state=None):
    try:
        user_stopped_streams[camera_id] = time.time()
        
        from stream_manager import stream_manager
        await stream_manager.stop_stream(camera_id)
        
        if app_state and hasattr(app_state, 'camera_streams'):
            streams_to_remove = [s_id for s_id in app_state.camera_streams.keys() if camera_id in s_id]
            for s_id in streams_to_remove:
                del app_state.camera_streams[s_id]
        
        if app_state and hasattr(app_state, 'streaming_tasks'):
            if camera_id in app_state.streaming_tasks:
                task = app_state.streaming_tasks[camera_id]
                if not task.done():
                    task.cancel()
                del app_state.streaming_tasks[camera_id]
        
        if camera_id in active_detections:
            del active_detections[camera_id]
            
        return True
    except Exception as e:
        print(f"❌ Error in stop_camera_stream_logic: {e}")
        return False
