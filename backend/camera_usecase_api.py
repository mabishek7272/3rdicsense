"""
Camera Use Case API
Handles camera use case assignment and management
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import List, Dict, Any
from mongodb_auth import get_current_user
from usecase_registry import UseCaseRegistry
from permission_middleware import PermissionMiddleware

router = APIRouter(prefix="/api/cameras", tags=["Camera Use Cases"])

@router.get("/{camera_id}/available-usecases")
async def get_camera_available_usecases(
    camera_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get available use cases for a specific camera"""
    try:
        user_id = str(current_user["_id"])
        
        # Check camera permission
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "view")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to view this camera")
        
        # Get user's available use cases
        usecases = await UseCaseRegistry.get_user_usecases(user_id)
        
        # Format for frontend dropdown
        formatted_usecases = []
        
        # Add "none" option for stopping detection
        formatted_usecases.append({
            "usecase_id": "none",
            "name": "No Detection",
            "description": "Stop all detection on this camera",
            "category": "CONTROL",
            "is_default": True
        })
        
        # Add available use cases
        for usecase in usecases:
            formatted_usecases.append({
                "usecase_id": usecase["usecase_id"],
                "name": usecase["name"],
                "description": usecase["description"],
                "category": usecase["category"],
                "is_default": usecase["is_default"]
            })
        
        return {
            "success": True,
            "camera_id": camera_id,
            "usecases": formatted_usecases,
            "total": len(formatted_usecases)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Get camera usecases error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get available use cases")

@router.get("/{camera_id}/current-usecase")
async def get_camera_current_usecase(
    camera_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get current active use case for a camera"""
    try:
        user_id = str(current_user["_id"])
        
        # Check camera permission
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "view")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to view this camera")
        
        # Get camera from database
        from mongodb_database import mongo_db
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")
        
        # Get active use cases
        active_usecase = camera.get("active_usecase", [])
        if isinstance(active_usecase, str):
            active_usecase = [active_usecase] if active_usecase not in ["none", ""] else []
        
        # Get assigned use cases
        assigned_usecase = camera.get("assigned_usecase", [])
        if isinstance(assigned_usecase, str):
            assigned_usecase = [assigned_usecase] if assigned_usecase not in ["none", ""] else []
        
        return {
            "success": True,
            "camera_id": camera_id,
            "active_usecase": active_usecase,
            "assigned_usecase": assigned_usecase,
            "detection_active": len(active_usecase) > 0,
            "primary_usecase": active_usecase[0] if active_usecase else "none"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Get camera current usecase error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get current use case")

@router.post("/{camera_id}/assign-usecase")
async def assign_camera_usecase(
    camera_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Assign use case to camera (updates assigned_usecase, not active)"""
    try:
        data = await request.json()
        usecase_id = data.get("usecase_id")
        
        if not usecase_id:
            raise HTTPException(status_code=400, detail="usecase_id is required")
        
        user_id = str(current_user["_id"])
        
        # Check camera permission
        has_permission = await PermissionMiddleware.check_camera_permission(user_id, camera_id, "modify")
        if not has_permission:
            raise HTTPException(status_code=403, detail="No permission to modify this camera")
        
        # Verify user has access to this use case
        if usecase_id != "none":
            usecases = await UseCaseRegistry.get_user_usecases(user_id)
            available_usecase_ids = [uc["usecase_id"] for uc in usecases]
            
            if usecase_id not in available_usecase_ids:
                raise HTTPException(status_code=403, detail=f"Use case '{usecase_id}' not available to user")
        
        # Update camera's assigned use case
        from mongodb_connection import async_db
        from bson import ObjectId
        from datetime import datetime
        
        update_data = {
            "assigned_usecase": [usecase_id] if usecase_id != "none" else [],
            "detection_updated_at": datetime.now()
        }
        
        result = await async_db.cameras.update_one(
            {"_id": ObjectId(camera_id)},
            {"$set": update_data}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Camera not found or no changes made")
        
        return {
            "success": True,
            "message": f"Use case '{usecase_id}' assigned to camera",
            "camera_id": camera_id,
            "assigned_usecase": usecase_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Assign camera usecase error: {e}")
        raise HTTPException(status_code=500, detail="Failed to assign use case")

@router.get("/usecases/summary")
async def get_usecases_summary(current_user: dict = Depends(get_current_user)):
    """Get summary of all use cases available to user"""
    try:
        user_id = str(current_user["_id"])
        
        # Get user's available use cases
        usecases = await UseCaseRegistry.get_user_usecases(user_id)
        
        # Group by category
        alerting_usecases = [uc for uc in usecases if uc["category"] == "ALERTING"]
        analytics_usecases = [uc for uc in usecases if uc["category"] == "ANALYTICS"]
        
        # Count default vs custom
        default_count = len([uc for uc in usecases if uc["is_default"]])
        custom_count = len([uc for uc in usecases if not uc["is_default"]])
        
        return {
            "success": True,
            "total_usecases": len(usecases),
            "alerting_count": len(alerting_usecases),
            "analytics_count": len(analytics_usecases),
            "default_count": default_count,
            "custom_count": custom_count,
            "categories": {
                "ALERTING": alerting_usecases,
                "ANALYTICS": analytics_usecases
            }
        }
        
    except Exception as e:
        print(f"❌ Get usecases summary error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get use cases summary")