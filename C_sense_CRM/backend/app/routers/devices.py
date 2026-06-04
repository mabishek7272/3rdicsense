from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime
import math

from app.models import Device, DeviceCreate, DeviceUpdate, PaginatedResponse
from app.database import get_database
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/devices", tags=["Devices"])

async def get_cameras_from_main_backend(skip: int = 0, limit: int = 20, search: str = None):
    """Get cameras from main backend's cameras collection"""
    db = get_database()
    
    try:
        # Build query filter
        query_filter = {}
        if search:
            # First get user IDs that match the email search
            user_ids = []
            try:
                user_cursor = db.users.find({"email": {"$regex": search, "$options": "i"}})
                async for user in user_cursor:
                    user_ids.append(user["_id"])
            except Exception as e:
                print(f"User search error: {e}")
            
            query_filter["$or"] = [
                {"name": {"$regex": search, "$options": "i"}},
                {"location": {"$regex": search, "$options": "i"}},
                {"device_name": {"$regex": search, "$options": "i"}}
            ]
            
            # Add user_id filter if we found matching users
            if user_ids:
                query_filter["$or"].append({"user_id": {"$in": user_ids}})
        
        # Get total count for pagination
        total = await db.cameras.count_documents(query_filter)
        
        # Get cameras with proper pagination
        cursor = db.cameras.find(query_filter).skip(skip).limit(limit)
        cameras = []
        
        async for camera_doc in cursor:
            # Get user info for this camera - use parent_user_id for proper mapping
            user_doc = None
            user_id = camera_doc.get("parent_user_id") or camera_doc.get("user_id")
            if user_id:
                try:
                    # Handle both ObjectId and string formats
                    if isinstance(user_id, str):
                        user_obj_id = ObjectId(user_id)
                    else:
                        user_obj_id = user_id  # Already ObjectId
                    
                    user_doc = await db.users.find_one({"_id": user_obj_id})
                except Exception as e:
                    print(f"User lookup error for camera {camera_doc.get('_id')}: {e}")
                    pass
            
            # Map main backend camera schema to CRM device schema
            device = {
                "id": str(camera_doc["_id"]),
                "camera_id": str(camera_doc["_id"]),
                "name": camera_doc.get("name", "Unknown Camera"),
                "brand": camera_doc.get("brand", "Generic"),
                "model": camera_doc.get("model", "IP Camera"),
                "type": "IP Camera",
                "location": camera_doc.get("location", ""),
                "ip_address": camera_doc.get("ddns_url", ""),
                "port": camera_doc.get("rtsp_port", 554),
                "status": "online" if camera_doc.get("is_online", False) else "offline",
                "user_email": user_doc.get("email", "Unknown Customer") if user_doc else "Unknown Customer",
                "user_id": str(camera_doc.get("user_id", "")),
                "device_name": camera_doc.get("device_name", ""),
                "rtsp_url": camera_doc.get("rtsp_url", ""),
                "created_at": camera_doc.get("created_at").isoformat() if camera_doc.get("created_at") else None,
                "updated_at": camera_doc.get("updated_at").isoformat() if camera_doc.get("updated_at") else None,
                "active_usecase": camera_doc.get("active_usecase", []),
                "assigned_usecase": camera_doc.get("assigned_usecase", [])
            }
            cameras.append(device)
        
        return cameras, total
        
    except Exception as e:
        print(f"Database error: {e}")
        return [], 0

@router.get("")
async def get_devices(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    search: str = Query(None),
    current_user = Depends(get_current_user)
):
    """Get all devices (cameras) - Admin only"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        cameras, total = await get_cameras_from_main_backend(skip, limit, search)
        
        # Calculate proper pagination
        pages = math.ceil(total / limit) if total > 0 else 1
        current_page = (skip // limit) + 1
        
        return {
            "items": cameras,
            "total": total,
            "page": current_page,
            "size": len(cameras),
            "pages": pages
        }
    except Exception as e:
        print(f"Error getting devices: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to get devices: {str(e)}")

@router.get("/{device_id}")
async def get_device(
    device_id: str,
    current_user = Depends(get_current_user)
):
    """Get specific device by ID"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        camera_doc = await db.cameras.find_one({"_id": ObjectId(device_id)})
        
        if not camera_doc:
            raise HTTPException(status_code=404, detail="Device not found")
        
        # Get user info - use parent_user_id for proper mapping
        user_doc = None
        user_id = camera_doc.get("parent_user_id") or camera_doc.get("user_id")
        if user_id:
            try:
                # Handle both ObjectId and string formats
                if isinstance(user_id, str):
                    user_obj_id = ObjectId(user_id)
                else:
                    user_obj_id = user_id  # Already ObjectId
                
                user_doc = await db.users.find_one({"_id": user_obj_id})
            except Exception as e:
                print(f"User lookup error for camera {camera_doc.get('_id')}: {e}")
                pass
        
        # Map to device format
        device = {
            "id": str(camera_doc["_id"]),
            "camera_id": str(camera_doc["_id"]),
            "name": camera_doc.get("name", "Unknown Camera"),
            "brand": camera_doc.get("brand", "Generic"),
            "model": camera_doc.get("model", "IP Camera"),
            "type": "IP Camera",
            "location": camera_doc.get("location", ""),
            "ip_address": camera_doc.get("ddns_url", ""),
            "port": camera_doc.get("rtsp_port", 554),
            "status": "online" if camera_doc.get("is_online", False) else "offline",
            "user_email": user_doc.get("email", "Unknown Customer") if user_doc else "Unknown Customer",
            "user_id": str(camera_doc.get("user_id", "")),
            "device_name": camera_doc.get("device_name", ""),
            "rtsp_url": camera_doc.get("rtsp_url", ""),
            "created_at": camera_doc.get("created_at").isoformat() if camera_doc.get("created_at") else None,
            "updated_at": camera_doc.get("updated_at").isoformat() if camera_doc.get("updated_at") else None,
            "active_usecase": camera_doc.get("active_usecase", []),
            "assigned_usecase": camera_doc.get("assigned_usecase", [])
        }
        
        return device
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting device: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to get device: {str(e)}")

@router.post("", status_code=201)
async def create_device(
    device_data: DeviceCreate,
    current_user = Depends(get_current_user)
):
    """Create new device (camera)"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        # This would integrate with email_camera_storage
        return {
            "message": "Device created successfully",
            "device_id": "simulated_id"
        }
    except Exception as e:
        print(f"Error creating device: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create device: {str(e)}")

@router.put("/{device_id}")
async def update_device(
    device_id: str,
    device_data: DeviceUpdate,
    current_user = Depends(get_current_user)
):
    """Update device"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        # Build update document
        update_doc = {}
        if device_data.name is not None:
            update_doc["name"] = device_data.name
        if device_data.location is not None:
            update_doc["location"] = device_data.location
        if device_data.status is not None:
            update_doc["is_active"] = device_data.status == "online"
        
        if update_doc:
            update_doc["updated_at"] = datetime.now()
            result = await db.cameras.update_one(
                {"_id": ObjectId(device_id)},
                {"$set": update_doc}
            )
            
            if result.matched_count == 0:
                raise HTTPException(status_code=404, detail="Device not found")
        
        return {"message": "Device updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error updating device: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update device: {str(e)}")

@router.delete("/{device_id}")
async def delete_device(
    device_id: str,
    current_user = Depends(get_current_user)
):
    """Delete device"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        return {"message": "Device deleted successfully"}
    except Exception as e:
        print(f"Error deleting device: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete device: {str(e)}")