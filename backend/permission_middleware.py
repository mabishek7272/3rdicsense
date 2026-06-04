"""
Simplified Permission Middleware for Subuser Access Control
Enforces permissions based on camera access levels
"""
from fastapi import HTTPException, Depends
from typing import List, Optional
from bson import ObjectId
# Import will be done dynamically

class PermissionMiddleware:
    
    @staticmethod
    async def get_user_permissions(user_id: str) -> dict:
        """Get user permissions from database"""
        try:
            # Check if user is a subuser (has permissions document)
            from mongodb_connection import get_async_collections
            collections = get_async_collections()
            async_db = collections.get('async_db')
            
            if async_db is None:
                # Database not properly initialized, return default permissions
                return {
                    "is_subuser": False,
                    "cameraAccess": "full_access",
                    "allowedCameraIds": [],
                    "organizationId": None,
                    "permissions": {}
                }
            permissions_doc = await async_db.user_permissions.find_one({"userId": user_id})
            
            if not permissions_doc:
                permissions_doc = await async_db.user_permissions.find_one({"userId": ObjectId(user_id)})
            
            if permissions_doc:
                # Extract allowed camera IDs properly
                allowed_cameras = permissions_doc.get("allowedCameraIds", [])
                organization_id = permissions_doc.get("organizationId")
                
                # Handle different data formats
                if isinstance(allowed_cameras, int):
                    # If it's a number, get that many cameras from parent user
                    if organization_id:
                        parent_cameras = await async_db.cameras.find({"user_id": organization_id}).limit(allowed_cameras).to_list(length=allowed_cameras)
                        allowed_cameras = [str(cam["_id"]) for cam in parent_cameras]
                elif isinstance(allowed_cameras, list) and len(allowed_cameras) == 0 and organization_id:
                    # If empty list but has organization, get all parent cameras
                    parent_cameras = await async_db.cameras.find({"user_id": organization_id}).to_list(length=None)
                    allowed_cameras = [str(cam["_id"]) for cam in parent_cameras]
                
                return {
                    "is_subuser": True,
                    "cameraAccess": permissions_doc.get("cameraAccess", "view_only"),
                    "allowedCameraIds": allowed_cameras,
                    "organizationId": organization_id,
                    "permissions": permissions_doc.get("permissions", {})
                }
            else:
                # Main user - has full access
                return {
                    "is_subuser": False,
                    "cameraAccess": "full_access",
                    "allowedCameraIds": [],
                    "organizationId": None,
                    "permissions": {}
                }
        except Exception as e:
            print(f"❌ Error getting user permissions: {e}")
            return {
                "is_subuser": False,
                "cameraAccess": "full_access",
                "allowedCameraIds": [],
                "organizationId": None,
                "permissions": {}
            }
    
    @staticmethod
    async def filter_cameras_by_permissions(cameras: List[dict], user_permissions: dict) -> List[dict]:
        """Filter cameras based on user permissions"""
        if not user_permissions.get("is_subuser", False):
            # Main user sees all cameras
            return cameras
        
        allowed_camera_ids = user_permissions.get("allowedCameraIds", [])
        
        # If no specific cameras allowed, return empty list
        if not allowed_camera_ids:
            return []
        
        # Filter cameras by allowed IDs
        filtered_cameras = []
        for camera in cameras:
            # Convert ObjectId to string for comparison
            camera_id = str(camera.get("_id", ""))
            
            if camera_id in allowed_camera_ids:
                filtered_cameras.append(camera)
        return filtered_cameras
    
    @staticmethod
    async def filter_alerts_by_permissions(alerts: List[dict], user_permissions: dict) -> List[dict]:
        """Filter alerts based on user permissions"""
        if not user_permissions.get("is_subuser", False):
            # Main user sees all alerts
            return alerts
        
        allowed_camera_ids = user_permissions.get("allowedCameraIds", [])
        
        # If no specific cameras allowed, return empty list
        if not allowed_camera_ids:
            return []
        
        # Filter alerts by allowed camera IDs
        filtered_alerts = []
        for alert in alerts:
            camera_id = alert.get("camera_id", "")
            if camera_id in allowed_camera_ids:
                filtered_alerts.append(alert)
        
        return filtered_alerts
    
    @staticmethod
    async def check_camera_permission(user_id: str, camera_id: str, action: str = "view") -> bool:
        """Check if user has permission to perform action on specific camera"""
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        # Main user has all permissions
        if not user_permissions.get("is_subuser", False):
            return True
        
        # Check if camera is in allowed list
        allowed_camera_ids = user_permissions.get("allowedCameraIds", [])
        
        if camera_id not in allowed_camera_ids:
            return False
        
        # Check specific permission based on camera access level
        camera_access = user_permissions.get("cameraAccess", "view_only")
        permissions = user_permissions.get("permissions", {})
        camera_perms = permissions.get("cameras", {})
        
        if action == "view":
            can_view = camera_perms.get("canView", True)  # Default to True for backward compatibility
            return can_view
        elif action == "add" and (camera_access == "view_and_add" or camera_perms.get("canAdd", False)):
            return True
        elif action == "modify" and camera_perms.get("canModify", False):
            return True
        elif action == "delete" and camera_perms.get("canDelete", False):
            return True
        return False
    
    @staticmethod
    async def check_alert_permission(user_id: str, action: str = "view") -> bool:
        """Check if user has permission to perform action on alerts"""
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        # Main user has all permissions
        if not user_permissions.get("is_subuser", False):
            return True
        
        # Check specific alert permissions for subusers
        permissions = user_permissions.get("permissions", {})
        alert_perms = permissions.get("alerts", {})
        
        if action == "view":
            return alert_perms.get("canView", True)  # Default to True
        elif action == "view_history":
            return alert_perms.get("canViewHistory", True)  # Default to True
        
        return True  # Default to allowing alerts for subusers

# Dependency functions for FastAPI
async def require_camera_permission(action: str = "view"):
    """Dependency to require camera permission"""
    def permission_checker(current_user: dict, camera_id: str = None):
        user_id = str(current_user["_id"])
        
        async def check():
            if camera_id:
                has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, action)
            else:
                user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
                camera_perms = user_permissions.get("permissions", {}).get("cameras", {})
                has_permission = camera_perms.get(f"can{action.capitalize()}", False) if user_permissions.get("is_subuser") else True
            
            if not has_permission:
                raise HTTPException(status_code=403, detail=f"Insufficient permissions for camera {action}")
            
            return True
        
        return check()
    
    return permission_checker

async def require_alert_permission(action: str = "view_history"):
    """Dependency to require alert permission"""
    def permission_checker(current_user: dict):
        user_id = str(current_user["_id"])
        
        async def check():
            has_permission = await PermissionMiddleware.check_alert_permission(user_id, action)
            if not has_permission:
                raise HTTPException(status_code=403, detail=f"Insufficient permissions for alert {action}")
            return True
        
        return check()
    
    return permission_checker