import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, HTTPException, Depends, Request
from datetime import datetime
from bson import ObjectId

from schemas import UserResponse
from mongodb_database import MongoDatabase
from mongodb_auth import get_current_active_user
from permission_middleware import PermissionMiddleware
from mongodb_connection import async_db

router = APIRouter(tags=["users"])
mongo_db = MongoDatabase()

@router.get("/api/me/permissions")
async def get_user_permissions_endpoint(current_user: dict = Depends(get_current_active_user)):
    """Get current user permissions"""
    try:
        user_id = str(current_user["_id"])
        permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        return {
            "is_subuser": permissions.get("is_subuser", False),
            "permissions": permissions.get("permissions", {}),
            "allowed_camera_ids": permissions.get("allowedCameraIds", []),
            "access_level": permissions.get("accessLevel", "organization")
        }
    except Exception as e:
        print(f"❌ Get permissions error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get permissions")

@router.post("/api/user/complete-onboarding")
async def complete_onboarding(request: Request, current_user: dict = Depends(get_current_active_user)):
    try:
        organization_data = await request.json()
        print(f"📥 Received onboarding data: {organization_data}")
        
        # Extract organization data properly
        update_fields = {
            "onboarding_completed": True,
            "organization_name": organization_data.get("organization_name", "My Organization"),
            "organization_type": organization_data.get("organization_type", "organization"),
            "address": organization_data.get("address", ""),
            "phone": organization_data.get("phone") or current_user.get("phone", "")
        }
        
        print(f"📝 Updating user profile with: {update_fields}")
        
        # Update user profile
        await mongo_db.update_user_profile(str(current_user["_id"]), update_fields)
        
        return {
            "message": "Onboarding completed successfully", 
            "onboarding_completed": True,
            "organization_name": update_fields["organization_name"]
        }
        
    except Exception as e:
        print(f"❌ Onboarding error: {e}")
        # Fallback: just mark as completed
        try:
            await mongo_db.update_user_profile(str(current_user["_id"]), {"onboarding_completed": True})
            return {"message": "Onboarding completed with minimal data", "onboarding_completed": True}
        except Exception as fallback_error:
            print(f"❌ Fallback onboarding failed: {fallback_error}")
            raise HTTPException(status_code=500, detail="Failed to complete onboarding")

@router.get("/api/me/allowed-cameras")
async def get_allowed_cameras(current_user: dict = Depends(get_current_active_user)):
    """Get cameras allowed for current user (for subusers)"""
    try:
        user_id = str(current_user["_id"])
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        if user_permissions.get("is_subuser"):
            # For subusers, return only allowed cameras
            allowed_camera_ids = user_permissions.get("allowedCameraIds", [])
            if not allowed_camera_ids:
                return {"cameras": [], "total": 0}
            
            # Get parent user's cameras using organizationId and filter by allowed IDs
            organization_id = user_permissions.get("organizationId")
            if organization_id:
                cameras = await mongo_db.get_user_cameras(organization_id)
            else:
                # Fallback to old method
                subuser = await async_db.users.find_one({"_id": ObjectId(user_id), "accountType": "child"})
                if subuser and subuser.get("parentUserId"):
                    parent_user_id = subuser["parentUserId"]
                    cameras = await mongo_db.get_user_cameras(parent_user_id)
                else:
                    cameras = []
            
            # Filter cameras by allowed IDs
            allowed_cameras = []
            for camera in cameras:
                camera_id = str(camera.get("_id"))
                if camera_id in allowed_camera_ids:
                    # Convert ObjectId to string for JSON serialization
                    serialized_camera = {}
                    for key, value in camera.items():
                        if isinstance(value, ObjectId):
                            serialized_camera[key] = str(value)
                        elif hasattr(value, 'isoformat'):
                            serialized_camera[key] = value.isoformat()
                        else:
                            serialized_camera[key] = value
                    allowed_cameras.append(serialized_camera)
            
            return {"cameras": allowed_cameras, "total": len(allowed_cameras)}
        else:
            # For main users, return all their cameras
            cameras = await mongo_db.get_user_cameras(user_id)
            serialized_cameras = []
            for camera in cameras:
                serialized_camera = {}
                for key, value in camera.items():
                    if isinstance(value, ObjectId):
                        serialized_camera[key] = str(value)
                    elif hasattr(value, 'isoformat'):
                        serialized_camera[key] = value.isoformat()
                    else:
                        serialized_camera[key] = value
                serialized_cameras.append(serialized_camera)
            
            return {"cameras": serialized_cameras, "total": len(serialized_cameras)}
        
        return {"cameras": [], "total": 0}
        
    except Exception as e:
        print(f"❌ Get allowed cameras error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get allowed cameras")