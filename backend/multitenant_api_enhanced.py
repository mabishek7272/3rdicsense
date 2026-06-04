"""
Enhanced Multi-Tenant API Endpoints
Add these to your main.py file
"""

from fastapi import HTTPException, Depends, Request
from typing import List, Optional
from datetime import datetime
from bson import ObjectId
import re

from mongodb_connection import async_db
from mongodb_auth import get_current_active_user

# Location Management with Search
async def search_locations(
    query: str = "",
    current_user: dict = Depends(get_current_active_user)
):
    """Search locations with query"""
    try:
        user_id = str(current_user["_id"])
        
        # Build search filter
        search_filter = {"parentUserId": user_id}
        if query:
            search_filter["$or"] = [
                {"name": {"$regex": query, "$options": "i"}},
                {"address": {"$regex": query, "$options": "i"}}
            ]
        
        locations_cursor = async_db.locations.find(search_filter)
        locations = []
        
        async for location in locations_cursor:
            camera_count = await async_db.cameras.count_documents({
                "locationId": str(location["_id"])
            })
            
            locations.append({
                "id": str(location["_id"]),
                "name": location["name"],
                "address": location.get("address", ""),
                "cameraCount": camera_count
            })
        
        return {"locations": locations}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Bulk Camera Location Assignment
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
        location = await async_db.locations.find_one({
            "_id": ObjectId(location_id),
            "parentUserId": user_id
        })
        
        if not location:
            raise HTTPException(status_code=404, detail="Location not found")
        
        # Update cameras
        result = await async_db.cameras.update_many(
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

# Subuser Management
async def create_subuser(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new subuser"""
    try:
        data = await request.json()
        user_id = str(current_user["_id"])
        organization_id = current_user.get("organizationId")
        
        if not organization_id:
            raise HTTPException(status_code=400, detail="No organization found")
        
        # Get organization
        organization = await async_db.organizations.find_one({"_id": ObjectId(organization_id)})
        if not organization:
            raise HTTPException(status_code=400, detail="Organization not found")
        
        # Generate formatted username
        username = data.get("username", "")
        formatted_username = f"{username.lower()}@{organization['domain']}.svs.in"
        
        # Check username availability
        existing_user = await async_db.users.find_one({"username": formatted_username})
        if existing_user:
            raise HTTPException(status_code=400, detail="Username already exists")
        
        # Create subuser
        subuser_id = ObjectId()
        subuser = {
            "_id": subuser_id,
            "username": formatted_username,
            "email": formatted_username,
            "password": data.get("password"),
            "accountType": "child",
            "organizationId": organization_id,
            "parentUserId": user_id,
            "profile": data.get("profile", {}),
            "isActive": True,
            "createdAt": datetime.utcnow()
        }
        
        await async_db.users.insert_one(subuser)
        
        # Create permissions
        permissions = {
            "_id": ObjectId(),
            "userId": str(subuser_id),
            "organizationId": organization_id,
            "permissions": data.get("permissions", {}),
            "accessLevel": data.get("accessLevel", "location"),
            "allowedLocationIds": data.get("allowedLocationIds", []),
            "allowedCameraIds": data.get("allowedCameraIds", []),
            "createdAt": datetime.utcnow()
        }
        
        await async_db.user_permissions.insert_one(permissions)
        
        return {
            "status": "success",
            "message": "Subuser created successfully",
            "subuser": {
                "id": str(subuser_id),
                "username": formatted_username
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Get filtered alerts for subusers
async def get_filtered_alerts_for_subuser(
    current_user: dict = Depends(get_current_active_user),
    location_id: str = None,
    camera_id: str = None,
    usecase: str = None,
    limit: int = 20
):
    """Get alerts filtered by subuser permissions"""
    try:
        user_id = str(current_user["_id"])
        
        # Check if user is subuser
        if current_user.get("accountType") == "child":
            # Get user permissions
            permissions = await async_db.user_permissions.find_one({"userId": user_id})
            if not permissions:
                return {"alerts": [], "total": 0}
            
            # Build filter based on permissions
            alert_filter = {"parentUserId": current_user.get("parentUserId")}
            
            # Apply location filter if user has location-level access
            if permissions.get("accessLevel") == "location":
                allowed_locations = permissions.get("allowedLocationIds", [])
                if location_id and location_id in allowed_locations:
                    alert_filter["locationId"] = location_id
                elif allowed_locations:
                    alert_filter["locationId"] = {"$in": allowed_locations}
                else:
                    return {"alerts": [], "total": 0}
            
            # Apply camera filter if user has camera-level access
            elif permissions.get("accessLevel") == "camera":
                allowed_cameras = permissions.get("allowedCameraIds", [])
                if camera_id and camera_id in allowed_cameras:
                    alert_filter["camera_id"] = camera_id
                elif allowed_cameras:
                    alert_filter["camera_id"] = {"$in": allowed_cameras}
                else:
                    return {"alerts": [], "total": 0}
            
            # Apply usecase filter
            if usecase:
                alert_filter["usecase"] = usecase
        
        else:
            # Parent user - no restrictions
            alert_filter = {"parentUserId": user_id}
            if location_id:
                alert_filter["locationId"] = location_id
            if camera_id:
                alert_filter["camera_id"] = camera_id
            if usecase:
                alert_filter["usecase"] = usecase
        
        # Get alerts from user_alerts collection
        user_alerts_doc = await async_db.user_alerts.find_one({"user_id": alert_filter["parentUserId"]})
        
        if not user_alerts_doc:
            return {"alerts": [], "total": 0}
        
        # Filter alerts based on permissions
        all_alerts = user_alerts_doc.get("alerts", [])
        filtered_alerts = []
        
        for alert in all_alerts:
            # Apply filters
            if location_id and alert.get("locationId") != location_id:
                continue
            if camera_id and alert.get("camera_id") != camera_id:
                continue
            if usecase and alert.get("usecase") != usecase:
                continue
            
            filtered_alerts.append(alert)
        
        # Apply limit
        paginated_alerts = filtered_alerts[:limit]
        
        return {"alerts": paginated_alerts, "total": len(filtered_alerts)}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Location CRUD
async def create_location(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new location"""
    try:
        data = await request.json()
        user_id = str(current_user["_id"])
        organization_id = current_user.get("organizationId")
        
        location_id = ObjectId()
        location = {
            "_id": location_id,
            "name": data.get("name"),
            "description": data.get("description", ""),
            "organizationId": organization_id,
            "parentUserId": user_id,
            "address": data.get("address", ""),
            "coordinates": data.get("coordinates", {"lat": 0, "lng": 0}),
            "createdAt": datetime.utcnow()
        }
        
        await async_db.locations.insert_one(location)
        
        return {
            "status": "success",
            "message": "Location created successfully",
            "location": {
                "id": str(location_id),
                "name": data.get("name")
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def get_locations(current_user: dict = Depends(get_current_active_user)):
    """Get all locations for current user"""
    try:
        user_id = str(current_user["_id"])
        
        locations_cursor = async_db.locations.find({"parentUserId": user_id})
        locations = []
        
        async for location in locations_cursor:
            camera_count = await async_db.cameras.count_documents({
                "locationId": str(location["_id"])
            })
            
            locations.append({
                "id": str(location["_id"]),
                "name": location["name"],
                "description": location.get("description", ""),
                "address": location.get("address", ""),
                "coordinates": location.get("coordinates", {"lat": 0, "lng": 0}),
                "cameraCount": camera_count,
                "createdAt": location.get("createdAt")
            })
        
        return locations
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Get subusers
async def get_subusers(current_user: dict = Depends(get_current_active_user)):
    """Get all subusers for current parent user"""
    try:
        user_id = str(current_user["_id"])
        
        subusers_cursor = async_db.users.find({
            "parentUserId": user_id,
            "accountType": "child"
        })
        
        subusers = []
        async for subuser in subusers_cursor:
            # Get permissions
            permissions = await async_db.user_permissions.find_one({
                "userId": str(subuser["_id"])
            })
            
            subuser_data = {
                "id": str(subuser["_id"]),
                "username": subuser["username"],
                "profile": subuser.get("profile", {}),
                "permissions": permissions.get("permissions", {}) if permissions else {},
                "accessLevel": permissions.get("accessLevel", "location") if permissions else "location",
                "allowedLocationIds": permissions.get("allowedLocationIds", []) if permissions else [],
                "allowedCameraIds": permissions.get("allowedCameraIds", []) if permissions else [],
                "isActive": subuser.get("isActive", True),
                "lastLogin": subuser.get("lastLogin"),
                "createdAt": subuser.get("createdAt")
            }
            subusers.append(subuser_data)
        
        return subusers
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))