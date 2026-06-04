"""
Edge Device API Endpoints
FastAPI endpoints for edge device management
"""
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Depends, Request
from typing import Dict, List
import json
from datetime import datetime
from edge_device_management import edge_device_manager
from mongodb_auth import get_current_user

router = APIRouter(prefix="/api/edge-devices", tags=["edge-devices"])

# WebSocket endpoint for edge device connections
@router.websocket("/agent-ws")
async def agent_websocket(websocket: WebSocket):
    """WebSocket endpoint for edge device connections"""
    await websocket.accept()
    device_id = None
    
    try:
        # Get client IP
        client_ip = websocket.client.host if websocket.client else "unknown"
        
        # Wait for authentication message
        auth_message = await websocket.receive_text()
        auth_data = json.loads(auth_message)
        
        # Validate authentication
        if auth_data.get("type") != "AUTH":
            await websocket.send_text(json.dumps({
                "type": "ERROR",
                "message": "Authentication required"
            }))
            return
        
        token = auth_data.get("token")
        device_id = auth_data.get("device_id")
        mac_address = auth_data.get("mac_address", "")
        
        if not token or not device_id:
            await websocket.send_text(json.dumps({
                "type": "ERROR", 
                "message": "Token and device_id required"
            }))
            return
        
        # Validate device token
        try:
            validation_result = await edge_device_manager.validate_device_token(
                token, device_id, mac_address
            )
        except HTTPException as e:
            await websocket.send_text(json.dumps({
                "type": "ERROR",
                "message": e.detail
            }))
            return
        
        # Send authentication success
        await websocket.send_text(json.dumps({
            "type": "AUTH_SUCCESS",
            "device_id": device_id,
            "org_id": validation_result["org_id"]
        }))
        
        # Handle device connection
        await edge_device_manager.handle_device_connection(
            device_id, websocket, client_ip
        )
        
        # Message handling loop
        while True:
            try:
                message = await websocket.receive_text()
                data = json.loads(message)
                
                message_type = data.get("type")
                
                if message_type == "REGISTER":
                    # Handle device registration (cameras list, etc.)
                    cameras = data.get("cameras", [])
                    await websocket.send_text(json.dumps({
                        "type": "REGISTER_ACK",
                        "message": f"Registered with {len(cameras)} cameras"
                    }))
                
                elif message_type == "ALERT":
                    # Handle alert from device
                    alert_result = await edge_device_manager.process_device_alert(
                        device_id, data
                    )
                    await websocket.send_text(json.dumps({
                        "type": "ALERT_ACK",
                        "status": alert_result["status"],
                        "alert_id": alert_result.get("alert_id")
                    }))
                
                elif message_type == "HEARTBEAT":
                    # Handle heartbeat
                    await websocket.send_text(json.dumps({
                        "type": "HEARTBEAT_ACK",
                        "timestamp": datetime.utcnow().isoformat()
                    }))
                
                elif message_type == "CAMERA_UPDATE":
                    # Handle camera configuration updates
                    await websocket.send_text(json.dumps({
                        "type": "CAMERA_UPDATE_ACK",
                        "message": "Camera configuration updated"
                    }))
                
                elif message_type == "COMMAND_RESPONSE":
                    # Handle command responses from edge device
                    # These are handled by the proxy handler waiting for responses
                    pass
                
                else:
                    await websocket.send_text(json.dumps({
                        "type": "ERROR",
                        "message": f"Unknown message type: {message_type}"
                    }))
                    
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "ERROR",
                    "message": "Invalid JSON format"
                }))
            except Exception as e:
                print(f"❌ Message handling error: {e}")
                await websocket.send_text(json.dumps({
                    "type": "ERROR",
                    "message": "Message processing error"
                }))
                
    except WebSocketDisconnect:
        print(f"🔌 Device {device_id} disconnected")
    except Exception as e:
        print(f"❌ WebSocket error: {e}")
    finally:
        if device_id:
            await edge_device_manager.handle_device_disconnection(device_id)

@router.post("/register")
async def register_device(request: Request):
    """Register a new edge device"""
    try:
        device_data = await request.json()
        result = await edge_device_manager.register_device_request(device_data)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/pending")
async def get_pending_devices(current_user: dict = Depends(get_current_user)):
    """Get pending device registrations for admin approval"""
    try:
        user_id = str(current_user["_id"])
        pending_devices = await edge_device_manager.get_pending_devices(user_id)
        return {"pending_devices": pending_devices}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{device_id}/approve")
async def approve_device(device_id: str, current_user: dict = Depends(get_current_user)):
    """Approve a pending device registration"""
    try:
        user_id = str(current_user["_id"])
        result = await edge_device_manager.approve_device(device_id, user_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{device_id}/reject")
async def reject_device(
    device_id: str, 
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Reject a pending device registration"""
    try:
        data = await request.json()
        reason = data.get("reason", "")
        user_id = str(current_user["_id"])
        
        result = await edge_device_manager.reject_device(device_id, user_id, reason)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/approved")
async def get_approved_devices(current_user: dict = Depends(get_current_user)):
    """Get approved devices for current organization"""
    try:
        user_id = str(current_user["_id"])
        approved_devices = await edge_device_manager.get_approved_devices(user_id)
        return {"approved_devices": approved_devices}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{device_id}")
async def revoke_device(device_id: str, current_user: dict = Depends(get_current_user)):
    """Revoke device access"""
    try:
        from mongodb_connection import async_db
        
        # Update device status to revoked
        result = await async_db.approved_devices.update_one(
            {"device_id": device_id},
            {"$set": {
                "status": "REVOKED",
                "revoked_at": datetime.utcnow(),
                "revoked_by": str(current_user["_id"])
            }}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Device not found")
        
        # Disconnect device if currently connected
        if device_id in edge_device_manager.active_devices:
            websocket = edge_device_manager.active_devices[device_id]["websocket"]
            await websocket.send_text(json.dumps({
                "type": "REVOKED",
                "message": "Device access has been revoked"
            }))
            await websocket.close()
        
        return {"status": "revoked", "device_id": device_id}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{device_id}/status")
async def get_device_status(device_id: str, current_user: dict = Depends(get_current_user)):
    """Get device status and connection info"""
    try:
        from mongodb_connection import async_db
        
        # Get device info
        device = await async_db.approved_devices.find_one({"device_id": device_id})
        if not device:
            raise HTTPException(status_code=404, detail="Device not found")
        
        # Check if device is currently connected
        is_online = device_id in edge_device_manager.active_devices
        
        # Get latest session
        latest_session = await async_db.device_sessions.find_one(
            {"device_id": device_id},
            sort=[("connected_at", -1)]
        )
        
        return {
            "device_id": device_id,
            "status": device["status"],
            "is_online": is_online,
            "last_seen": device.get("last_seen").isoformat() if device.get("last_seen") else None,
            "connection_count": device.get("connection_count", 0),
            "current_session": {
                "ip_address": latest_session.get("ip_address") if latest_session else None,
                "connected_at": latest_session.get("connected_at").isoformat() if latest_session and latest_session.get("connected_at") else None,
                "status": latest_session.get("status") if latest_session else None
            } if latest_session else None
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{device_id}/send-command")
async def send_device_command(
    device_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Send command to connected edge device"""
    try:
        if device_id not in edge_device_manager.active_devices:
            raise HTTPException(status_code=404, detail="Device not connected")
        
        command_data = await request.json()
        websocket = edge_device_manager.active_devices[device_id]["websocket"]
        
        # Send command to device
        await websocket.send_text(json.dumps({
            "type": "COMMAND",
            "command": command_data.get("command"),
            "data": command_data.get("data", {}),
            "timestamp": datetime.utcnow().isoformat()
        }))
        
        return {"status": "sent", "device_id": device_id}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats")
async def get_edge_devices_stats(current_user: dict = Depends(get_current_user)):
    """Get edge devices statistics"""
    try:
        from mongodb_connection import async_db
        
        user_id = str(current_user["_id"])
        user = await async_db.users.find_one({"_id": ObjectId(user_id)})
        org_id = user.get("organization_id") if user else None
        
        if not org_id:
            return {
                "total_devices": 0,
                "online_devices": 0,
                "pending_approvals": 0,
                "total_alerts_today": 0
            }
        
        # Get device counts
        total_devices = await async_db.approved_devices.count_documents({
            "org_id": str(org_id),
            "status": "ACTIVE"
        })
        
        pending_approvals = await async_db.pending_devices.count_documents({
            "org_id": str(org_id),
            "status": "PENDING_APPROVAL"
        })
        
        # Count online devices
        online_devices = len([
            device_id for device_id in edge_device_manager.active_devices.keys()
        ])
        
        # Get today's alerts from edge devices
        from datetime import date
        today = date.today()
        total_alerts_today = await async_db.user_alerts.aggregate([
            {"$match": {"alerts.source": "edge_device"}},
            {"$unwind": "$alerts"},
            {"$match": {
                "alerts.source": "edge_device",
                "alerts.timestamp": {
                    "$gte": today.isoformat(),
                    "$lt": (today + timedelta(days=1)).isoformat()
                }
            }},
            {"$count": "total"}
        ]).to_list(1)
        
        alerts_count = total_alerts_today[0]["total"] if total_alerts_today else 0
        
        return {
            "total_devices": total_devices,
            "online_devices": online_devices,
            "pending_approvals": pending_approvals,
            "total_alerts_today": alerts_count
        }
        
    except Exception as e:
        print(f"❌ Edge devices stats error: {e}")
        return {
            "total_devices": 0,
            "online_devices": 0,
            "pending_approvals": 0,
            "total_alerts_today": 0
        }