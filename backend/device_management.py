from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from database import get_db, Base
from auth import get_current_user
from datetime import datetime
import requests
import cv2
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter()

# Database Models
class Device(Base):
    __tablename__ = "devices"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    name = Column(String, nullable=False)
    device_type = Column(String, nullable=False)  # DVR/NVR
    ddns_url = Column(String, nullable=False)
    port = Column(Integer, nullable=False)
    username = Column(String, nullable=False)
    password = Column(String, nullable=False)
    status = Column(String, default="offline")  # online/offline/error
    last_check = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    cameras = relationship("Camera", back_populates="device")

class Camera(Base):
    __tablename__ = "cameras"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"))
    channel = Column(Integer, nullable=False)
    name = Column(String, nullable=False)
    camera_type = Column(String, default="normal")  # normal/ip
    stream_url = Column(String)
    live_view_enabled = Column(Boolean, default=False)
    status = Column(String, default="offline")
    created_at = Column(DateTime, default=datetime.utcnow)
    
    device = relationship("Device", back_populates="cameras")

# Pydantic Models
class DeviceCreate(BaseModel):
    name: str
    device_type: str
    ddns_url: str
    port: int
    username: str
    password: str

class CameraCreate(BaseModel):
    device_id: int
    channel: int
    name: str
    camera_type: str = "normal"
    live_view_enabled: bool = False

class DeviceResponse(BaseModel):
    id: int
    name: str
    device_type: str
    ddns_url: str
    port: int
    status: str
    cameras: List[dict]

# Device Management Endpoints
@router.post("/devices")
async def add_device(device: DeviceCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    # Test connectivity
    try:
        test_url = f"http://{device.ddns_url}:{device.port}"
        response = requests.get(test_url, timeout=5, auth=(device.username, device.password))
        status = "online" if response.status_code == 200 else "error"
    except:
        status = "offline"
    
    db_device = Device(
        user_id=current_user.id,
        name=device.name,
        device_type=device.device_type,
        ddns_url=device.ddns_url,
        port=device.port,
        username=device.username,
        password=device.password,
        status=status
    )
    
    db.add(db_device)
    db.commit()
    db.refresh(db_device)
    
    return {"message": "Device added successfully", "device_id": db_device.id, "status": status}

@router.get("/devices")
async def get_devices(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    devices = db.query(Device).filter(Device.user_id == current_user.id).all()
    
    result = []
    for device in devices:
        cameras = db.query(Camera).filter(Camera.device_id == device.id).all()
        result.append({
            "id": device.id,
            "name": device.name,
            "device_type": device.device_type,
            "ddns_url": device.ddns_url,
            "port": device.port,
            "status": device.status,
            "cameras": [
                {
                    "id": cam.id,
                    "channel": cam.channel,
                    "name": cam.name,
                    "camera_type": cam.camera_type,
                    "live_view_enabled": cam.live_view_enabled,
                    "stream_url": cam.stream_url,
                    "status": cam.status
                } for cam in cameras
            ]
        })
    
    return result

@router.post("/cameras")
async def add_camera(camera: CameraCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    device = db.query(Device).filter(Device.id == camera.device_id, Device.user_id == current_user.id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Generate stream URL based on device type
    if device.device_type.lower() == "hikvision":
        stream_url = f"rtsp://{device.username}:{device.password}@{device.ddns_url}:{device.port}/Streaming/Channels/{camera.channel}01/media.sdp"
    else:
        stream_url = f"rtsp://{device.username}:{device.password}@{device.ddns_url}:{device.port}/cam/realmonitor?channel={camera.channel}&subtype=0"
    
    db_camera = Camera(
        device_id=camera.device_id,
        channel=camera.channel,
        name=camera.name,
        camera_type=camera.camera_type,
        stream_url=stream_url,
        live_view_enabled=camera.live_view_enabled
    )
    
    db.add(db_camera)
    db.commit()
    db.refresh(db_camera)
    
    return {"message": "Camera added successfully", "camera_id": db_camera.id}

@router.get("/cameras/stream/{camera_id}")
async def get_camera_stream(camera_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    camera = db.query(Camera).join(Device).filter(
        Camera.id == camera_id,
        Device.user_id == current_user.id
    ).first()
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    if not camera.live_view_enabled:
        raise HTTPException(status_code=403, detail="Live view not enabled for this camera")
    
    return {"stream_url": camera.stream_url, "status": camera.status}

@router.put("/cameras/{camera_id}/live-view")
async def toggle_live_view(camera_id: int, enabled: bool, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    camera = db.query(Camera).join(Device).filter(
        Camera.id == camera_id,
        Device.user_id == current_user.id
    ).first()
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    camera.live_view_enabled = enabled
    db.commit()
    
    return {"message": f"Live view {'enabled' if enabled else 'disabled'} for camera {camera.name}"}

@router.delete("/devices/{device_id}")
async def delete_device(device_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    device = db.query(Device).filter(Device.id == device_id, Device.user_id == current_user.id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Delete associated cameras
    db.query(Camera).filter(Camera.device_id == device_id).delete()
    db.delete(device)
    db.commit()
    
    return {"message": "Device deleted successfully"}

@router.put("/devices/{device_id}")
async def update_device(device_id: int, device: DeviceCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    db_device = db.query(Device).filter(Device.id == device_id, Device.user_id == current_user.id).first()
    if not db_device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Test connectivity
    try:
        test_url = f"http://{device.ddns_url}:{device.port}"
        response = requests.get(test_url, timeout=5, auth=(device.username, device.password))
        status = "online" if response.status_code == 200 else "error"
    except:
        status = "offline"
    
    db_device.name = device.name
    db_device.device_type = device.device_type
    db_device.ddns_url = device.ddns_url
    db_device.port = device.port
    db_device.username = device.username
    db_device.password = device.password
    db_device.status = status
    db_device.last_check = datetime.utcnow()
    
    db.commit()
    
    return {"message": "Device updated successfully", "status": status}