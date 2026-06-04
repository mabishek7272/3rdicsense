"""
Enhanced Subuser Management System
Supports camera-based, location-based, and usecase-based access control
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import List, Optional, Dict, Any
from bson import ObjectId
from datetime import datetime
from mongodb_database import mongo_db
from mongodb_auth import get_current_user
from permission_middleware import PermissionMiddleware

router = APIRouter(prefix="/api/subusers", tags=["Subuser Management"])

class SubuserManager:
    """Enhanced subuser management with granular access control"""
    
    @staticmethod
    async def create_subuser(
        email: str,
        password: str,
        name: str,
        access_type: str,  # "camera", "location", "usecase"
        access_data: Dict[str, Any],
        permissions: Dict[str, Any],
        parent_user_id: str
    ) -> str:
        """Create subuser with specific access type"""
        from mongodb_connection import async_db
        import bcrypt
        
        # Check if email exists
        existing = await async_db.users.find_one({"email": email})
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Hash password
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Create subuser document
        subuser_doc = {
            "email": email,
            "hashed_password": hashed_password,
            "first_name": name.split(' ')[0] if name else "",
            "last_name": ' '.join(name.split(' ')[1:]) if name and len(name.split(' ')) > 1 else "",
            "accountType": "child",
            "parentUserId": parent_user_id,
            "isActive": True,
            "access_type": access_type,
            "created_at": datetime.now(),
            "provider": "email"
        }
        
        result = await async_db.users.insert_one(subuser_doc)
        subuser_id = str(result.inserted_id)
        
        # Create access control document
        access_doc = {
            "user_id": subuser_id,
            "parent_user_id": parent_user_id,
            "access_type": access_type,
            "permissions": permissions,
            "created_at": datetime.now()
        }
        
        # Add type-specific access data
        if access_type == "camera":
            access_doc["allowed_camera_ids"] = access_data.get("camera_ids", [])
        elif access_type == "location":
            access_doc["allowed_location_ids"] = access_data.get("location_ids", [])
        elif access_type == "usecase":
            access_doc["allowed_usecase_ids"] = access_data.get("usecase_ids", [])
        
        await async_db.subuser_access_control.insert_one(access_doc)
        
        return subuser_id
    
    @staticmethod
    async def get_accessible_cameras(user_id: str) -> List[Dict]:
        """Get cameras accessible to subuser based on access type"""
        from mongodb_connection import async_db
        
        # Get access control
        access_control = await async_db.subuser_access_control.find_one({"user_id": user_id})
        if not access_control:
            return []
        
        access_type = access_control["access_type"]
        parent_user_id = access_control["parent_user_id"]
        
        # Get parent's cameras
        parent_cameras = await mongo_db.get_user_cameras(parent_user_id)
        
        if access_type == "camera":
            # Filter by specific camera IDs
            allowed_ids = access_control.get("allowed_camera_ids", [])
            return [cam for cam in parent_cameras if str(cam["_id"]) in allowed_ids]
        
        elif access_type == "location":
            # Filter by location IDs
            allowed_locations = access_control.get("allowed_location_ids", [])
            return [cam for cam in parent_cameras if cam.get("location_id") in allowed_locations]
        
        elif access_type == "usecase":
            # Filter by use cases
            allowed_usecases = access_control.get("allowed_usecase_ids", [])
            accessible_cameras = []
            for cam in parent_cameras:
                cam_usecases = cam.get("assigned_usecase", [])
                if isinstance(cam_usecases, str):
                    cam_usecases = [cam_usecases] if cam_usecases != "none" else []
                
                # Check if camera has any allowed use case
                if any(uc in allowed_usecases for uc in cam_usecases):
                    accessible_cameras.append(cam)
            return accessible_cameras
        
        return []

# API Endpoints
@router.post("")
async def create_subuser_endpoint(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Create subuser with enhanced access control"""
    try:
        # Only main users can create subusers
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            raise HTTPException(status_code=403, detail="Subusers cannot create other subusers")
        
        data = await request.json()
        
        # Validate required fields
        required_fields = ["email", "password", "name", "access_type"]
        for field in required_fields:
            if not data.get(field):
                raise HTTPException(status_code=400, detail=f"{field} is required")
        
        access_type = data["access_type"]
        if access_type not in ["camera", "location", "usecase"]:
            raise HTTPException(status_code=400, detail="Invalid access_type")
        
        # Validate access data based on type
        access_data = {}
        if access_type == "camera":
            camera_ids = data.get("camera_ids", [])
            if not camera_ids:
                raise HTTPException(status_code=400, detail="camera_ids required for camera access")
            access_data["camera_ids"] = camera_ids
        
        elif access_type == "location":
            location_ids = data.get("location_ids", [])
            if not location_ids:
                raise HTTPException(status_code=400, detail="location_ids required for location access")
            access_data["location_ids"] = location_ids
        
        elif access_type == "usecase":
            usecase_ids = data.get("usecase_ids", [])
            if not usecase_ids:
                raise HTTPException(status_code=400, detail="usecase_ids required for usecase access")
            access_data["usecase_ids"] = usecase_ids
        
        permissions = data.get("permissions", {
            "can_view_cameras": True,
            "can_modify_cameras": False,
            "can_view_alerts": True,
            "can_manage_alerts": False
        })
        
        subuser_id = await SubuserManager.create_subuser(
            email=data["email"],
            password=data["password"],
            name=data["name"],
            access_type=access_type,
            access_data=access_data,
            permissions=permissions,
            parent_user_id=str(current_user["_id"])
        )
        
        return {
            "success": True,
            "message": "Subuser created successfully",
            "subuser_id": subuser_id,
            "access_type": access_type
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Create subuser error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("")
async def list_subusers_endpoint(current_user: dict = Depends(get_current_user)):
    """List subusers with access control details"""
    try:
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            raise HTTPException(status_code=403, detail="Subusers cannot list other subusers")
        
        from mongodb_connection import async_db
        
        # Get subusers
        subusers_cursor = async_db.users.find({
            "parentUserId": str(current_user["_id"]),
            "accountType": "child"
        })
        
        subusers = []
        async for subuser in subusers_cursor:
            # Get access control
            access_control = await async_db.subuser_access_control.find_one({"user_id": str(subuser["_id"])})
            
            subuser_data = {
                "id": str(subuser["_id"]),
                "email": subuser["email"],
                "name": f"{subuser.get('first_name', '')} {subuser.get('last_name', '')}".strip(),
                "access_type": subuser.get("access_type", "camera"),
                "is_active": subuser.get("isActive", True),
                "created_at": subuser.get("created_at").isoformat() if subuser.get("created_at") else None,
                "permissions": access_control.get("permissions", {}) if access_control else {}
            }
            
            # Add access-specific data
            if access_control:
                if access_control["access_type"] == "camera":
                    subuser_data["allowed_camera_ids"] = access_control.get("allowed_camera_ids", [])
                elif access_control["access_type"] == "location":
                    subuser_data["allowed_location_ids"] = access_control.get("allowed_location_ids", [])
                elif access_control["access_type"] == "usecase":
                    subuser_data["allowed_usecase_ids"] = access_control.get("allowed_usecase_ids", [])
            
            subusers.append(subuser_data)
        
        return {"success": True, "subusers": subusers}
        
    except Exception as e:
        print(f"❌ List subusers error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/accessible-cameras")
async def get_accessible_cameras_endpoint(current_user: dict = Depends(get_current_user)):
    """Get cameras accessible to current subuser"""
    try:
        cameras = await SubuserManager.get_accessible_cameras(str(current_user["_id"]))
        return {"success": True, "cameras": cameras}
        
    except Exception as e:
        print(f"❌ Get accessible cameras error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{subuser_id}")
async def delete_subuser_endpoint(
    subuser_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete subuser and access control"""
    try:
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            raise HTTPException(status_code=403, detail="Subusers cannot delete other subusers")
        
        from mongodb_connection import async_db
        
        # Delete subuser
        result = await async_db.users.delete_one({
            "_id": ObjectId(subuser_id),
            "parentUserId": str(current_user["_id"])
        })
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Subuser not found")
        
        # Delete access control
        await async_db.subuser_access_control.delete_one({"user_id": subuser_id})
        
        return {"success": True, "message": "Subuser deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Delete subuser error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    @staticmethod
    async def update_subuser_access(user_id: str, access_type: str, access_data: Dict[str, Any]) -> bool:
        """Update subuser access control"""
        from mongodb_connection import async_db
        
        update_data = {
            "access_type": access_type,
            "updated_at": datetime.now()
        }
        
        # Clear previous access data
        await async_db.subuser_access_control.update_one(
            {"user_id": user_id},
            {"$unset": {"allowed_camera_ids": "", "allowed_location_ids": "", "allowed_usecase_ids": ""}}
        )
        
        # Add new access data
        if access_type == "camera":
            update_data["allowed_camera_ids"] = access_data.get("camera_ids", [])
        elif access_type == "location":
            update_data["allowed_location_ids"] = access_data.get("location_ids", [])
        elif access_type == "usecase":
            update_data["allowed_usecase_ids"] = access_data.get("usecase_ids", [])
        
        result = await async_db.subuser_access_control.update_one(
            {"user_id": user_id},
            {"$set": update_data}
        )
        
        return result.modified_count > 0ecific data
            if access_control:
                if subuser_data["access_type"] == "camera":
                    subuser_data["allowed_camera_ids"] = access_control.get("allowed_camera_ids", [])
                elif subuser_data["access_type"] == "location":
                    subuser_data["allowed_location_ids"] = access_control.get("allowed_location_ids", [])
                elif subuser_data["access_type"] == "usecase":
                    subuser_data["allowed_usecase_ids"] = access_control.get("allowed_usecase_ids", [])
            
            subusers.append(subuser_data)
        
        return {"subusers": subusers, "total": len(subusers)}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ List subusers error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{subuser_id}")
async def update_subuser_endpoint(
    subuser_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Update subuser access control"""
    try:
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            raise HTTPException(status_code=403, detail="Subusers cannot modify other subusers")
        
        data = await request.json()
        
        from mongodb_connection import async_db
        
        # Verify subuser belongs to current user
        subuser = await async_db.users.find_one({
            "_id": ObjectId(subuser_id),
            "parentUserId": str(current_user["_id"]),
            "accountType": "child"
        })
        
        if not subuser:
            raise HTTPException(status_code=404, detail="Subuser not found")
        
        # Update user status
        if "is_active" in data:
            await async_db.users.update_one(
                {"_id": ObjectId(subuser_id)},
                {"$set": {"isActive": data["is_active"]}}
            )
        
        # Update access control
        update_data = {"updated_at": datetime.now()}
        
        if "permissions" in data:
            update_data["permissions"] = data["permissions"]
        
        if "access_type" in data:
            access_type = data["access_type"]
            update_data["access_type"] = access_type
            
            # Update type-specific access
            if access_type == "camera" and "camera_ids" in data:
                update_data["allowed_camera_ids"] = data["camera_ids"]
                # Clear other access types
                update_data["allowed_location_ids"] = []
                update_data["allowed_usecase_ids"] = []
            
            elif access_type == "location" and "location_ids" in data:
                update_data["allowed_location_ids"] = data["location_ids"]
                # Clear other access types
                update_data["allowed_camera_ids"] = []
                update_data["allowed_usecase_ids"] = []
            
            elif access_type == "usecase" and "usecase_ids" in data:
                update_data["allowed_usecase_ids"] = data["usecase_ids"]
                # Clear other access types
                update_data["allowed_camera_ids"] = []
                update_data["allowed_location_ids"] = []
        
        await async_db.subuser_access_control.update_one(
            {"user_id": subuser_id},
            {"$set": update_data}
        )
        
        return {
            "success": True,
            "message": "Subuser updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Update subuser error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{subuser_id}")
async def delete_subuser_endpoint(
    subuser_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete subuser with complete cleanup"""
    try:
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            raise HTTPException(status_code=403, detail="Subusers cannot delete other subusers")
        
        from mongodb_connection import async_db
        
        # Verify subuser belongs to current user
        subuser = await async_db.users.find_one({
            "_id": ObjectId(subuser_id),
            "parentUserId": str(current_user["_id"]),
            "accountType": "child"
        })
        
        if not subuser:
            raise HTTPException(status_code=404, detail="Subuser not found")
        
        # Delete user
        await async_db.users.delete_one({"_id": ObjectId(subuser_id)})
        
        # Delete access control
        await async_db.subuser_access_control.delete_one({"user_id": subuser_id})
        
        # Cleanup FCM tokens
        await async_db.fcm_tokens.delete_many({"user_id": subuser_id})
        
        # Cleanup notifications
        await async_db.notifications.delete_many({"user_id": subuser_id})
        
        return {
            "success": True,
            "message": "Subuser deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Delete subuser error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{subuser_id}/accessible-cameras")
async def get_subuser_cameras(
    subuser_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get cameras accessible to specific subuser"""
    try:
        user_permissions = await PermissionMiddleware.get_user_permissions(str(current_user["_id"]))
        if user_permissions.get("is_subuser"):
            raise HTTPException(status_code=403, detail="Access denied")
        
        cameras = await SubuserManager.get_accessible_cameras(subuser_id)
        
        return {
            "cameras": cameras,
            "total": len(cameras)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Get subuser cameras error: {e}")
        raise HTTPException(status_code=500, detail=str(e))