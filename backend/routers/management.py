import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import List
from fastapi import APIRouter, HTTPException, Depends, Request
from bson import ObjectId
from datetime import datetime
import bcrypt

from mongodb_database import MongoDatabase
from mongodb_auth import get_current_active_user
from permission_middleware import PermissionMiddleware
from services.shared import (
    active_detections, user_stopped_streams, UNIFIED_DETECTION_ENDPOINT,
    SNAPSHOT_DIR, _get_primary_usecase, mask_rtsp_password,
    send_alert_to_authorized_users, notify_edge_device_camera_deletion,
)

router = APIRouter(tags=["management"])
mongo_db = MongoDatabase()

@router.get("/api/locations")
async def get_locations(current_user: dict = Depends(get_current_active_user)):
    """Get all locations for current user"""
    try:
        user_id = str(current_user["_id"])
        
        # Get locations for this specific user (not shared organization)
        locations = await mongo_db.get_organization_locations(user_id)
        
        return {"success": True, "locations": locations}
        
    except Exception as e:
        print(f"❌ Get locations error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve locations")



@router.get("/api/management/subusers")
async def get_management_subusers(current_user: dict = Depends(get_current_active_user)):
    """Get subusers for management"""
    try:
        user_id = str(current_user["_id"])
        
        # Get subusers from MongoDB
        subusers = await mongo_db.get_user_subusers(user_id)
        
        return subusers or []
        
    except Exception as e:
        print(f"❌ Get management subusers error: {e}")
        return []



@router.get("/api/management/locations")
async def get_management_locations(current_user: dict = Depends(get_current_active_user)):
    """Get locations for management"""
    try:
        user_id = str(current_user["_id"])
        org_id = current_user.get("organization_id") or current_user.get("org_id") or "1"
        
        locations = await mongo_db.get_organization_locations(str(org_id))
        
        return locations or []
        
    except Exception as e:
        print(f"❌ Get management locations error: {e}")
        return []



@router.get("/api/management/access-requests")
async def get_management_access_requests(current_user: dict = Depends(get_current_active_user)):
    """Get access requests for management"""
    try:
        user_id = str(current_user["_id"])
        
        # Get access requests from MongoDB
        access_requests = await mongo_db.get_user_access_requests(user_id)
        
        return access_requests or []
        
    except Exception as e:
        print(f"❌ Get management access requests error: {e}")
        return []



@router.get("/api/management/overview")
async def get_management_overview(current_user: dict = Depends(get_current_active_user)):
    """Get management overview data"""
    try:
        user_id = str(current_user["_id"])
        
        # Get overview data
        cameras = await mongo_db.get_user_cameras(user_id)
        devices = await mongo_db.get_user_devices(user_id)
        subusers = await mongo_db.get_user_subusers(user_id)
        
        overview = {
            "totalCameras": len(cameras or []),
            "totalDevices": len(devices or []),
            "totalSubusers": len(subusers or []),
            "activeCameras": len([c for c in (cameras or []) if c.get("is_active")]),
            "onlineDevices": len([d for d in (devices or []) if d.get("status") == "online"])
        }
        
        return overview
        
    except Exception as e:
        print(f"❌ Get management overview error: {e}")
        return {
            "totalCameras": 0,
            "totalDevices": 0,
            "totalSubusers": 0,
            "activeCameras": 0,
            "onlineDevices": 0
        }



@router.delete("/api/management/subusers/{subuser_id}")
async def delete_management_subuser(subuser_id: str, current_user: dict = Depends(get_current_active_user)):
    """Delete subuser via management endpoint"""
    return await delete_subuser(subuser_id, current_user)



@router.post("/api/locations")
async def add_location(request: Request, current_user: dict = Depends(get_current_active_user)):
    """Add new location for organization"""
    try:
        data = await request.json()
        location_name = data.get("name", "").strip()
        
        if not location_name:
            raise HTTPException(status_code=400, detail="Location name is required")
        
        user_id = str(current_user["_id"])
        org_id = current_user.get("organization_id") or current_user.get("org_id") or "1"
        
        # Add location to MongoDB
        location_id = await mongo_db.add_organization_location(str(org_id), location_name, user_id)
        
        return {
            "success": True, 
            "message": "Location added successfully",
            "location": {"id": location_id, "name": location_name}
        }
        
    except Exception as e:
        print(f"❌ Add location error: {e}")
        raise HTTPException(status_code=500, detail="Failed to add location")

async def notify_edge_device_camera_deletion(device_id: str, camera_id: str):
    """Notify edge device about camera deletion"""
    try:
        from edge_device_management import edge_device_manager
        
        # Check if device is connected
        if device_id in edge_device_manager.active_devices:
            device_connection = edge_device_manager.active_devices[device_id]
            websocket = device_connection.get("websocket")
            
            if websocket:
                # Send deletion message to edge device
                message = {
                    "type": "delete_camera",
                    "camera_id": camera_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                await websocket.send_text(json.dumps(message))
                print(f"📤 Sent camera deletion notification to device {device_id} for camera {camera_id}")
        else:
            print(f"⚠️ Device {device_id} not connected - camera deletion will sync on next connection")
            
    except Exception as e:
        print(f"❌ Edge device notification error: {e}")



@router.post("/api/subusers")
async def create_subuser(request: Request, current_user: dict = Depends(get_current_active_user)):
    """Create a new subuser - only main users can create subusers"""
    try:
        # Check if current user is main user (not a subuser)
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            raise HTTPException(status_code=403, detail="Subusers cannot create other subusers")
        
        data = await request.json()
        email = data.get("email")
        password = data.get("password")
        permissions = data.get("permissions", {})
        allowed_camera_ids = data.get("allowedCameraIds", [])
        
        if not email or not password:
            raise HTTPException(status_code=400, detail="Email and password required")
        
        # Check if email already exists
        from mongodb_connection import async_db
        existing_user = await async_db.users.find_one({"email": email})
        if existing_user:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Create subuser with hashed password
        import bcrypt
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        subuser_doc = {
            "email": email,
            "hashed_password": hashed_password,
            "accountType": "child",
            "parentUserId": str(current_user["_id"]),
            "isActive": True,
            "createdAt": datetime.now(),
            "profile": {
                "name": data.get("name", "")
            }
        }
        
        result = await async_db.users.insert_one(subuser_doc)
        subuser_id = str(result.inserted_id)
        
        # Create permissions document
        permissions_doc = {
            "userId": subuser_id,
            "permissions": permissions,
            "allowedCameraIds": allowed_camera_ids,
            "organizationId": str(current_user["_id"]),
            "createdAt": datetime.now()
        }
        
        await async_db.user_permissions.insert_one(permissions_doc)
        
        return {
            "success": True,
            "message": "Subuser created successfully",
            "subuser_id": subuser_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Create subuser error: {e}")
        raise HTTPException(status_code=500, detail="Failed to create subuser")



@router.get("/api/subusers")
async def list_subusers(current_user: dict = Depends(get_current_active_user)):
    """List subusers - only main users can list subusers"""
    try:
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            raise HTTPException(status_code=403, detail="Subusers cannot list other subusers")
        
        from mongodb_connection import async_db
        subusers_cursor = async_db.users.find({
            "parentUserId": str(current_user["_id"]),
            "accountType": "child"
        })
        
        subusers = []
        async for subuser in subusers_cursor:
            # Get permissions for this subuser
            perms = await async_db.user_permissions.find_one({"userId": str(subuser["_id"])})
            
            # Safe datetime handling
            created_at = subuser.get("createdAt")
            if created_at and hasattr(created_at, 'isoformat'):
                created_at_str = created_at.isoformat()
            elif created_at:
                created_at_str = str(created_at)
            else:
                created_at_str = datetime.now().isoformat()
            
            last_login = subuser.get("lastLogin")
            if last_login and hasattr(last_login, 'isoformat'):
                last_login_str = last_login.isoformat()
            elif last_login:
                last_login_str = str(last_login)
            else:
                last_login_str = None
            
            subusers.append({
                "id": str(subuser["_id"]),
                "email": subuser["email"],
                "username": subuser.get("email"),  # Use email as username for compatibility
                "name": subuser.get("profile", {}).get("name", ""),
                "profile": subuser.get("profile", {}),
                "isActive": subuser.get("isActive", True),
                "createdAt": created_at_str,
                "lastLogin": last_login_str,
                "permissions": perms.get("permissions", {}) if perms else {},
                "allowedCameraIds": perms.get("allowedCameraIds", []) if perms else [],
                "allowedLocationIds": perms.get("allowedLocationIds", []) if perms else [],
                "accessLevel": perms.get("accessLevel", "location") if perms else "location",
                "role": "subuser"
            })
        
        return {"subusers": subusers, "total": len(subusers)}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ List subusers error: {e}")
        raise HTTPException(status_code=500, detail="Failed to list subusers")



@router.put("/api/subusers/{subuser_id}")
async def update_subuser_permissions(subuser_id: str, request: Request, current_user: dict = Depends(get_current_active_user)):
    """Update subuser permissions - only main users can update"""
    try:
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            raise HTTPException(status_code=403, detail="Subusers cannot modify other subusers")
        
        data = await request.json()
        permissions = data.get("permissions", {})
        allowed_camera_ids = data.get("allowedCameraIds", [])
        is_active = data.get("isActive", True)
        
        from mongodb_connection import async_db
        
        # Verify subuser belongs to current user
        subuser = await async_db.users.find_one({
            "_id": ObjectId(subuser_id),
            "parentUserId": str(current_user["_id"]),
            "accountType": "child"
        })
        
        if not subuser:
            raise HTTPException(status_code=404, detail="Subuser not found")
        
        # Update subuser status
        await async_db.users.update_one(
            {"_id": ObjectId(subuser_id)},
            {"$set": {"isActive": is_active}}
        )
        
        # Update permissions
        await async_db.user_permissions.update_one(
            {"userId": subuser_id},
            {
                "$set": {
                    "permissions": permissions,
                    "allowedCameraIds": allowed_camera_ids,
                    "updatedAt": datetime.now()
                }
            },
            upsert=True
        )
        
        return {
            "success": True,
            "message": "Subuser permissions updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Update subuser error: {e}")
        raise HTTPException(status_code=500, detail="Failed to update subuser")



@router.delete("/api/subusers/{subuser_id}")
async def delete_subuser(subuser_id: str, current_user: dict = Depends(get_current_active_user)):
    """Delete subuser - only main users can delete with comprehensive cleanup"""
    try:
        print(f"🗑️ Attempting to delete subuser: {subuser_id} by user: {current_user['email']}")
        
        # Check if current user is main user (not a subuser)
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            print(f"❌ Subuser {current_user['email']} attempted to delete another subuser")
            raise HTTPException(status_code=403, detail="Subusers cannot delete other subusers")
        
        from mongodb_connection import async_db
        
        # Verify subuser exists and belongs to current user
        subuser = await async_db.users.find_one({
            "_id": ObjectId(subuser_id),
            "parentUserId": str(current_user["_id"]),
            "accountType": "child"
        })
        
        if not subuser:
            print(f"❌ Subuser {subuser_id} not found or doesn't belong to user {current_user['email']}")
            raise HTTPException(status_code=404, detail="Subuser not found or access denied")
        
        subuser_email = subuser.get("email", "unknown")
        print(f"✅ Found subuser to delete: {subuser_email}")
        
        # Comprehensive cleanup process
        cleanup_results = {
            "user_deleted": False,
            "permissions_deleted": False,
            "fcm_tokens_cleaned": 0,
            "sessions_cleared": 0,
            "notifications_cleaned": 0
        }
        
        try:
            # 1. Delete user document
            user_delete_result = await async_db.users.delete_one({"_id": ObjectId(subuser_id)})
            cleanup_results["user_deleted"] = user_delete_result.deleted_count > 0
            print(f"✅ User document deleted: {cleanup_results['user_deleted']}")
            
            # 2. Delete permissions
            permissions_delete_result = await async_db.user_permissions.delete_one({"userId": subuser_id})
            cleanup_results["permissions_deleted"] = permissions_delete_result.deleted_count > 0
            print(f"✅ Permissions deleted: {cleanup_results['permissions_deleted']}")
            
            # 3. Clean up FCM tokens
            try:
                fcm_delete_result = await async_db.fcm_tokens.delete_many({"user_id": subuser_id})
                cleanup_results["fcm_tokens_cleaned"] = fcm_delete_result.deleted_count
                print(f"✅ FCM tokens cleaned: {cleanup_results['fcm_tokens_cleaned']}")
            except Exception as fcm_error:
                print(f"⚠️ FCM token cleanup error: {fcm_error}")
            
            # 4. Clean up user sessions (if any session collection exists)
            try:
                sessions_delete_result = await async_db.user_sessions.delete_many({"user_id": subuser_id})
                cleanup_results["sessions_cleared"] = sessions_delete_result.deleted_count
                print(f"✅ Sessions cleared: {cleanup_results['sessions_cleared']}")
            except Exception as session_error:
                print(f"⚠️ Session cleanup error (collection may not exist): {session_error}")
            
            # 5. Clean up notifications related to this user
            try:
                notifications_delete_result = await async_db.notifications.delete_many({"user_id": subuser_id})
                cleanup_results["notifications_cleaned"] = notifications_delete_result.deleted_count
                print(f"✅ Notifications cleaned: {cleanup_results['notifications_cleaned']}")
            except Exception as notif_error:
                print(f"⚠️ Notification cleanup error: {notif_error}")
            
            # 6. Log the deletion activity
            try:
                await async_db.activity_logs.insert_one({
                    "action": "subuser_deleted",
                    "performed_by": str(current_user["_id"]),
                    "performed_by_email": current_user["email"],
                    "target_user_id": subuser_id,
                    "target_user_email": subuser_email,
                    "timestamp": datetime.now(),
                    "cleanup_results": cleanup_results,
                    "ip_address": "unknown",  # Could be extracted from request if needed
                    "user_agent": "backend_api"
                })
                print(f"✅ Deletion activity logged")
            except Exception as log_error:
                print(f"⚠️ Activity logging error: {log_error}")
            
        except Exception as cleanup_error:
            print(f"❌ Error during cleanup process: {cleanup_error}")
            # Even if some cleanup fails, we should still report success if user was deleted
            if not cleanup_results["user_deleted"]:
                raise HTTPException(status_code=500, detail=f"Failed to delete subuser: {str(cleanup_error)}")
        
        # Verify deletion was successful
        verification = await async_db.users.find_one({"_id": ObjectId(subuser_id)})
        if verification:
            print(f"❌ Subuser still exists after deletion attempt")
            raise HTTPException(status_code=500, detail="Subuser deletion verification failed")
        
        print(f"✅ Subuser {subuser_email} successfully deleted with cleanup results: {cleanup_results}")
        
        return {
            "success": True,
            "message": "Subuser deleted successfully",
            "deleted_user_email": subuser_email,
            "cleanup_summary": {
                "user_deleted": cleanup_results["user_deleted"],
                "permissions_deleted": cleanup_results["permissions_deleted"],
                "fcm_tokens_cleaned": cleanup_results["fcm_tokens_cleaned"],
                "total_cleanup_items": sum([
                    1 if cleanup_results["user_deleted"] else 0,
                    1 if cleanup_results["permissions_deleted"] else 0,
                    cleanup_results["fcm_tokens_cleaned"],
                    cleanup_results["sessions_cleared"],
                    cleanup_results["notifications_cleaned"]
                ])
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Delete subuser error: {e}")
        import traceback
        print(f"❌ Full traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Failed to delete subuser: {str(e)}")




@router.post("/api/management/locations")
async def create_management_location(request: Request, current_user: dict = Depends(get_current_active_user)):
    """Create location for management - frontend expects this endpoint"""
    try:
        data = await request.json()
        location_name = data.get("name", "").strip()
        
        if not location_name:
            raise HTTPException(status_code=400, detail="Location name is required")
        
        user_id = str(current_user["_id"])
        org_id = current_user.get("organization_id") or current_user.get("org_id") or "1"
        
        # Add location to MongoDB
        location_id = await mongo_db.add_organization_location(str(org_id), location_name, user_id)
        
        return {
            "success": True, 
            "message": "Location created successfully",
            "location": {"id": location_id, "name": location_name}
        }
        
    except Exception as e:
        print(f"❌ Create management location error: {e}")
        raise HTTPException(status_code=500, detail="Failed to create location")



@router.get("/api/management/locations/search")
async def search_management_locations(query: str, current_user: dict = Depends(get_current_active_user)):
    """Search locations - frontend expects this endpoint"""
    try:
        user_id = str(current_user["_id"])
        org_id = current_user.get("organization_id") or current_user.get("org_id") or "1"
        
        # Get all locations and filter by query
        locations = await mongo_db.get_organization_locations(str(org_id))
        
        if query:
            filtered_locations = [
                loc for loc in locations 
                if query.lower() in loc.get("name", "").lower()
            ]
        else:
            filtered_locations = locations
        
        return {"locations": filtered_locations, "total": len(filtered_locations)}
        
    except Exception as e:
        print(f"❌ Search locations error: {e}")
        raise HTTPException(status_code=500, detail="Failed to search locations")



@router.post("/api/management/cameras/assign-location")
async def assign_cameras_to_location(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """Assign multiple cameras to a location"""
    try:
        data = await request.json()
        camera_ids = data.get("camera_ids", [])
        location_id = data.get("location_id")
        
        if not camera_ids or not location_id:
            raise HTTPException(status_code=400, detail="Camera IDs and location ID required")
        
        user_id = str(current_user["_id"])
        
        # Verify location belongs to user
        location = await mongo_db.db.locations.find_one({
            "_id": ObjectId(location_id),
            "parentUserId": user_id
        })
        
        if not location:
            raise HTTPException(status_code=404, detail="Location not found")
        
        # Update cameras
        result = await mongo_db.db.cameras.update_many(
            {
                "_id": {"$in": [ObjectId(cid) for cid in camera_ids]},
                "parentUserId": user_id
            },
            {"$set": {"locationId": location_id}}
        )
        
        return {
            "status": "success",
            "message": f"Assigned {result.modified_count} cameras to {location['name']}"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/api/management/subusers")
async def create_subuser(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new subuser"""
    try:
        data = await request.json()
        user_id = str(current_user["_id"])
        organization_id = current_user.get("organizationId")
        
        # Use the username as provided (no formatting)
        username = data.get("username", "")
        password = data.get("password", "")
        
        if not username or not password:
            return {
                "status": "error",
                "message": "Username and password are required"
            }
        
        # Hash the password using bcrypt
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Extract profile data safely
        profile_data = data.get("profile", {})
        
        # Create subuser using multitenant structure
        subuser_id = ObjectId()
        subuser_doc = {
            "_id": subuser_id,
            "username": username,
            "email": username,
            "hashed_password": hashed_password,
            "accountType": "child",
            "organizationId": organization_id,
            "parentUserId": user_id,
            "profile": profile_data,
            "first_name": profile_data.get("name", "").split(" ")[0] if profile_data.get("name") else "",
            "last_name": " ".join(profile_data.get("name", "").split(" ")[1:]) if profile_data.get("name") and len(profile_data.get("name", "").split(" ")) > 1 else "",
            "phone": profile_data.get("phone", ""),
            "isActive": True,
            "lastLogin": None,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }
        
        # Store subuser in MongoDB
        from mongodb_connection import async_db
        await async_db.users.insert_one(subuser_doc)
        
        # Create permissions document
        permissions_doc = {
            "_id": ObjectId(),
            "userId": str(subuser_id),
            "organizationId": organization_id,
            "permissions": data.get("permissions", {}),
            "accessLevel": data.get("accessLevel", "location"),
            "allowedLocationIds": data.get("allowedLocationIds", []),
            "allowedCameraIds": data.get("allowedCameraIds", []),
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }
        
        await async_db.user_permissions.insert_one(permissions_doc)
        
        return {
            "status": "success",
            "message": "Subuser created successfully",
            "subuser": {
                "id": str(subuser_id),
                "username": username
            }
        }
        
    except Exception as e:
        print(f"❌ Create subuser error: {e}")
        return {
            "status": "error",
            "message": "Failed to create subuser"
        }

