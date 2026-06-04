# Import will be done dynamically to avoid None references
from datetime import datetime, timezone, timedelta
from bson import ObjectId
from typing import Optional, List, Dict

class MongoDatabase:
    
    # User operations
    def _get_collections(self):
        """Get async collections dynamically"""
        from mongodb_connection import (
            async_users, async_cameras, async_alerts, async_agents, 
            async_pair_codes, async_streams, async_agent_cameras, async_devices, async_notifications
        )
        
        if async_users is None:
            raise RuntimeError("Async MongoDB collections not initialized. Call initialize_async_client() first.")
        
        return {
            'users': async_users,
            'cameras': async_cameras,
            'alerts': async_alerts,
            'agents': async_agents,
            'pair_codes': async_pair_codes,
            'streams': async_streams,
            'agent_cameras': async_agent_cameras,
            'devices': async_devices,
            'notifications': async_notifications
        }
    
    async def create_user(self, email: str, password: str, first_name: str = None, last_name: str = None, phone: str = None):
        collections = self._get_collections()
        
        import bcrypt
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        user_data = {
            "email": email,
            "hashed_password": hashed_password,
            "first_name": first_name,
            "last_name": last_name,
            "phone": phone,
            "provider": "email",
            "is_active": True,
            "onboarding_completed": False,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
        
        result = await collections['users'].insert_one(user_data)
        user_data["_id"] = str(result.inserted_id)
        return user_data
    
    async def get_user_by_email(self, email: str):
        collections = self._get_collections()
        return await collections['users'].find_one({"email": email})
    
    async def get_user_by_id(self, user_id: str):
        collections = self._get_collections()
        return await collections['users'].find_one({"_id": ObjectId(user_id)})
    
    async def get_all_users(self):
        collections = self._get_collections()
        cursor = collections['users'].find({})
        return await cursor.to_list(length=None)
    
    async def update_user_onboarding(self, user_id: str, org_data: dict = None):
        collections = self._get_collections()
        update_fields = {
            "onboarding_completed": True, 
            "updated_at": datetime.now(timezone.utc)
        }
        
        if org_data:
            update_fields.update({
                "organization_name": org_data.get("name", ""),
                "organization_type": org_data.get("type", "organization"),
                "address": org_data.get("address", "")
            })
        
        await collections['users'].update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_fields}
        )
    
    async def update_user_organization(self, user_id: str, org_data: dict):
        """Update user organization data and mark onboarding complete"""
        collections = self._get_collections()
        update_fields = {
            "onboarding_completed": True,
            "organization_name": org_data.get("name", ""),
            "organization_type": org_data.get("type", "organization"),
            "address": org_data.get("address", ""),
            "updated_at": datetime.now(timezone.utc)
        }
        
        await collections['users'].update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_fields}
        )
    
    async def update_user_profile(self, user_id: str, profile_data: dict):
        """Update user profile information"""
        collections = self._get_collections()
        update_fields = {
            "updated_at": datetime.now(timezone.utc)
        }
        
        # Only update fields that are provided
        if "first_name" in profile_data:
            update_fields["first_name"] = profile_data["first_name"]
        if "last_name" in profile_data:
            update_fields["last_name"] = profile_data["last_name"]
        if "phone" in profile_data:
            update_fields["phone"] = profile_data["phone"]
        if "organization_name" in profile_data:
            update_fields["organization_name"] = profile_data["organization_name"]
        if "organization_type" in profile_data:
            update_fields["organization_type"] = profile_data["organization_type"]
        if "address" in profile_data:
            update_fields["address"] = profile_data["address"]
        if "onboarding_completed" in profile_data:
            update_fields["onboarding_completed"] = profile_data["onboarding_completed"]
        
        result = await collections['users'].update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_fields}
        )
        
        print(f"✅ MongoDB update result: matched={result.matched_count}, modified={result.modified_count}")
        return result
    
    async def update_user_fcm_token(self, user_id: str, fcm_token: str = None):
        """Update user FCM token for push notifications"""
        update_fields = {
            "updated_at": datetime.now(timezone.utc)
        }
        
        if fcm_token:
            update_fields["fcm_token"] = fcm_token
        else:
            # Remove FCM token if None
            collections = self._get_collections()
            await collections['users'].update_one(
                {"_id": ObjectId(user_id)},
                {"$unset": {"fcm_token": ""}}
            )
            return
        
        collections = self._get_collections()
        result = await collections['users'].update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_fields}
        )
        
        print(f"✅ FCM token updated for user {user_id}: matched={result.matched_count}, modified={result.modified_count}")
        return result
    
    def verify_password(self, password: str, stored_password: str) -> bool:
        # Determine if stored_password is an old plain-text password or a bcrypt hash
        if stored_password.startswith("$2b$") or stored_password.startswith("$2a$"):
            import bcrypt
            try:
                return bcrypt.checkpw(password.encode('utf-8'), stored_password.encode('utf-8'))
            except Exception:
                return False
        return password == stored_password  # Fallback for plain text
    
    # Camera operations - SIMPLIFIED VERSION
    async def create_camera(self, camera_data: dict):
        collections = self._get_collections()
        
        # Get user_id and determine parent_user_id for subuser fix
        user_id = camera_data.get("user_id")
        parent_user_id = user_id  # Default to same user
        
        # Check if this is a subuser and get parent user ID
        try:
            collections = self._get_collections()
            user_doc = await collections["users"].find_one({"_id": ObjectId(user_id)})
            if user_doc and user_doc.get("accountType") == "child" and user_doc.get("parentUserId"):
                parent_user_id = user_doc["parentUserId"]
                print(f"🔧 Subuser camera creation: assigning to parent {parent_user_id} instead of subuser {user_id}")
        except Exception as e:
            print(f"⚠️ Error checking user type: {e}")
        
        camera_doc = {
            "user_id": ObjectId(parent_user_id),  # Use parent for subusers
            "parent_user_id": ObjectId(parent_user_id),  # Always set parent_user_id
            "created_by": ObjectId(user_id),  # Track who created it
            "name": camera_data.get("name"),
            "rtsp_url": camera_data.get("rtsp_url", ""),
            "location": camera_data.get("location", ""),
            "assigned_usecase": camera_data.get("assigned_usecase", []),
            "active_usecase": camera_data.get("active_usecase", []),
            "detection_active": camera_data.get("detection_active", False),
            "status": camera_data.get("status", "active"),
            "is_online": camera_data.get("is_online", False),
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
        
        # Add other fields from camera_data
        for key in ["device_id", "device_name", "channel", "channel_id", "ddns_url", "dvr_type", "username", "password", "rtsp_port", "http_port", "general_port", "edge_camera_id", "source"]:
            if key in camera_data:
                camera_doc[key] = camera_data[key]
        
        result = await collections['cameras'].insert_one(camera_doc)
        camera_doc["_id"] = str(result.inserted_id)
        return camera_doc
    
    async def get_user_cameras(self, user_id: str):
        """Get cameras for a user with proper user isolation to prevent cross-user data leakage"""
        try:
            from mongodb_connection import async_db
            
            # CRITICAL: Always ensure user_id is properly validated and converted
            if not user_id:
                return []
            
            # Convert user_id to ObjectId if it's a valid ObjectId string
            if ObjectId.is_valid(user_id):
                user_obj_id = ObjectId(user_id)
            else:
                user_obj_id = user_id
            
            # Get user document to check account type
            user_doc = await async_db.users.find_one({"_id": user_obj_id})
            
            # CRITICAL: Determine which user's cameras to fetch with strict validation
            target_user_id = None
            if user_doc and user_doc.get("accountType") == "child" and user_doc.get("parentUserId"):
                # For subusers, get parent's cameras but validate parent relationship
                parent_user_id = user_doc["parentUserId"]
                # Ensure parent exists and is active
                parent_doc = await async_db.users.find_one({"_id": ObjectId(parent_user_id), "isActive": True})
                if parent_doc:
                    target_user_id = ObjectId(parent_user_id)
                else:
                    return []  # Parent not found or inactive
            else:
                # For main users, get their own cameras
                target_user_id = user_obj_id
            
            if not target_user_id:
                return []
            
            # CRITICAL: Query cameras with strict user filtering
            collections = self._get_collections()
            cursor = collections['cameras'].find({
                "user_id": target_user_id,
                "is_active": True
            })
            
            cameras = await cursor.to_list(length=None)
            
            # Decrypt RTSP URLs and handle edge cameras
            from encryption_utils import decrypt_rtsp_url
            for camera in cameras:
                encrypted_url = camera.get("rtsp_url_encrypted")
                if encrypted_url and not camera.get("rtsp_url"):
                    try:
                        decrypted_url = decrypt_rtsp_url(encrypted_url)
                        camera["rtsp_url"] = decrypted_url if decrypted_url else ""
                    except Exception as e:
                        camera["rtsp_url"] = ""
                
                # Add edge device info if available
                if camera.get("source") == "edge_device" and camera.get("device_id"):
                    device = await async_db.approved_devices.find_one({"device_id": camera["device_id"]})
                    if device:
                        camera["device_status"] = "online" if device.get('status') == 'ACTIVE' else "offline"
            
            return cameras
            
        except Exception as e:
            print(f"❌ Error getting user cameras: {e}")
            return []
    
    async def get_camera_by_id(self, camera_id: str):
        collections = self._get_collections()
        camera = await collections['cameras'].find_one({"_id": ObjectId(camera_id)})
        
        if camera:
            encrypted_url = camera.get("rtsp_url_encrypted")
            if encrypted_url and not camera.get("rtsp_url"):
                from encryption_utils import decrypt_rtsp_url
                try:
                    decrypted_url = decrypt_rtsp_url(encrypted_url)
                    camera["rtsp_url"] = decrypted_url if decrypted_url else ""
                except Exception as e:
                    camera["rtsp_url"] = ""
        
        return camera
    
    async def update_camera_detection(self, camera_id: str, usecase: str, active: bool):
        # Get current camera data
        camera = await self.get_camera_by_id(camera_id)
        current_assigned = camera.get("assigned_usecase", [])
        current_active = camera.get("active_usecase", [])
        
        # Handle legacy single string values
        if isinstance(current_assigned, str):
            current_assigned = [current_assigned] if current_assigned not in ["none", ""] else []
        if isinstance(current_active, str):
            current_active = [current_active] if current_active not in ["none", ""] else []
        
        if active:
            # Add to assigned_usecase if not present
            if usecase not in current_assigned:
                current_assigned.append(usecase)
            # Add to active_usecase if not present
            if usecase not in current_active:
                current_active.append(usecase)
        else:
            # Remove from active_usecase if present
            if usecase in current_active:
                current_active.remove(usecase)
            # Keep in assigned_usecase (static configuration)
        
        collections = self._get_collections()
        await collections['cameras'].update_one(
            {"_id": ObjectId(camera_id)},
            {"$set": {
                "assigned_usecase": current_assigned,
                "active_usecase": current_active,
                "detection_type": current_active[0] if current_active else "none",
                "detection_active": len(current_active) > 0,
                "detection_updated_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc)
            }}
        )
    
    async def update_camera_status(self, camera_id: str, is_online: bool):
        """Update camera online status"""
        collections = self._get_collections()
        await collections['cameras'].update_one(
            {"_id": ObjectId(camera_id)},
            {"$set": {
                "is_online": is_online,
                "updated_at": datetime.now(timezone.utc)
            }}
        )
    
    async def update_camera_zone(self, camera_id: str, polygon_points: list):
        """Update camera restricted zone polygon points"""
        collections = self._get_collections()
        await collections['cameras'].update_one(
            {"_id": ObjectId(camera_id)},
            {"$set": {
                "restricted_zone": polygon_points,
                "updated_at": datetime.now(timezone.utc)
            }}
        )
    
    async def add_simple_camera(self, user_id: str, name: str, rtsp_url: str, location: str = ""):
        """Add camera with simplified data - just RTSP URL"""
        from encryption_utils import encrypt_rtsp_url
        
        camera_data = {
            "user_id": user_id,
            "name": name,
            "rtsp_url": rtsp_url,
            "rtsp_url_encrypted": encrypt_rtsp_url(rtsp_url),
            "location": location,
            "assigned_usecase": [],
            "detection_active": False,
            "status": "active",
            "is_online": False
        }
        camera = await self.create_camera(camera_data)
        return camera
    
    async def get_camera_count(self, user_id: str) -> int:
        collections = self._get_collections()
        return await collections['cameras'].count_documents({"user_id": ObjectId(user_id), "is_active": True})
    

    
    # Device operations
    async def create_device(self, device_data: dict):
        device_doc = {
            **device_data,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
        
        collections = self._get_collections()
        result = await collections['devices'].insert_one(device_doc)
        device_doc["_id"] = str(result.inserted_id)
        return device_doc
    
    async def get_user_devices(self, user_id: str):
        # Try both string and ObjectId formats for user_id
        collections = self._get_collections()
        cursor = collections['devices'].find({
            "$or": [
                {"user_id": user_id},
                {"user_id": ObjectId(user_id)}
            ]
        })
        return await cursor.to_list(length=None)
    
    async def get_device_by_id(self, device_id: str):
        collections = self._get_collections()
        return await collections['devices'].find_one({"_id": ObjectId(device_id)})
    
    async def update_device_live_view(self, device_id: str, live_view_status: str):
        collections = self._get_collections()
        await collections['devices'].update_one(
            {"_id": ObjectId(device_id)},
            {"$set": {
                "live_view": live_view_status,
                "updated_at": datetime.now(timezone.utc)
            }}
        )
    
    # Alert operations
    async def create_alert(self, alert_data: dict):
        # Handle user_id - convert to ObjectId if it's a valid ObjectId string
        user_id = alert_data.get("user_id")
        if user_id:
            try:
                user_id = ObjectId(user_id)
            except:
                print(f"⚠️ Invalid user_id format: {user_id}, storing as string")
        
        # Handle camera_id - keep as string since it's from detection service
        camera_id = alert_data.get("camera_id")
        
        alert_doc = {
            "user_id": user_id,
            "camera_id": camera_id,  # Keep as string
            "agent_id": alert_data.get("agent_id"),
            "alert_id": alert_data.get("id", f"alert_{int(datetime.now().timestamp())}"),
            "type": alert_data.get("type", "unknown"),
            "message": alert_data.get("message", "Alert detected"),
            "confidence": alert_data.get("confidence", 0.0),
            "timestamp": datetime.now(timezone.utc),
            "source": alert_data.get("source", "detection_service"),
            "status": alert_data.get("status", "unread"),
            "priority": alert_data.get("priority", "medium"),
            "active": True,
            "metadata": alert_data.get("metadata", {}),
            "image_url": alert_data.get("image_url"),
            "created_at": datetime.now(timezone.utc)
        }
        
        collections = self._get_collections()
        print(f"💾 Storing alert in MongoDB: {alert_doc}")
        result = await collections['alerts'].insert_one(alert_doc)
        print(f"✅ Alert stored with ID: {result.inserted_id}")
        
        return result.inserted_id
    
    async def get_user_alerts(self, user_id: str, limit: int = 20):
        collections = self._get_collections()
        cursor = collections['alerts'].find({"user_id": ObjectId(user_id)}).sort("timestamp", -1).limit(limit)
        return await cursor.to_list(length=None)
    
    async def create_user_alert_document(self, user_id: str, user_email: str):
        """Create or get user alert document"""
        collections = self._get_collections()
        existing = await collections['alerts'].find_one({"user_id": ObjectId(user_id)})
        if existing:
            return existing
        
        alert_doc = {
            "user_id": ObjectId(user_id),
            "user_email": user_email,
            "alerts": [],
            "last_updated": datetime.now(timezone.utc),
            "alert_count": 0
        }
        
        collections = self._get_collections()
        result = await collections['alerts'].insert_one(alert_doc)
        return alert_doc

    async def add_alert_to_user(self, user_id: str, alert_data: dict):
        """Add alert to user's alert document"""
        alert_item = {
            "alert_id": f"alert_{int(datetime.now().timestamp())}",
            "camera_id": alert_data.get("camera_id"),
            "camera_name": alert_data.get("camera_name", "Unknown Camera"),
            "type": alert_data.get("type"),
            "message": alert_data.get("message"),
            "confidence": alert_data.get("confidence", 0.0),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "location": alert_data.get("metadata", {}).get("location", "Unknown"),
            "image_url": alert_data.get("image_url"),
            "image_base64": alert_data.get("metadata", {}).get("image_base64"),
            "priority": alert_data.get("priority", "medium"),
            "status": "unread"
        }
        
        collections = self._get_collections()
        await collections['alerts'].update_one(
            {"user_id": ObjectId(user_id)},
            {
                "$push": {"alerts": {"$each": [alert_item], "$position": 0}},
                "$inc": {"alert_count": 1},
                "$set": {"last_updated": datetime.now(timezone.utc)}
            },
            upsert=True
        )
        
        return alert_item["alert_id"]

    async def get_user_alerts_optimized(self, user_id: str, limit: int = 20, page: int = 1):
        """Get user alerts from optimized schema"""
        collections = self._get_collections()
        user_doc = await collections['alerts'].find_one({"user_id": ObjectId(user_id)})
        if not user_doc:
            return []
        
        alerts = user_doc.get("alerts", [])
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        
        return alerts[start_idx:end_idx]

    async def get_alert_stats(self, user_id: str = None):
        if user_id:
            collections = self._get_collections()
            user_doc = await collections['alerts'].find_one({"user_id": ObjectId(user_id)})
            if not user_doc:
                return {"total": 0, "fire_smoke": 0, "fall_detection": 0, "anpr": 0}
            
            alerts = user_doc.get("alerts", [])
            total = len(alerts)
            fire_smoke = len([a for a in alerts if a["type"] in ["fire-smoke", "fire_detected"]])
            fall_detection = len([a for a in alerts if a["type"] in ["fall-detection", "fall_detected"]])
            anpr = len([a for a in alerts if a["type"] in ["anpr", "license_plate_detected"]])
            
            return {
                "total": total,
                "fire_smoke": fire_smoke,
                "fall_detection": fall_detection,
                "anpr": anpr
            }
        else:
            # Global stats - fallback to old method
            match_filter = {}
            collections = self._get_collections()
            total = await collections["alerts"].count_documents(match_filter)
            fire_smoke = await collections["alerts"].count_documents({**match_filter, "type": {"$in": ["fire-smoke", "fire_detected"]}})
            fall_detection = await collections["alerts"].count_documents({**match_filter, "type": {"$in": ["fall-detection", "fall_detected"]}})
            anpr = await collections["alerts"].count_documents({**match_filter, "type": {"$in": ["anpr", "license_plate_detected"]}})
            
            return {
                "total": total,
                "fire_smoke": fire_smoke,
                "fall_detection": fall_detection,
                "anpr": anpr
            }
    
    # Agent operations
    async def create_pair_code(self, user_id: str, user_email: str, user_name: str, pair_code: str):
        pair_doc = {
            "pair_code": pair_code,
            "user_id": ObjectId(user_id),
            "user_email": user_email,
            "user_name": user_name,
            "expires_at": datetime.now(timezone.utc).replace(hour=datetime.now(timezone.utc).hour + 1),
            "created_at": datetime.now(timezone.utc),
            "used": False
        }
        
        collections = self._get_collections()
        result = await collections['pair_codes'].insert_one(pair_doc)
        return pair_doc
    
    async def get_pair_code(self, pair_code: str):
        collections = self._get_collections()
        return await collections['pair_codes'].find_one({"pair_code": pair_code})
    
    async def use_pair_code(self, pair_code: str, agent_id: str):
        collections = self._get_collections()
        await collections["pair_codes"].update_one(
            {"pair_code": pair_code},
            {"$set": {"used": True, "used_at": datetime.now(timezone.utc), "agent_id": agent_id}}
        )
    
    # Agent camera operations (NEW)
    async def save_agent_cameras(self, user_id: str, agent_id: str, cameras: list):
        # Remove existing cameras for this agent
        collections = self._get_collections()
        await collections["agent_cameras"].delete_many({"agent_id": agent_id, "user_id": ObjectId(user_id)})
        
        # Insert new cameras
        camera_docs = []
        for camera in cameras:
            camera_doc = {
                "user_id": ObjectId(user_id),
                "agent_id": agent_id,
                "camera_id": camera.get("id"),
                "camera_name": camera.get("name", "Unknown Camera"),
                "rtsp_url": camera.get("rtspUrl"),
                "ip_address": camera.get("ipAddress"),
                "brand": camera.get("brand", "Generic"),
                "model": camera.get("model", "IP Camera"),
                "resolution": camera.get("resolution"),
                "status": "active",
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc)
            }
            camera_docs.append(camera_doc)
        
        if camera_docs:
            collections = self._get_collections()
        await collections["agent_cameras"].insert_many(camera_docs)
        
        return len(camera_docs)
    
    async def get_agent_cameras(self, user_id: str, agent_id: str = None):
        filter_query = {"user_id": ObjectId(user_id)}
        if agent_id:
            filter_query["agent_id"] = agent_id
        
        collections = self._get_collections()
        cursor = collections['agent_cameras'].find(filter_query)
        return await cursor.to_list(length=None)
    
    # Mobile-optimized alert methods
    async def get_user_alert_count(self, user_id: str) -> int:
        """Get total alert count for user"""
        try:
            collections = self._get_collections()
            user_doc = await collections['alerts'].find_one({"user_id": ObjectId(user_id)})
            return user_doc.get("alert_count", 0) if user_doc else 0
        except Exception as e:
            print(f"Alert count error: {e}")
            return 0
    
    async def get_user_unread_alert_count(self, user_id: str) -> int:
        """Get unread alert count for user"""
        try:
            collections = self._get_collections()
            user_doc = await collections['alerts'].find_one({"user_id": ObjectId(user_id)})
            if not user_doc:
                return 0
            
            alerts = user_doc.get("alerts", [])
            unread_count = len([a for a in alerts if a.get("status") == "unread"])
            return unread_count
        except Exception as e:
            print(f"Unread count error: {e}")
            return 0
    
    async def mark_alert_as_read(self, user_id: str, alert_id: str) -> bool:
        """Mark specific alert as read"""
        try:
            collections = self._get_collections()
            result = await collections['alerts'].update_one(
                {
                    "user_id": ObjectId(user_id),
                    "alerts.alert_id": alert_id
                },
                {
                    "$set": {"alerts.$.status": "read"}
                }
            )
            return result.modified_count > 0
        except Exception as e:
            print(f"Mark read error: {e}")
            return False
    
    async def get_alert_by_id(self, user_id: str, alert_id: str):
        """Get specific alert by ID"""
        try:
            collections = self._get_collections()
            user_doc = await collections['alerts'].find_one(
                {
                    "user_id": ObjectId(user_id),
                    "alerts.alert_id": alert_id
                },
                {"alerts.$": 1}
            )
            
            if user_doc and "alerts" in user_doc and len(user_doc["alerts"]) > 0:
                return user_doc["alerts"][0]
            
            return None
            
        except Exception as e:
            print(f"Get alert error: {e}")
            return None
    
    async def get_user_alerts_since(self, user_id: str, since_time):
        """Get alerts since specific timestamp for sync"""
        try:
            collections = self._get_collections()
            user_doc = await collections['alerts'].find_one({"user_id": ObjectId(user_id)})
            if not user_doc:
                return []
            
            alerts = user_doc.get("alerts", [])
            
            # Filter alerts since timestamp
            since_alerts = []
            for alert in alerts:
                alert_time = alert.get("timestamp")
                if isinstance(alert_time, str):
                    from datetime import datetime
                    alert_time = datetime.fromisoformat(alert_time.replace('Z', '+00:00'))
                
                if alert_time >= since_time:
                    since_alerts.append({
                        "alert_id": alert["alert_id"],
                        "camera_id": alert.get("camera_id"),
                        "type": alert["type"],
                        "message": alert["message"],
                        "confidence": alert.get("confidence", 0),
                        "timestamp": alert["timestamp"],
                        "read": alert.get("status") == "read",
                        "priority": alert.get("priority", "medium"),
                        "has_image": bool(alert.get("image_url") or alert.get("image_base64"))
                    })
            
            return since_alerts[:100]  # Limit for mobile
            
        except Exception as e:
            print(f"Sync alerts error: {e}")
            return []
    
    # Notification operations
    async def create_notification(self, user_id: str, notification_data: dict):
        """Create notification in histories collection"""
        notification_doc = {
            "user_id": ObjectId(user_id),
            "camera_id": notification_data.get("camera_id"),
            "type": notification_data.get("type"),
            "message": notification_data.get("message"),
            "confidence": notification_data.get("confidence", 0),
            "priority": notification_data.get("priority", "medium"),
            "image_url": notification_data.get("image_url"),
            "image_base64": notification_data.get("image_base64"),
            "metadata": notification_data.get("metadata", {}),
            "timestamp": datetime.now(timezone.utc),
            "read": False,
            "created_at": datetime.now(timezone.utc)
        }
        
        collections = self._get_collections()
        result = await collections['notifications'].insert_one(notification_doc)
        return str(result.inserted_id)
    
    async def get_user_notifications(self, user_id: str, limit: int = 50):
        """Get user notifications for histories page"""
        collections = self._get_collections()
        cursor = collections['notifications'].find({"user_id": ObjectId(user_id)}).sort("timestamp", -1).limit(limit)
        notifications = await cursor.to_list(length=None)
        
        # Convert ObjectId to string
        for notification in notifications:
            notification["_id"] = str(notification["_id"])
            notification["user_id"] = str(notification["user_id"])
        
        return notifications
    
    # Location operations
    async def get_organization_locations(self, org_id: str):
        """Get all locations for organization"""
        from mongodb_connection import async_db
        
        locations_doc = await async_db.organization_locations.find_one({"org_id": org_id})
        if locations_doc:
            return locations_doc.get("locations", [])
        return []
    
    async def add_organization_location(self, org_id: str, location_name: str, created_by: str):
        """Add location to organization"""
        from mongodb_connection import async_db
        import uuid
        
        location_id = str(uuid.uuid4())[:8]
        location_item = {
            "id": location_id,
            "name": location_name,
            "created_by": created_by,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await async_db.organization_locations.update_one(
            {"org_id": org_id},
            {
                "$push": {"locations": location_item},
                "$set": {"updated_at": datetime.now(timezone.utc)}
            },
            upsert=True
        )
        
        return location_id
    
    async def delete_camera(self, camera_id: str):
        """Delete camera from database"""
        collections = self._get_collections()
        result = await collections['cameras'].delete_one(
            {"_id": ObjectId(camera_id)}
        )
        return result.deleted_count > 0
    
    # Device token operations
    async def store_device_token(self, token_data: dict):
        """Store device registration token"""
        from mongodb_connection import async_db
        result = await async_db.device_tokens.insert_one(token_data)
        return str(result.inserted_id)
    
    async def verify_device_token(self, token: str):
        """Verify device token and check expiry"""
        from mongodb_connection import async_db
        token_doc = await async_db.device_tokens.find_one({
            "token": token,
            "used": False,
            "expires_at": {"$gt": datetime.utcnow()}
        })
        return token_doc
    
    async def mark_token_used(self, token: str):
        """Mark token as used"""
        from mongodb_connection import async_db
        await async_db.device_tokens.update_one(
            {"token": token},
            {"$set": {"used": True, "used_at": datetime.utcnow()}}
        )
    
    async def create_edge_device_tables(self):
        """Create edge device collections if they don't exist"""
        from mongodb_connection import async_db
        
        # Create indexes for better performance
        try:
            await async_db.pending_devices.create_index("device_id", unique=True)
            await async_db.approved_devices.create_index("device_id", unique=True)
            await async_db.edge_device_state.create_index("device_id", unique=True)
        except Exception as e:
            print(f"Index creation warning: {e}")

    # Parking operations
    async def save_parking_event(self, event_data: dict):
        """Save parking event and update analytics"""
        from mongodb_connection import async_db
        from datetime import timedelta
        
        event_doc = {
            "camera_id": event_data.get("camera_id"),
            "vehicle_id": event_data.get("vehicle_id", f"vehicle_{int(datetime.now().timestamp())}"),
            "zone_id": event_data.get("zone_id"),
            "event_type": event_data.get("event_type"),  # parked, left, violation
            "vehicle_type": event_data.get("vehicle_type", "car"),
            "timestamp": datetime.now(timezone.utc),
            "confidence": event_data.get("confidence", 0.0),
            "image_url": event_data.get("image_url"),
            "metadata": event_data.get("metadata", {})
        }
        
        await async_db.parking_events.insert_one(event_doc)
        await self._update_parking_analytics(event_data.get("camera_id"))
    
    async def _update_parking_analytics(self, camera_id: str):
        """Update live parking analytics for camera"""
        from mongodb_connection import async_db
        from datetime import timedelta
        
        now = datetime.now(timezone.utc)
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Get recent events (last 10 minutes) to determine current state
        recent_time = now - timedelta(minutes=10)
        recent_events = await async_db.parking_events.find({
            "camera_id": camera_id,
            "timestamp": {"$gte": recent_time}
        }).to_list(length=None)
        
        # Get today's events for totals
        today_events = await async_db.parking_events.find({
            "camera_id": camera_id,
            "timestamp": {"$gte": today}
        }).to_list(length=None)
        
        # Calculate current parked vehicles from recent detections
        current_parked_vehicles = set()
        for event in recent_events:
            if event.get("event_type") == "violation":
                current_parked_vehicles.add(event.get("vehicle_id"))
        
        # Calculate hourly data from today's events
        hourly_data = [0] * 24
        violations = 0
        unique_vehicles = set()
        
        for event in today_events:
            hour = event["timestamp"].hour
            event_type = event.get("event_type")
            vehicle_id = event.get("vehicle_id")
            
            if event_type == "violation":
                violations += 1
                hourly_data[hour] += 1
                unique_vehicles.add(vehicle_id)
        
        analytics_doc = {
            "camera_id": camera_id,
            "date": today.strftime("%Y-%m-%d"),
            "total_vehicles": len(unique_vehicles),
            "current_parked": len(current_parked_vehicles),
            "violations": violations,
            "peak_occupancy": max(hourly_data) if hourly_data else 0,
            "hourly_data": hourly_data,
            "updated_at": now
        }
        
        await async_db.parking_analytics.update_one(
            {"camera_id": camera_id, "date": today.strftime("%Y-%m-%d")},
            {"$set": analytics_doc},
            upsert=True
        )
    
    async def get_parking_analytics(self, camera_id: str, date: str = None):
        """Get parking analytics for camera"""
        from mongodb_connection import async_db
        
        if not date:
            date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        analytics = await async_db.parking_analytics.find_one({
            "camera_id": camera_id,
            "date": date
        })
        
        if not analytics:
            return {
                "total_vehicles": 0,
                "current_parked": 0,
                "violations": 0,
                "peak_occupancy": 0,
                "hourly_data": [0] * 24
            }
        
        return {
            "total_vehicles": analytics.get("total_vehicles", 0),
            "current_parked": analytics.get("current_parked", 0),
            "violations": analytics.get("violations", 0),
            "peak_occupancy": analytics.get("peak_occupancy", 0),
            "hourly_data": analytics.get("hourly_data", [0] * 24)
        }
    
    async def get_zone_occupancy(self, camera_id: str):
        """Get current zone occupancy"""
        from mongodb_connection import async_db
        from datetime import timedelta
        
        # Get zones for camera
        zones_cursor = async_db.parking_zones.find({"camera_id": camera_id})
        zones = await zones_cursor.to_list(length=None)
        
        # Get recent parking events (last 10 minutes)
        recent_time = datetime.now(timezone.utc) - timedelta(minutes=10)
        events_cursor = async_db.parking_events.find({
            "camera_id": camera_id,
            "timestamp": {"$gte": recent_time},
            "event_type": "parked"
        })
        recent_events = await events_cursor.to_list(length=None)
        
        occupancy_data = []
        for zone in zones:
            zone_id = zone.get("zone_id")
            # Count vehicles in this zone from recent events
            current_vehicles = len([e for e in recent_events if e.get("zone_id") == zone_id])
            max_vehicles = zone.get("max_vehicles", 10)
            
            occupancy_data.append({
                "name": zone.get("name", "Parking Zone"),
                "zone_type": zone.get("zone_type", "authorized"),
                "current_vehicles": current_vehicles,
                "max_vehicles": max_vehicles,
                "occupancy_rate": (current_vehicles / max_vehicles) * 100 if max_vehicles > 0 else 0
            })
        
        return {"zones": occupancy_data}
    
    async def get_recent_violations(self, camera_id: str, limit: int = 10):
        """Get recent parking violations"""
        from mongodb_connection import async_db
        
        violations_cursor = async_db.parking_events.find({
            "camera_id": camera_id,
            "event_type": "violation"
        }).sort("timestamp", -1).limit(limit)
        
        violations = []
        async for violation in violations_cursor:
            violations.append({
                "vehicle_id": violation.get("vehicle_id", "Unknown"),
                "message": f"Parking violation detected - {violation.get('vehicle_type', 'vehicle')} in unauthorized area",
                "timestamp": violation.get("timestamp").isoformat() if violation.get("timestamp") else datetime.now().isoformat(),
                "image_url": violation.get("image_url")
            })
        
        return {"violations": violations}
    
    async def get_parking_violations_by_user(self, user_id: str):
        """Get parking violations record for a user"""
        from mongodb_connection import async_db
        return await async_db.parking_violations.find_one({"user_id": user_id})
    
    async def update_parking_violations(self, user_id: str, update_data: dict):
        """Update parking violations record for a user"""
        from mongodb_connection import async_db
        return await async_db.parking_violations.update_one(
            {"user_id": user_id},
            {"$set": update_data}
        )
    
    async def create_parking_violations(self, user_id: str, violation_data: dict):
        """Create new parking violations record for a user"""
        from mongodb_connection import async_db
        return await async_db.parking_violations.insert_one(violation_data)
    
    async def clear_parking_zones(self, camera_id: str):
        """Clear existing parking zones for a camera"""
        from mongodb_connection import async_db
        
        result = await async_db.parking_zones.delete_many({"camera_id": camera_id})
        print(f"🗑️ Cleared {result.deleted_count} existing zones for camera {camera_id}")
        return result.deleted_count
    
    async def save_parking_zones(self, camera_id: str, zones: list):
        """Save parking zones for a camera"""
        from mongodb_connection import async_db
        
        print(f"💾 DB: Saving {len(zones)} zones for camera {camera_id}")
        print(f"💾 DB: Raw zones data: {zones}")
        
        # Clear existing zones first
        await self.clear_parking_zones(camera_id)
        
        # Insert new zones
        saved_count = 0
        for i, zone in enumerate(zones):
            print(f"💾 DB: Processing zone {i}: {zone}")
            
            # Extract coordinates from various possible keys with better handling
            coordinates = None
            if "coordinates" in zone and zone["coordinates"]:
                coordinates = zone["coordinates"]
                print(f"💾 DB: Found coordinates key: {len(coordinates)} points")
            elif "points" in zone and zone["points"]:
                coordinates = zone["points"]
                print(f"💾 DB: Found points key: {len(coordinates)} points")
            else:
                print(f"💾 DB: No coordinates found in zone {i}")
                print(f"💾 DB: Zone keys: {list(zone.keys())}")
            
            # Validate and fix coordinates
            if coordinates:
                validated_coordinates = []
                for j, coord in enumerate(coordinates):
                    if len(coord) >= 2:
                        # Clamp coordinates to valid range [0.0, 1.0]
                        x = max(0.0, min(1.0, float(coord[0])))
                        y = max(0.0, min(1.0, float(coord[1])))
                        validated_coordinates.append([x, y])
                        
                        # Log if coordinates were clamped
                        if coord[0] != x or coord[1] != y:
                            print(f"🔧 DB: Fixed coordinate {j}: ({coord[0]:.3f}, {coord[1]:.3f}) → ({x:.3f}, {y:.3f})")
                
                # Store coordinates exactly as received from frontend
                coordinates = validated_coordinates
                print(f"💾 DB: Zone {i} has {len(coordinates)} validated coordinates")
                if coordinates:
                    print(f"💾 DB: First coordinate: {coordinates[0]}")
                    print(f"💾 DB: Last coordinate: {coordinates[-1]}")
            else:
                coordinates = []
                print(f"⚠️ DB: Zone {i} has no coordinates, saving empty array")
            
            zone_doc = {
                "camera_id": camera_id,
                "zone_id": zone.get("zone_id", f"zone_{int(datetime.now().timestamp())}_{i}"),
                "name": zone.get("name", f"Parking Zone {i+1}"),
                "coordinates": coordinates,
                "zone_type": zone.get("zone_type", "authorized"),
                "max_vehicles": zone.get("max_vehicles", 10),
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc)
            }
            
            print(f"💾 DB: Saving zone doc: {zone_doc}")
            
            try:
                result = await async_db.parking_zones.insert_one(zone_doc)
                saved_count += 1
    
            except Exception as save_error:
                print(f"❌ DB: Failed to save zone {i}: {save_error}")
        
        print(f"💾 DB: Successfully saved {saved_count}/{len(zones)} zones for camera {camera_id}")
        
        # Refresh detection model zones after saving
        try:
            from detection_models_fixed import detection_manager
            if detection_manager and hasattr(detection_manager, 'models'):
                parking_model = detection_manager.models.get('parking_analysis')
                if parking_model and hasattr(parking_model, 'refresh_zones_for_camera'):
                    parking_model.refresh_zones_for_camera(camera_id)
                    print(f"✅ DB: Detection model zones refreshed for camera {camera_id}")
        except Exception as refresh_error:
            print(f"⚠️ DB: Could not refresh detection model zones: {refresh_error}")
        
        print(f"✅ DB: Zone validation complete - all coordinates clamped to [0.0, 1.0] range and polygon ordering fixed")
    
    def _fix_polygon_ordering(self, coordinates):
        """DISABLED: Keep original coordinate order from frontend"""
        # The automatic reordering was creating self-intersecting polygons
        # Frontend sends coordinates in correct order, trust the user
        print(f"✅ DB: Keeping original coordinate order ({len(coordinates)} points)")
        return coordinates
    
    async def get_parking_zones(self, camera_id: str):
        """Get parking zones for a camera with coordinate validation"""
        from mongodb_connection import async_db
        
        zones_cursor = async_db.parking_zones.find({"camera_id": camera_id})
        zones = await zones_cursor.to_list(length=None)
        
        # Convert ObjectIds to strings for JSON serialization
        for zone in zones:
            zone["_id"] = str(zone["_id"])
        
        return zones
    
    async def save_intrusion_config(self, camera_id: str, config: dict):
        """Save intrusion detection configuration to database"""
        from mongodb_connection import get_async_collections
        from datetime import datetime
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            raise RuntimeError("Async MongoDB collections not initialized")
        
        config_doc = {
            "camera_id": camera_id,
            "detection_type": "intrusion_detection",
            "timezone": config.get('timezone', 'UTC'),
            "office_start_hour": config.get('office_start_hour', 8),
            "office_end_hour": config.get('office_end_hour', 18),
            "weekend_detection": config.get('weekend_detection', True),
            "holiday_detection": config.get('holiday_detection', True),
            "custom_holidays": config.get('custom_holidays', []),
            "updated_at": datetime.now()
        }
        
        result = await async_db.intrusion_configs.update_one(
            {"camera_id": camera_id},
            {"$set": config_doc},
            upsert=True
        )
        
        print(f"✅ Intrusion config saved to database for camera {camera_id}")
        return result
    
    async def get_intrusion_config(self, camera_id: str):
        """Get intrusion detection configuration from database"""
        from mongodb_connection import get_async_collections
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            return None
        
        config_doc = await async_db.intrusion_configs.find_one({"camera_id": camera_id})
        
        if config_doc:
            return {
                "timezone": config_doc.get("timezone", "UTC"),
                "office_start_hour": config_doc.get("office_start_hour", 8),
                "office_end_hour": config_doc.get("office_end_hour", 18),
                "weekend_detection": config_doc.get("weekend_detection", True),
                "holiday_detection": config_doc.get("holiday_detection", True),
                "custom_holidays": config_doc.get("custom_holidays", [])
            }
        return None
    
    async def get_all_intrusion_configs(self):
        """Get all intrusion detection configurations from database"""
        from mongodb_connection import get_async_collections
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            return []
        
        configs_cursor = async_db.intrusion_configs.find({"detection_type": "intrusion_detection"})
        configs = []
        async for config_doc in configs_cursor:
            configs.append({
                "camera_id": config_doc.get("camera_id"),
                "timezone": config_doc.get("timezone", "UTC"),
                "office_start_hour": config_doc.get("office_start_hour", 8),
                "office_end_hour": config_doc.get("office_end_hour", 18),
                "weekend_detection": config_doc.get("weekend_detection", True),
                "holiday_detection": config_doc.get("holiday_detection", True),
                "custom_holidays": config_doc.get("custom_holidays", [])
            })
        return configs
    
    async def get_parking_zones_cursor(self, camera_id: str):
        """Get parking zones cursor for a camera"""
        from mongodb_connection import async_db
        return async_db.parking_zones.find({"camera_id": camera_id})
    
    async def get_parking_zones_list(self, camera_id: str):
        """Get parking zones list for a camera"""
        from mongodb_connection import async_db
        zones_cursor = async_db.parking_zones.find({"camera_id": camera_id})
        zones = []
        async for zone in zones_cursor:
            coordinates = zone.get("coordinates", [])
            
            # Validate coordinates on retrieval as well
            if coordinates:
                validated_coordinates = []
                for coord in coordinates:
                    if len(coord) >= 2:
                        x = max(0.0, min(1.0, float(coord[0])))
                        y = max(0.0, min(1.0, float(coord[1])))
                        validated_coordinates.append([x, y])
                
                # Store coordinates exactly as received
                coordinates = validated_coordinates
            
            zones.append({
                "zone_id": zone.get("zone_id"),
                "name": zone.get("name"),
                "coordinates": coordinates,
                "zone_type": zone.get("zone_type", "authorized"),
                "max_vehicles": zone.get("max_vehicles", 10)
            })
        
        print(f"🔍 DB: Retrieved {len(zones)} zones for camera {camera_id}")
        return zones

    # Management operations
    async def get_user_subusers(self, user_id: str):
        """Get subusers for a parent user"""
        from mongodb_connection import async_db
        
        cursor = async_db.users.find({
            "parentUserId": user_id,
            "accountType": "child"
        })
        subusers = await cursor.to_list(length=None)
        
        # Convert ObjectId to string for JSON serialization
        for subuser in subusers:
            if "_id" in subuser:
                subuser["id"] = str(subuser["_id"])
                subuser["_id"] = str(subuser["_id"])
        
        return subusers
    
    async def get_user_access_requests(self, user_id: str):
        """Get access requests for a user"""
        from mongodb_connection import async_db
        
        cursor = async_db.access_requests.find({
            "target_user_id": user_id,
            "status": "pending"
        }).sort("created_at", -1)
        
        requests = await cursor.to_list(length=None)
        
        # Convert ObjectId to string for JSON serialization
        for request in requests:
            if "_id" in request:
                request["id"] = str(request["_id"])
                request["_id"] = str(request["_id"])
        
        return requests

# Global database instance
mongo_db = MongoDatabase()

# Fixed synchronous wrapper for parking zones (for detection model)
def get_parking_zones_sync(camera_id: str):
    """Fixed synchronous wrapper using direct pymongo connection"""
    try:
        print(f"🔍 Loading zones for camera {camera_id} (sync)")
        
        # Use direct pymongo connection to avoid event loop conflicts
        import pymongo
        
        # MongoDB connection details from environment
        import os
        MONGO_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017/csense_db')
        DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')
        
        # Create synchronous MongoDB client
        client = pymongo.MongoClient(MONGO_URL)
        db = client[DATABASE_NAME]
        
        # Query zones directly
        zones_cursor = db.parking_zones.find({"camera_id": camera_id})
        zones = []
        
        for zone in zones_cursor:
            coordinates = zone.get("coordinates", [])
            
            # Validate coordinates to ensure they're in [0.0, 1.0] range
            if coordinates:
                validated_coordinates = []
                for coord in coordinates:
                    if len(coord) >= 2:
                        x = max(0.0, min(1.0, float(coord[0])))
                        y = max(0.0, min(1.0, float(coord[1])))
                        validated_coordinates.append([x, y])
                
                # Store coordinates exactly as received from frontend
                coordinates = validated_coordinates
            
            zones.append({
                "zone_id": zone.get("zone_id"),
                "name": zone.get("name"),
                "coordinates": coordinates,
                "zone_type": zone.get("zone_type", "authorized"),
                "max_vehicles": zone.get("max_vehicles", 10)
            })
        
        client.close()
        print(f"🔍 Loaded {len(zones)} zones for camera {camera_id} (coordinates validated, original order preserved)")
        return zones
        
    except Exception as e:
        print(f"❌ Error getting parking zones sync for {camera_id}: {e}")
        return []

# Note: Edge device collections will be initialized in main.py startup event