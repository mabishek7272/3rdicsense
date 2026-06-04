"""
Edge Device Proxy Handler
Routes requests to appropriate edge devices and handles responses
"""
import asyncio
import aiohttp
import json
from typing import Dict, Optional
from fastapi import HTTPException, Request
from edge_device_management import edge_device_manager
from mongodb_connection import async_db
from bson import ObjectId

class EdgeProxyHandler:
    def __init__(self):
        self.device_endpoints: Dict[str, str] = {}  # device_id -> base_url
        
    async def get_user_edge_devices(self, user_id: str) -> list:
        """Get edge devices for user's organization"""
        try:
            # Get user's organization
            user = await async_db.users.find_one({"_id": ObjectId(user_id)})
            if not user:
                return []
            
            org_id = user.get("organization_id")
            if not org_id:
                return []
            
            # Get approved devices for this organization
            devices_cursor = async_db.approved_devices.find({
                "org_id": str(org_id),
                "status": "ACTIVE"
            })
            
            devices = []
            async for device in devices_cursor:
                device_id = device["device_id"]
                is_online = device_id in edge_device_manager.active_devices
                
                devices.append({
                    "device_id": device_id,
                    "device_info": device["device_info"],
                    "status": "online" if is_online else "offline",
                    "last_seen": device.get("last_seen").isoformat() if device.get("last_seen") else None
                })
            
            return devices
            
        except Exception as e:
            print(f"❌ Get user edge devices error: {e}")
            return []
    
    async def route_camera_request(self, user_id: str, request_path: str, request_data: dict = None) -> dict:
        """Route camera-related request to appropriate edge device"""
        try:
            # Extract camera_id from request
            camera_id = request_data.get("camera_id") if request_data else None
            
            if not camera_id:
                # If no specific camera, return all edge device cameras
                return await self.get_all_edge_cameras(user_id)
            
            # Find which edge device has this camera
            device_id = await self.find_camera_device(user_id, camera_id)
            
            if not device_id:
                raise HTTPException(status_code=404, detail="Camera not found on any edge device")
            
            # Check if device is online
            if device_id not in edge_device_manager.active_devices:
                raise HTTPException(status_code=503, detail="Edge device is offline")
            
            # Route request to edge device
            return await self.send_command_to_device(device_id, {
                "command": "camera_request",
                "data": {
                    "path": request_path,
                    "camera_id": camera_id,
                    "request_data": request_data
                }
            })
            
        except HTTPException:
            raise
        except Exception as e:
            print(f"❌ Route camera request error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    async def get_all_edge_cameras(self, user_id: str) -> dict:
        """Get all cameras from user's edge devices"""
        try:
            devices = await self.get_user_edge_devices(user_id)
            all_cameras = []
            
            for device in devices:
                if device["status"] == "online":
                    device_id = device["device_id"]
                    
                    # Get cameras from this device
                    try:
                        result = await self.send_command_to_device(device_id, {
                            "command": "get_cameras",
                            "data": {}
                        })
                        
                        if result.get("status") == "success":
                            cameras = result.get("cameras", [])
                            
                            # Add device info to each camera
                            for camera in cameras:
                                camera["device_id"] = device_id
                                camera["device_name"] = device["device_info"].get("hostname", device_id)
                                camera["source"] = "edge_device"
                            
                            all_cameras.extend(cameras)
                            
                    except Exception as e:
                        print(f"⚠️ Failed to get cameras from device {device_id}: {e}")
            
            return {
                "cameras": all_cameras,
                "total_devices": len(devices),
                "online_devices": len([d for d in devices if d["status"] == "online"])
            }
            
        except Exception as e:
            print(f"❌ Get all edge cameras error: {e}")
            return {"cameras": [], "total_devices": 0, "online_devices": 0}
    
    async def find_camera_device(self, user_id: str, camera_id: str) -> Optional[str]:
        """Find which edge device has the specified camera"""
        try:
            devices = await self.get_user_edge_devices(user_id)
            
            for device in devices:
                if device["status"] == "online":
                    device_id = device["device_id"]
                    
                    # Check if this device has the camera
                    try:
                        result = await self.send_command_to_device(device_id, {
                            "command": "has_camera",
                            "data": {"camera_id": camera_id}
                        })
                        
                        if result.get("has_camera"):
                            return device_id
                            
                    except Exception as e:
                        print(f"⚠️ Failed to check camera on device {device_id}: {e}")
            
            return None
            
        except Exception as e:
            print(f"❌ Find camera device error: {e}")
            return None
    
    async def send_command_to_device(self, device_id: str, command_data: dict) -> dict:
        """Send command to edge device via WebSocket"""
        try:
            if device_id not in edge_device_manager.active_devices:
                raise HTTPException(status_code=503, detail="Device not connected")
            
            websocket = edge_device_manager.active_devices[device_id]["websocket"]
            
            # Send command
            command_message = {
                "type": "COMMAND",
                "command": command_data.get("command"),
                "data": command_data.get("data", {}),
                "request_id": f"req_{asyncio.get_event_loop().time()}"
            }
            
            await websocket.send(json.dumps(command_message))
            
            # Wait for response (with timeout)
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                response_data = json.loads(response)
                
                if response_data.get("type") == "COMMAND_RESPONSE":
                    return response_data.get("data", {})
                else:
                    return {"status": "error", "message": "Invalid response type"}
                    
            except asyncio.TimeoutError:
                return {"status": "timeout", "message": "Device response timeout"}
            
        except Exception as e:
            print(f"❌ Send command to device error: {e}")
            return {"status": "error", "message": str(e)}
    
    async def start_detection_on_device(self, user_id: str, camera_id: str, detection_type: str) -> dict:
        """Start detection on edge device"""
        try:
            device_id = await self.find_camera_device(user_id, camera_id)
            
            if not device_id:
                raise HTTPException(status_code=404, detail="Camera not found")
            
            return await self.send_command_to_device(device_id, {
                "command": "start_detection",
                "data": {
                    "camera_id": camera_id,
                    "detection_type": detection_type
                }
            })
            
        except HTTPException:
            raise
        except Exception as e:
            print(f"❌ Start detection error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    async def stop_detection_on_device(self, user_id: str, camera_id: str, detection_type: str) -> dict:
        """Stop detection on edge device"""
        try:
            device_id = await self.find_camera_device(user_id, camera_id)
            
            if not device_id:
                raise HTTPException(status_code=404, detail="Camera not found")
            
            return await self.send_command_to_device(device_id, {
                "command": "stop_detection",
                "data": {
                    "camera_id": camera_id,
                    "detection_type": detection_type
                }
            })
            
        except HTTPException:
            raise
        except Exception as e:
            print(f"❌ Stop detection error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    async def get_camera_stream_url(self, user_id: str, camera_id: str) -> dict:
        """Get camera stream URL from edge device"""
        try:
            device_id = await self.find_camera_device(user_id, camera_id)
            
            if not device_id:
                raise HTTPException(status_code=404, detail="Camera not found")
            
            return await self.send_command_to_device(device_id, {
                "command": "get_stream_url",
                "data": {"camera_id": camera_id}
            })
            
        except HTTPException:
            raise
        except Exception as e:
            print(f"❌ Get stream URL error: {e}")
            raise HTTPException(status_code=500, detail=str(e))

# Global instance
edge_proxy_handler = EdgeProxyHandler()