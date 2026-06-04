"""
Edge Device Management System
Handles device registration, approval, and secure connections
"""
import asyncio
import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from fastapi import HTTPException
from bson import ObjectId
import bcrypt
import jwt
from mongodb_connection import async_db
from notification_system import notification_system

class EdgeDeviceManager:
    def __init__(self):
        self.active_devices: Dict[str, dict] = {}  # device_id -> connection info
        
    async def register_device_request(self, device_data: dict) -> dict:
        """Handle initial device registration request"""
        try:
            device_id = device_data.get("device_id") or str(uuid.uuid4())
            org_id = device_data.get("org_id")
            admin_email = device_data.get("admin_email")
            device_info = device_data.get("device_info", {})
            
            # Validate required fields
            if not org_id or not admin_email:
                raise HTTPException(status_code=400, detail="org_id and admin_email required")
            
            # Check if device already exists
            existing_device = await async_db.pending_devices.find_one({"device_id": device_id})
            if existing_device:
                return {"status": "already_exists", "device_id": device_id}
            
            # Create pending device record
            pending_device = {
                "_id": ObjectId(),
                "device_id": device_id,
                "org_id": org_id,
                "admin_email": admin_email,
                "device_info": device_info,
                "status": "PENDING_APPROVAL",
                "admin_notified": False,
                "created_at": datetime.utcnow(),
                "ip_address": device_info.get("ip_address"),
                "mac_address": device_info.get("mac_address"),
                "hostname": device_info.get("hostname")
            }
            
            result = await async_db.pending_devices.insert_one(pending_device)
            print(f"✅ Pending device inserted with ID: {result.inserted_id}")
            print(f"📊 Device data: device_id={device_id}, org_id={org_id}, status=PENDING_APPROVAL")
            
            # Verify insertion
            verify_device = await async_db.pending_devices.find_one({"device_id": device_id})
            if verify_device:
                print(f"✅ Device verified in database: {verify_device['device_id']} with org_id: {verify_device['org_id']}")
            else:
                print(f"❌ Device NOT found in database after insertion!")
            
            # Send notification to admin
            await self._notify_admin_new_device(admin_email, device_id, device_info)
            
            return {
                "status": "pending_approval",
                "device_id": device_id,
                "message": "Device registration request submitted. Waiting for admin approval."
            }
            
        except Exception as e:
            print(f"❌ Device registration error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    async def approve_device(self, device_id: str, org_id: str) -> dict:
        """Approve a pending device registration"""
        try:
            # Get pending device
            pending_device = await async_db.pending_devices.find_one({
                "device_id": device_id,
                "status": "PENDING_APPROVAL"
            })
            
            if not pending_device:
                raise HTTPException(status_code=404, detail="Pending device not found")
            
            # Verify organization matches
            if str(pending_device.get("org_id")) != str(org_id):
                raise HTTPException(status_code=403, detail="Not authorized to approve this device")
            
            # Generate secure agent token
            agent_token = self._generate_agent_token(device_id, pending_device["org_id"])
            
            # Create approved device record
            approved_device = {
                "_id": ObjectId(),
                "device_id": device_id,
                "org_id": pending_device["org_id"],
                "user_id": org_id,  # Use org_id as user_id for now
                "agent_token": agent_token,
                "device_info": pending_device["device_info"],
                "status": "ACTIVE",
                "approved_by": org_id,
                "approved_at": datetime.utcnow(),
                "created_at": pending_device["created_at"],
                "last_seen": None,
                "connection_count": 0
            }
            
            await async_db.approved_devices.insert_one(approved_device)
            
            # Update pending device status
            await async_db.pending_devices.update_one(
                {"device_id": device_id},
                {"$set": {
                    "status": "APPROVED",
                    "approved_at": datetime.utcnow(),
                    "approved_by": org_id
                }}
            )
            
            return {
                "status": "approved",
                "device_id": device_id,
                "agent_token": agent_token,
                "cloud_ws": "wss://csense.airivu.in/agent-ws",
                "config": {
                    "heartbeat_interval": 30,
                    "max_cameras": 10,
                    "alert_buffer_size": 100
                }
            }
            
        except Exception as e:
            print(f"❌ Device approval error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    async def reject_device(self, device_id: str, org_id: str, reason: str = "") -> dict:
        """Reject a pending device registration"""
        try:
            # Get pending device to verify organization
            pending_device = await async_db.pending_devices.find_one({
                "device_id": device_id,
                "status": "PENDING_APPROVAL"
            })
            
            if not pending_device:
                raise HTTPException(status_code=404, detail="Pending device not found")
            
            # Verify organization matches
            if str(pending_device.get("org_id")) != str(org_id):
                raise HTTPException(status_code=403, detail="Not authorized to reject this device")
            
            result = await async_db.pending_devices.update_one(
                {"device_id": device_id, "status": "PENDING_APPROVAL"},
                {"$set": {
                    "status": "REJECTED",
                    "rejected_at": datetime.utcnow(),
                    "rejected_by": org_id,
                    "rejection_reason": reason
                }}
            )
            
            if result.modified_count == 0:
                raise HTTPException(status_code=404, detail="Pending device not found")
            
            return {"status": "rejected", "device_id": device_id}
            
        except Exception as e:
            print(f"❌ Device rejection error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    async def validate_device_token(self, token: str, device_id: str, mac_address: str) -> dict:
        """Validate device token and additional security checks"""
        try:
            # Decode JWT token
            from mongodb_auth import SECRET_KEY, ALGORITHM
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            
            token_device_id = payload.get("device_id")
            token_org_id = payload.get("org_id")
            
            if token_device_id != device_id:
                raise HTTPException(status_code=401, detail="Device ID mismatch")
            
            # Get approved device
            approved_device = await async_db.approved_devices.find_one({
                "device_id": device_id,
                "status": "ACTIVE"
            })
            
            if not approved_device:
                raise HTTPException(status_code=401, detail="Device not approved")
            
            # Validate MAC address
            stored_mac = approved_device.get("device_info", {}).get("mac_address")
            if stored_mac and stored_mac != mac_address:
                raise HTTPException(status_code=401, detail="MAC address mismatch")
            
            return {
                "valid": True,
                "device_id": device_id,
                "org_id": token_org_id,
                "device_info": approved_device["device_info"]
            }
            
        except Exception as jwt_error:
            if "expired" in str(jwt_error).lower():
                raise HTTPException(status_code=401, detail="Token expired")
            else:
                raise HTTPException(status_code=401, detail="Invalid token")
        except Exception as e:
            print(f"❌ Token validation error: {e}")
            raise HTTPException(status_code=401, detail="Token validation failed")
    
    async def handle_device_connection(self, device_id: str, websocket, ip_address: str):
        """Handle device WebSocket connection"""
        try:
            # Update device session
            session_doc = {
                "_id": ObjectId(),
                "device_id": device_id,
                "ip_address": ip_address,
                "connected_at": datetime.utcnow(),
                "last_heartbeat": datetime.utcnow(),
                "status": "CONNECTED"
            }
            
            await async_db.device_sessions.insert_one(session_doc)
            
            # Update device last seen
            await async_db.approved_devices.update_one(
                {"device_id": device_id},
                {
                    "$set": {"last_seen": datetime.utcnow()},
                    "$inc": {"connection_count": 1}
                }
            )
            
            # Store active connection
            self.active_devices[device_id] = {
                "websocket": websocket,
                "connected_at": datetime.utcnow(),
                "ip_address": ip_address,
                "session_id": str(session_doc["_id"])
            }
            
            print(f"✅ Device {device_id} connected from {ip_address}")
            
        except Exception as e:
            print(f"❌ Device connection error: {e}")
    
    async def handle_device_disconnection(self, device_id: str):
        """Handle device WebSocket disconnection"""
        try:
            if device_id in self.active_devices:
                session_id = self.active_devices[device_id].get("session_id")
                
                # Update session status
                if session_id:
                    await async_db.device_sessions.update_one(
                        {"_id": ObjectId(session_id)},
                        {"$set": {"status": "DISCONNECTED", "disconnected_at": datetime.utcnow()}}
                    )
                
                del self.active_devices[device_id]
                print(f"🔌 Device {device_id} disconnected")
                
        except Exception as e:
            print(f"❌ Device disconnection error: {e}")
    
    async def process_device_alert(self, device_id: str, alert_data: dict) -> dict:
        """Process alert from edge device"""
        try:
            # Get device info
            device = await async_db.approved_devices.find_one({"device_id": device_id})
            if not device:
                return {"status": "ignored", "reason": "Device not found"}
            
            org_id = device["org_id"]
            
            # Validate alert data
            required_fields = ["camera_id", "usecase", "confidence", "timestamp"]
            for field in required_fields:
                if field not in alert_data:
                    return {"status": "error", "reason": f"Missing field: {field}"}
            
            # Add device and org info to alert
            alert_data.update({
                "device_id": device_id,
                "org_id": org_id,
                "alert_id": str(uuid.uuid4()),
                "received_at": datetime.utcnow().isoformat()
            })
            
            # Store alert in user_alerts collection
            await self._store_device_alert(org_id, alert_data)
            
            # Send real-time notifications to relevant users
            await self._notify_users_of_alert(org_id, alert_data)
            
            return {"status": "success", "alert_id": alert_data["alert_id"]}
            
        except Exception as e:
            print(f"❌ Device alert processing error: {e}")
            return {"status": "error", "reason": str(e)}
    
    async def get_pending_devices(self, org_id: str) -> List[dict]:
        """Get pending device registrations for organization"""
        try:
            print(f"🔍 Looking for pending devices with org_id: {org_id}")
            
            # Debug: Check all pending devices first
            all_pending = await async_db.pending_devices.find({}).to_list(length=None)
            print(f"📊 Total pending devices in DB: {len(all_pending)}")
            for device in all_pending:
                print(f"  - Device: {device['device_id']}, org_id: {device.get('org_id')}, status: {device.get('status')}")
            
            # Get pending devices for this organization
            pending_cursor = async_db.pending_devices.find({
                "org_id": str(org_id),
                "status": "PENDING_APPROVAL"
            })
            
            pending_devices = []
            async for device in pending_cursor:
                pending_devices.append({
                    "device_id": device["device_id"],
                    "device_info": device["device_info"],
                    "created_at": device["created_at"].isoformat(),
                    "ip_address": device.get("ip_address"),
                    "mac_address": device.get("mac_address"),
                    "hostname": device.get("hostname")
                })
            
            print(f"✅ Found {len(pending_devices)} pending devices for org_id {org_id}")
            return pending_devices
            
        except Exception as e:
            print(f"❌ Get pending devices error: {e}")
            return []
    
    async def get_approved_devices(self, org_id: str) -> List[dict]:
        """Get approved devices for organization"""
        try:
            print(f"🔍 Looking for approved devices with org_id: {org_id}")
            
            # Get approved devices for this organization
            query = {"org_id": str(org_id), "status": "ACTIVE"}
            print(f"📋 MongoDB Query: {query}")
            approved_cursor = async_db.approved_devices.find(query)
            
            # Convert cursor to list to count and debug
            device_list = await approved_cursor.to_list(length=None)
            print(f"📊 Found {len(device_list)} approved devices in database")
            
            if len(device_list) == 0:
                # Debug: check what's actually in the approved_devices collection
                all_approved = await async_db.approved_devices.find({}).to_list(length=None)
                print(f"🔍 Debug: Total devices in approved_devices collection: {len(all_approved)}")
                for dev in all_approved:
                    print(f"  - Device: {dev.get('device_id')}, org_id: {dev.get('org_id')}, status: {dev.get('status')}")
            
            approved_devices = []
            for device in device_list:
                device_id = device.get("device_id")
                
                # Check if device is online - check both last_seen and WebSocket status
                last_seen = device.get("last_seen")
                is_online = False
                
                # First check if device has recent heartbeat
                if last_seen:
                    # Ensure both timestamps are UTC datetime objects
                    current_utc = datetime.utcnow()
                    
                    # Handle different timestamp formats
                    if isinstance(last_seen, str):
                        try:
                            # Parse ISO format string to datetime
                            last_seen = datetime.fromisoformat(last_seen.replace('Z', '+00:00'))
                            if last_seen.tzinfo is not None:
                                last_seen = last_seen.replace(tzinfo=None)  # Convert to naive UTC
                        except ValueError:
                            # Fallback: treat as offline if timestamp is invalid
                            is_online = False
                            continue
                    
                    time_diff = current_utc - last_seen
                    is_online = time_diff.total_seconds() < 300  # Online if heartbeat within 5 minutes (increased threshold)
                    
                    # Debug logging for time comparison
                    if device_id in ["ca:2a:ab:ad:b4:d2", "d31b5dd6-059f-4c6b-b78c-ec1654d27bc1"]:
                        print(f"🕐 Device {device_id} time check: current_utc={current_utc}, last_seen={last_seen}, diff={time_diff.total_seconds():.0f}s, online={is_online}")
                
                # Also check WebSocket connection status from edge_device_state
                if not is_online:
                    device_state = await async_db.edge_device_state.find_one({"device_id": device_id})
                    if device_state:
                        websocket_connected = device_state.get("websocket_connected", False)
                        last_connected = device_state.get("last_connected")
                        if websocket_connected and last_connected:
                            # Consider online if WebSocket connected within last 5 minutes
                            time_diff = datetime.utcnow() - last_connected
                            is_online = time_diff.total_seconds() < 300  # 5 minutes
                            print(f"🔍 Device {device_id} WebSocket status: connected={websocket_connected}, last_connected={last_connected}, is_online={is_online}")
                        elif device_state.get("status") == "ONLINE":
                            is_online = True
                            print(f"🔍 Device {device_id} marked as ONLINE in edge_device_state")
                
                # Get current IP from device record or active devices
                current_ip = device.get("current_ip")
                if not current_ip and device["device_id"] in self.active_devices:
                    current_ip = self.active_devices[device["device_id"]].get("local_ip")
                
                approved_devices.append({
                    "device_id": device["device_id"],
                    "device_info": device["device_info"],
                    "status": "online" if is_online else "offline",
                    "last_seen": last_seen.isoformat() if last_seen else None,
                    "connection_count": device.get("connection_count", 0),
                    "approved_at": device["approved_at"].isoformat(),
                    "current_ip": current_ip or device["device_info"].get("ip_address"),
                    "sync_enabled": True,  # Default to enabled
                    "system_stats": device.get("system_stats", {}),
                    "active_cameras": device.get("active_cameras", 0)
                })
            
            print(f"✅ Returning {len(approved_devices)} approved devices")
            for dev in approved_devices:
                print(f"  📱 Device: {dev['device_id']}, Status: {dev['status']}")
            return approved_devices
            
        except Exception as e:
            print(f"❌ Get approved devices error: {e}")
            return []
    
    def _generate_agent_token(self, device_id: str, org_id: str) -> str:
        """Generate secure JWT token for edge device"""
        from mongodb_auth import SECRET_KEY, ALGORITHM
        
        payload = {
            "device_id": device_id,
            "org_id": org_id,
            "type": "edge_device",
            "iat": datetime.utcnow(),
            "exp": datetime.utcnow() + timedelta(days=365)  # 1 year expiry
        }
        
        return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    
    async def _notify_admin_new_device(self, admin_email: str, device_id: str, device_info: dict):
        """Send notification to admin about new device registration"""
        try:
            # Get admin user
            admin_user = await async_db.users.find_one({"email": admin_email})
            if not admin_user:
                print(f"⚠️ Admin user not found: {admin_email}")
                return
            
            # Create notification
            notification_doc = {
                "type": "device_registration",
                "title": "New Edge Device Registration",
                "message": f"Device {device_id} is requesting access to your organization",
                "metadata": {
                    "device_id": device_id,
                    "device_info": device_info,
                    "requires_action": True
                },
                "priority": "high"
            }
            
            await notification_system.create_notification(
                str(admin_user["_id"]),
                notification_doc["title"],
                notification_doc["message"],
                notification_doc
            )
            
            print(f"📧 Admin notification sent for device {device_id}")
            
        except Exception as e:
            print(f"❌ Admin notification error: {e}")
    
    async def _store_device_alert(self, org_id: str, alert_data: dict):
        """Store alert from edge device in user_alerts collection"""
        try:
            # Find users in this organization - check both field names
            users_cursor = async_db.users.find({
                "$or": [
                    {"organization_id": org_id},
                    {"org_id": org_id},
                    {"organization_id": int(org_id) if org_id.isdigit() else org_id},
                    {"org_id": int(org_id) if org_id.isdigit() else org_id}
                ]
            })
            
            async for user in users_cursor:
                user_id = str(user["_id"])
                
                # Create alert item
                alert_item = {
                    "alert_id": alert_data["alert_id"],
                    "device_id": alert_data["device_id"],
                    "camera_id": alert_data["camera_id"],
                    "camera_name": alert_data.get("camera_name", "Edge Camera"),
                    "usecase": alert_data["usecase"],
                    "type": alert_data.get("type", alert_data["usecase"]),
                    "message": alert_data.get("message", f"{alert_data['usecase']} detected"),
                    "confidence": alert_data["confidence"],
                    "timestamp": alert_data["timestamp"],
                    "location": alert_data.get("location", "Edge Device"),
                    "priority": self._get_alert_priority(alert_data["usecase"]),
                    "status": "unread",
                    "read": False,
                    "source": "edge_device"
                }
                
                # Handle image data from edge device
                if alert_data.get("snapshot_b64"):
                    # Save base64 image to file
                    try:
                        import base64
                        import os
                        from datetime import datetime
                        
                        # Create snapshots directory if it doesn't exist
                        snapshot_dir = "snapshots"
                        os.makedirs(snapshot_dir, exist_ok=True)
                        
                        # Generate filename
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        filename = f"edge_{alert_data['usecase']}_{timestamp}_{alert_data['camera_id']}.jpg"
                        file_path = os.path.join(snapshot_dir, filename)
                        
                        # Decode and save image
                        image_data = base64.b64decode(alert_data["snapshot_b64"])
                        with open(file_path, "wb") as f:
                            f.write(image_data)
                        
                        # Set image URL
                        alert_item["image_url"] = f"https://csense.airivu.in/snapshots/{filename}"
                        alert_item["has_image"] = True
                        
                        print(f"📸 Saved edge device snapshot: {filename}")
                        
                    except Exception as img_error:
                        print(f"❌ Failed to save edge device image: {img_error}")
                elif alert_data.get("snapshot_url"):
                    alert_item["image_url"] = alert_data["snapshot_url"]
                    alert_item["has_image"] = True
                
                # Store in user_alerts collection
                await async_db.user_alerts.update_one(
                    {"user_id": user_id},
                    {
                        "$push": {"alerts": {"$each": [alert_item], "$position": 0}},
                        "$inc": {"alert_count": 1},
                        "$set": {"last_updated": datetime.utcnow()}
                    },
                    upsert=True
                )
            
            print(f"✅ Alert stored for organization {org_id}")
            
        except Exception as e:
            print(f"❌ Store device alert error: {e}")
    
    async def _notify_users_of_alert(self, org_id: str, alert_data: dict):
        """Send real-time notifications to users about new alert"""
        try:
            # Find active users in organization - check both field names
            users_cursor = async_db.users.find({
                "$or": [
                    {"organization_id": org_id},
                    {"org_id": org_id},
                    {"organization_id": int(org_id) if org_id.isdigit() else org_id},
                    {"org_id": int(org_id) if org_id.isdigit() else org_id}
                ]
            })
            
            async for user in users_cursor:
                user_email = user["email"]
                
                # Send WebSocket notification if user is connected
                # This would integrate with your existing WebSocket system
                websocket_alert = {
                    "alert_id": alert_data["alert_id"],
                    "type": alert_data.get("type", alert_data["usecase"]),
                    "message": alert_data.get("message"),
                    "camera_name": alert_data.get("camera_name", "Edge Camera"),
                    "location": alert_data.get("location", "Edge Device"),
                    "confidence": alert_data["confidence"],
                    "priority": self._get_alert_priority(alert_data["usecase"]),
                    "timestamp": alert_data["timestamp"],
                    "source": "edge_device"
                }
                
                # You would call your existing WebSocket notification function here
                # await send_real_time_alert(user_email, websocket_alert)
                
        except Exception as e:
            print(f"❌ User notification error: {e}")
    
    def _get_alert_priority(self, usecase: str) -> str:
        """Get alert priority based on usecase"""
        high_priority = ["fire", "intrusion", "emergency", "fall"]
        medium_priority = ["safety_gear", "restricted_area"]
        
        if any(keyword in usecase.lower() for keyword in high_priority):
            return "critical"
        elif any(keyword in usecase.lower() for keyword in medium_priority):
            return "high"
        else:
            return "medium"

    async def update_device_status(self, device_id: str, status: str, system_stats: dict = None, local_ip: str = None, active_cameras: int = 0):
        """Update device status from heartbeat"""
        try:
            update_data = {
                "last_seen": datetime.utcnow(),
                "status": "ACTIVE" if status == 'online' else "INACTIVE"
            }
            
            if system_stats:
                update_data["system_stats"] = system_stats
            if local_ip:
                update_data["current_ip"] = local_ip
            if active_cameras is not None:
                update_data["active_cameras"] = active_cameras
            
            # Try to find device by device_id first, then by MAC address in device_info
            device_query = {
                "$or": [
                    {"device_id": device_id},
                    {"device_info.mac_address": device_id}
                ]
            }
            
            result = await async_db.approved_devices.update_one(
                device_query,
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                # Update active devices tracking
                if device_id not in self.active_devices and status == 'online':
                    self.active_devices[device_id] = {
                        "last_heartbeat": datetime.utcnow(),
                        "system_stats": system_stats or {},
                        "local_ip": local_ip
                    }
                elif device_id in self.active_devices:
                    self.active_devices[device_id].update({
                        "last_heartbeat": datetime.utcnow(),
                        "system_stats": system_stats or {},
                        "local_ip": local_ip
                    })
            else:
                print(f"⚠️ Device {device_id} not found for status update")
            
            print(f"💓 Device {device_id} status updated: {status}")
            
        except Exception as e:
            print(f"❌ Update device status error: {e}")
    
    async def sync_device_camera(self, device_id: str, camera_data: dict):
        """Sync camera from edge device to cloud"""
        try:
            # Get device info
            device = await async_db.approved_devices.find_one({"device_id": device_id})
            if not device:
                return {"status": "error", "message": "Device not found"}
            
            org_id = device["org_id"]
            
            # Find the first user in this organization to assign camera ownership
            # Handle different organization ID formats and fallback strategies
            user = None
            
            # Try multiple organization matching strategies
            search_queries = [
                # Exact matches
                {"organization_id": org_id},
                {"org_id": org_id},
                {"organizationId": org_id},
                # Convert to int if possible
                {"organization_id": int(org_id) if org_id.isdigit() else org_id},
                {"org_id": int(org_id) if org_id.isdigit() else org_id},
                {"organizationId": int(org_id) if org_id.isdigit() else org_id}
            ]
            
            for query in search_queries:
                user = await async_db.users.find_one(query)
                if user:
                    print(f"✅ Found user {user.get('email')} for org_id {org_id} using query: {query}")
                    break
            
            # If no user found by organization, try to find the admin who approved the device
            if not user:
                print(f"⚠️ No user found for organization {org_id}, trying to find approving admin...")
                approved_by = device.get("approved_by")
                if approved_by:
                    try:
                        user = await async_db.users.find_one({"_id": ObjectId(approved_by)})
                        if user:
                            print(f"✅ Found approving admin {user.get('email')} for camera assignment")
                    except:
                        pass
            
            # Final fallback: assign to any active user (for demo purposes)
            if not user:
                print(f"⚠️ No user found by organization or admin, using fallback to first active user...")
                user = await async_db.users.find_one({"is_active": True})
                if user:
                    print(f"✅ Fallback: Assigned camera to user {user.get('email')}")
            
            if not user:
                print(f"❌ No user found for camera assignment")
                return {"status": "error", "message": "No user found for camera assignment"}
            
            user_id = user["_id"]
            
            # Create unique camera identifier to prevent duplicates
            # Use device_id, edge_camera_id, and a hash of camera name/rtsp_url for uniqueness
            import hashlib
            camera_identifier = f"{camera_data.get('name', 'Edge Camera')}_{camera_data.get('rtsp_url', '')}"
            camera_hash = hashlib.md5(camera_identifier.encode()).hexdigest()[:8]
            unique_camera_key = f"{device_id}_{camera_data.get('id', 'unknown')}_{camera_hash}"
            
            # Extract edge camera ID from different possible fields
            edge_camera_id = camera_data.get("id") or camera_data.get("edge_camera_id") or camera_data.get("camera_id")
            print(f"🔍 DEBUG: Extracted edge_camera_id: {edge_camera_id} from camera_data: {camera_data.get('id')}, {camera_data.get('edge_camera_id')}, {camera_data.get('camera_id')}")
            
            camera_doc = {
                "name": camera_data.get("name", "Edge Camera"),
                "rtsp_url": camera_data.get("rtsp_url", ""),
                "detection_type": camera_data.get("detection_type", "general"),
                "assigned_usecase": camera_data.get("detection_type", "general"),
                "location": camera_data.get("location", "Edge Device"),
                "status": camera_data.get("status", "active"),
                "is_active": True,
                "is_online": camera_data.get("active", True),
                "user_id": user_id,
                "device_id": device_id,
                "source": "edge_device",
                "edge_camera_id": edge_camera_id,
                "unique_camera_key": unique_camera_key,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            # Check if camera already exists using unique_camera_key first
            existing_camera = await async_db.cameras.find_one({
                "unique_camera_key": unique_camera_key
            })
            
            # If not found by unique key, check by edge_camera_id and device_id for backward compatibility
            if not existing_camera:
                # Look for cameras with same edge_camera_id and device_id
                potential_duplicates = await async_db.cameras.find({
                    "edge_camera_id": camera_data.get("id"),
                    "device_id": device_id
                }).to_list(length=None)
                
                # If we found potential duplicates, check if any match our exact camera
                for duplicate in potential_duplicates:
                    duplicate_name = duplicate.get("name", "")
                    duplicate_rtsp = duplicate.get("rtsp_url", "")
                    
                    # If name and RTSP URL match exactly, this is the same camera
                    if (duplicate_name == camera_data.get("name", "Edge Camera") and 
                        duplicate_rtsp == camera_data.get("rtsp_url", "")):
                        existing_camera = duplicate
                        # Update the existing camera with unique_camera_key for future syncs
                        await async_db.cameras.update_one(
                            {"_id": existing_camera["_id"]},
                            {"$set": {"unique_camera_key": unique_camera_key}}
                        )
                        break
            
            if existing_camera:
                # Update existing camera (exclude _id from update)
                # Extract edge camera ID for update
                edge_camera_id = camera_data.get("id") or camera_data.get("edge_camera_id") or camera_data.get("camera_id")
                
                update_fields = {
                    "name": camera_data.get("name", "Edge Camera"),
                    "rtsp_url": camera_data.get("rtsp_url", ""),
                    "location": camera_data.get("location", "Edge Device"),
                    "is_online": camera_data.get("active", True),
                    "status": camera_data.get("status", "active"),
                    "edge_camera_id": edge_camera_id,
                    "updated_at": datetime.utcnow()
                }
                
                await async_db.cameras.update_one(
                    {"_id": existing_camera["_id"]},
                    {"$set": update_fields}
                )
                camera_id = str(existing_camera["_id"])
                print(f"📹 Updated existing camera {camera_data.get('name')} from device {device_id}, camera_id: {camera_id}")
            else:
                # Insert new camera (let MongoDB generate _id)
                result = await async_db.cameras.insert_one(camera_doc)
                camera_id = str(result.inserted_id)
                print(f"📹 Created new camera {camera_data.get('name')} from device {device_id}, camera_id: {camera_id}")
            
            # Find all users in this organization and create permissions
            # Use the same user for permissions to ensure consistency
            users_to_grant_permissions = [user]
            
            # Try to find other users in the same organization if possible
            try:
                user_org_id = user.get("organization_id") or user.get("org_id") or user.get("organizationId")
                if user_org_id:
                    additional_users_cursor = async_db.users.find({
                        "$or": [
                            {"organization_id": user_org_id},
                            {"org_id": user_org_id},
                            {"organizationId": user_org_id}
                        ]
                    })
                    async for additional_user in additional_users_cursor:
                        if str(additional_user["_id"]) != str(user["_id"]):
                            users_to_grant_permissions.append(additional_user)
            except Exception as e:
                print(f"⚠️ Could not find additional users for permissions: {e}")
            
            # Create permissions for each user
            for perm_user in users_to_grant_permissions:
                user_id_str = str(perm_user["_id"])
                
                permission_doc = {
                    "user_id": user_id_str,
                    "camera_id": camera_id,
                    "permission_type": "full",
                    "granted_by": "system",
                    "granted_at": datetime.utcnow()
                }
                
                await async_db.camera_permissions.update_one(
                    {"user_id": user_id_str, "camera_id": camera_id},
                    {"$set": permission_doc},
                    upsert=True
                )
                print(f"✅ Created camera permission for user {perm_user.get('email')}")
            
            print(f"🔍 DEBUG: Final camera_id being returned: {camera_id}")
            return {"status": "success", "message": "Camera synced successfully", "camera_id": camera_id}
            
        except Exception as e:
            print(f"❌ Sync device camera error: {e}, full error: {e}")
            return {"status": "error", "message": str(e)}
    
    async def find_device_by_camera(self, camera_id: str):
        """Find device that has a specific camera"""
        try:
            # Look for camera in user_cameras collection with edge device info
            camera_doc = await async_db.user_cameras.find_one({
                "cameras.edge_camera_id": camera_id
            })
            
            if camera_doc:
                # Find the specific camera
                for camera in camera_doc.get("cameras", []):
                    if camera.get("edge_camera_id") == camera_id:
                        device_id = camera.get("device_id")
                        if device_id:
                            # Get device info
                            device = await async_db.approved_devices.find_one({"device_id": device_id})
                            return device
            
            return None
            
        except Exception as e:
            print(f"❌ Find device by camera error: {e}")
            return None
    
    async def get_device_status(self, device_id: str):
        """Get device approval status with authentication details"""
        try:
            # Check if device is approved
            approved_device = await async_db.approved_devices.find_one({"device_id": device_id})
            if approved_device:
                # Get user info for this organization
                org_id = approved_device.get("org_id")
                user = None
                
                # Try to find user by organization ID
                if org_id:
                    search_queries = [
                        {"organization_id": org_id},
                        {"org_id": org_id},
                        {"organizationId": org_id},
                        {"organization_id": int(org_id) if org_id.isdigit() else org_id},
                        {"org_id": int(org_id) if org_id.isdigit() else org_id}
                    ]
                    
                    for query in search_queries:
                        user = await async_db.users.find_one(query)
                        if user:
                            break
                
                # Fallback to approving admin
                if not user:
                    approved_by = approved_device.get("approved_by")
                    if approved_by:
                        try:
                            user = await async_db.users.find_one({"_id": ObjectId(approved_by)})
                        except:
                            pass
                
                return {
                    "status": "APPROVED",
                    "device_token": approved_device.get("agent_token"),
                    "user_id": str(user["_id"]) if user else None,
                    "org_id": org_id,
                    "approved_at": approved_device["approved_at"].isoformat()
                }
            
            # Check if device is pending
            pending_device = await async_db.pending_devices.find_one({"device_id": device_id})
            if pending_device:
                return {
                    "status": "PENDING_APPROVAL",
                    "org_id": pending_device.get("org_id"),
                    "created_at": pending_device["created_at"].isoformat()
                }
            
            return {"status": "NOT_FOUND"}
            
        except Exception as e:
            print(f"❌ Get device status error: {e}")
            return {"status": "ERROR", "message": str(e)}

# Global instance
edge_device_manager = EdgeDeviceManager()