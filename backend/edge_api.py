"""
Edge Device API Endpoints
Minimal implementation for hybrid cloud-edge architecture
"""
from fastapi import APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect, Request
from fastapi.security import HTTPBearer
from pydantic import BaseModel
from typing import Dict, List, Optional
import json
import asyncio
from datetime import datetime
import uuid

from edge_device_management import edge_device_manager
from mongodb_auth import get_current_active_user

router = APIRouter(prefix="/api/edge", tags=["Edge Devices"])
security = HTTPBearer()

class AlertData(BaseModel):
    camera_id: str
    usecase: str
    confidence: float
    timestamp: str
    message: Optional[str] = None
    snapshot_b64: Optional[str] = None
    location: Optional[str] = None

# Note: /register endpoint moved to main.py with token-based authentication

@router.post("/approve/{device_id}")
async def approve_device(device_id: str, current_user: dict = Depends(get_current_active_user)):
    """Approve pending device registration"""
    return await edge_device_manager.approve_device(device_id, str(current_user["_id"]))

@router.post("/reject/{device_id}")
async def reject_device(device_id: str, reason: str = "", current_user: dict = Depends(get_current_active_user)):
    """Reject pending device registration"""
    return await edge_device_manager.reject_device(device_id, str(current_user["_id"]), reason)

@router.get("/pending")
async def get_pending_devices(current_user: dict = Depends(get_current_active_user)):
    """Get pending device registrations"""
    return await edge_device_manager.get_pending_devices(str(current_user["_id"]))

@router.get("/approved")
async def get_approved_devices(current_user: dict = Depends(get_current_active_user)):
    """Get approved devices"""
    return await edge_device_manager.get_approved_devices(str(current_user["_id"]))

# Additional endpoints to match frontend expectations
@router.get("/devices")
async def get_edge_devices(current_user: dict = Depends(get_current_active_user)):
    """Get approved edge devices"""
    devices = await edge_device_manager.get_approved_devices(str(current_user["_id"]))
    return {"devices": devices}

@router.get("/devices/pending")
async def get_pending_edge_devices(current_user: dict = Depends(get_current_active_user)):
    """Get pending edge device registrations"""
    devices = await edge_device_manager.get_pending_devices(str(current_user["_id"]))
    return {"devices": devices}

@router.get("/devices/{device_id}/status")
async def get_device_status(device_id: str):
    """Get device approval status (no auth required for device checking)"""
    return await edge_device_manager.get_device_status(device_id)

@router.get("/cameras/{camera_id}/stream")
async def get_edge_camera_stream(camera_id: str, current_user: dict = Depends(get_current_active_user)):
    """Get edge camera stream URL"""
    try:
        from mongodb_connection import async_db
        from bson import ObjectId
        
        # Find camera in cameras collection
        camera = await async_db.cameras.find_one({"_id": ObjectId(camera_id)})
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")
        
        device_id = camera.get('device_id')
        if not device_id:
            raise HTTPException(status_code=404, detail="Camera not from edge device")
        
        # Find the edge device
        device = await async_db.approved_devices.find_one({"device_id": device_id})
        if not device:
            raise HTTPException(status_code=404, detail="Edge device not found")
        
        device_ip = device.get('current_ip') or device.get('device_info', {}).get('ip_address')
        if not device_ip:
            raise HTTPException(status_code=503, detail="Device offline")
        
        edge_camera_id = camera.get('edge_camera_id')
        if not edge_camera_id:
            raise HTTPException(status_code=404, detail="Edge camera ID not found")
        
        return {
            "success": True,
            "stream_url": f"http://{device_ip}:9000/api/cameras/{edge_camera_id}/stream",
            "ws_stream_url": f"ws://{device_ip}:9000/ws/stream/{edge_camera_id}",
            "device_ip": device_ip,
            "device_status": "online" if device.get('status') == 'ACTIVE' else "offline"
        }
        
    except Exception as e:
        print(f"Get camera stream error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/alert")
async def receive_alert(alert: AlertData, device_id: str, token: str = Depends(security)):
    """Receive alert from edge device"""
    # Validate device token
    await edge_device_manager.validate_device_token(token.credentials, device_id, "")
    
    # Process alert
    return await edge_device_manager.process_device_alert(device_id, alert.dict())

@router.post("/heartbeat")
async def device_heartbeat(heartbeat_data: dict, token: str = Depends(security)):
    """Receive heartbeat from edge device"""
    try:
        device_id = heartbeat_data.get('device_id')
        if not device_id:
            raise HTTPException(status_code=400, detail="Missing device_id")
        
        # Update device status
        await edge_device_manager.update_device_status(
            device_id=device_id,
            status='online',
            system_stats=heartbeat_data.get('system_stats', {}),
            local_ip=heartbeat_data.get('local_ip'),
            active_cameras=heartbeat_data.get('active_cameras', 0)
        )
        
        return {"success": True, "timestamp": datetime.now().isoformat()}
        
    except Exception as e:
        print(f"❌ Heartbeat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/sync-camera")
async def sync_camera(camera_data: dict, token: str = Depends(security)):
    """Sync camera from edge device"""
    try:
        device_id = camera_data.get('device_id')
        camera = camera_data.get('camera', {})
        
        if not device_id or not camera:
            raise HTTPException(status_code=400, detail="Missing device_id or camera data")
        
        # Sync camera to cloud
        result = await edge_device_manager.sync_device_camera(device_id, camera)
        
        return {"success": True, "camera_id": camera.get('id'), "result": result}
        
    except Exception as e:
        print(f"❌ Camera sync error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# DISABLED: Conflicting WebSocket handler - moved to main.py
# The WebSocket handler for /ws/{device_id} was moved to main.py to avoid conflicts

@router.post("/stream-frame")
async def receive_stream_frame(request: Request, token: str = Depends(security)):
    """Receive stream frames from edge devices via HTTP POST"""
    try:
        frame_data = await request.json()
        device_id = frame_data.get('device_id')
        camera_id = frame_data.get('camera_id')
        frame_b64 = frame_data.get('frame_data')
        timestamp = frame_data.get('timestamp')
        
        if not device_id or not camera_id or not frame_b64:
            raise HTTPException(status_code=400, detail="Missing required frame data")
        
        # Validate device token
        await edge_device_manager.validate_device_token(token.credentials, device_id, "")
        
        print(f"📹 HTTP stream frame from device {device_id}, camera {camera_id}")
        
        # Log stream frame reception
        print(f"📹 HTTP stream frame received: device={device_id}, camera={camera_id}, timestamp={timestamp}")
        
        return {"status": "success", "timestamp": datetime.utcnow().isoformat()}
        
    except Exception as e:
        print(f"❌ Stream frame error: {e}")
        raise HTTPException(status_code=500, detail=str(e))