"""
Multi-Tenant API Endpoints for C.SENSE System

This module contains the new API endpoints for multi-tenant functionality.
Add these endpoints to your main.py file.
"""

from fastapi import HTTPException, Depends, Request, status
from typing import List, Optional
from datetime import datetime
from bson import ObjectId
import re

from multitenant_models import *
from mongodb_auth import get_current_active_user

# Helper Functions
def generate_username(name: str, domain: str) -> str:
    """Generate username in format: name@domain.svs.in"""
    # Clean the name (remove spaces, special chars)
    clean_name = re.sub(r'[^a-zA-Z0-9]', '', name.lower())
    return f"{clean_name}@{domain}.svs.in"

def check_username_availability(username: str, db) -> bool:
    """Check if username is available"""
    existing_user = db.users.find_one({"username": username})
    return existing_user is None

def extract_domain_from_parent_email(email: str) -> str:
    """Extract domain from parent email for organization"""
    parts = email.split('@')
    if len(parts) != 2:
        return 'default-org'
    
    domain = parts[1].replace('.', '-')
    return domain

async def check_parent_permissions(current_user: dict, required_permission: str = None) -> bool:
    """Check if current user is parent and has required permissions"""
    if current_user.get("accountType") != "parent":
        return False
    
    # Add specific permission checks here if needed
    return True

async def log_activity(user_id: str, parent_user_id: str, organization_id: str, 
                      action_type: ActionType, details: ActivityDetails, db):
    """Log user activity"""
    try:
        activity_log = {
            "_id": ObjectId(),
            "userId": user_id,
            "parentUserId": parent_user_id,
            "organizationId": organization_id,
            "actionType": action_type.value,
            "details": details.dict(),
            "timestamp": datetime.utcnow(),
            "isRead": False
        }
        
        await db.activity_logs.insert_one(activity_log)
        
        # Create notification for parent
        notification = {
            "_id": ObjectId(),
            "recipientId": parent_user_id,
            "type": NotificationType.ACTIVITY_LOG.value,
            "title": f"User Activity: {action_type.value.replace('_', ' ').title()}",
            "message": f"User performed action: {action_type.value}",
            "data": {"activityLogId": str(activity_log["_id"])},
            "isRead": False,
            "createdAt": datetime.utcnow()
        }
        
        await db.notifications.insert_one(notification)
        
    except Exception as e:
        print(f"Failed to log activity: {e}")

# API Endpoints

@app.get("/api/management/overview")
async def get_management_overview(current_user: dict = Depends(get_current_active_user)):
    """Get management overview for parent users"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        organization_id = current_user.get("organizationId")
        
        if not organization_id:
            raise HTTPException(status_code=400, detail="No organization found for user")
        
        # Get counts
        subusers_count = await mongo_db.db.users.count_documents({
            "parentUserId": user_id,
            "accountType": "child"
        })
        
        locations_count = await mongo_db.db.locations.count_documents({
            "parentUserId": user_id
        })
        
        cameras_count = await mongo_db.db.cameras.count_documents({
            "parentUserId": user_id
        })
        
        pending_requests = await mongo_db.db.access_requests.count_documents({
            "parentUserId": user_id,
            "status": "pending"
        })
        
        return {
            "subusers": subusers_count,
            "locations": locations_count,
            "cameras": cameras_count,
            "pendingRequests": pending_requests
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Subuser Management Endpoints

@app.get("/api/management/subusers", response_model=List[SubUserResponse])
async def get_subusers(current_user: dict = Depends(get_current_active_user)):
    """Get all subusers for current parent user"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        
        # Get subusers
        subusers_cursor = mongo_db.db.users.find({
            "parentUserId": user_id,
            "accountType": "child"
        })
        
        subusers = []
        async for subuser in subusers_cursor:
            # Get permissions
            permissions = await mongo_db.db.user_permissions.find_one({
                "userId": str(subuser["_id"])
            })
            
            subuser_response = SubUserResponse(
                id=str(subuser["_id"]),
                username=subuser["username"],
                profile=subuser.get("profile", {}),
                permissions=permissions.get("permissions", {}) if permissions else {},
                accessLevel=permissions.get("accessLevel", "location") if permissions else "location",
                allowedLocationIds=permissions.get("allowedLocationIds", []) if permissions else [],
                allowedCameraIds=permissions.get("allowedCameraIds", []) if permissions else [],
                isActive=subuser.get("isActive", True),
                lastLogin=subuser.get("lastLogin"),
                createdAt=subuser.get("createdAt")
            )
            subusers.append(subuser_response)
        
        return subusers
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/management/subusers")
async def create_subuser(
    request: CreateSubUserRequest,
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new subuser"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        organization_id = current_user.get("organizationId")
        
        if not organization_id:
            raise HTTPException(status_code=400, detail="No organization found for user")
        
        # Get organization to extract domain
        organization = await mongo_db.db.organizations.find_one({"_id": ObjectId(organization_id)})
        if not organization:
            raise HTTPException(status_code=400, detail="Organization not found")
        
        # Generate formatted username
        formatted_username = generate_username(request.username, organization["domain"])
        
        # Check username availability
        if not check_username_availability(formatted_username, mongo_db.db):
            raise HTTPException(status_code=400, detail="Username already exists")
        
        # Create subuser
        subuser_id = ObjectId()
        subuser = {
            "_id": subuser_id,
            "username": formatted_username,
            "email": formatted_username,  # Use username as email
            "password": request.password,  # In production, hash this
            "accountType": "child",
            "organizationId": organization_id,
            "parentUserId": user_id,
            "profile": request.profile.dict(),
            "isActive": True,
            "lastLogin": None,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }
        
        await mongo_db.db.users.insert_one(subuser)
        
        # Create permissions
        permissions = {
            "_id": ObjectId(),
            "userId": str(subuser_id),
            "organizationId": organization_id,
            "permissions": request.permissions.dict(),
            "accessLevel": request.accessLevel.value,
            "allowedLocationIds": request.allowedLocationIds,
            "allowedCameraIds": request.allowedCameraIds,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }
        
        await mongo_db.db.user_permissions.insert_one(permissions)
        
        # Log activity
        await log_activity(
            user_id=user_id,
            parent_user_id=user_id,
            organization_id=organization_id,
            action_type=ActionType.SUBUSER_CREATED,
            details=ActivityDetails(
                entityType="user",
                entityId=str(subuser_id),
                entityName=formatted_username,
                changes={"username": formatted_username, "permissions": request.permissions.dict()}
            ),
            db=mongo_db.db
        )
        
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

@app.put("/api/management/subusers/{subuser_id}")
async def update_subuser_permissions(
    subuser_id: str,
    request: UpdatePermissionsRequest,
    current_user: dict = Depends(get_current_active_user)
):
    """Update subuser permissions"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        
        # Verify subuser belongs to current parent
        subuser = await mongo_db.db.users.find_one({
            "_id": ObjectId(subuser_id),
            "parentUserId": user_id
        })
        
        if not subuser:
            raise HTTPException(status_code=404, detail="Subuser not found")
        
        # Update permissions
        update_data = {
            "permissions": request.permissions.dict(),
            "updatedAt": datetime.utcnow()
        }
        
        if request.accessLevel:
            update_data["accessLevel"] = request.accessLevel.value
        if request.allowedLocationIds is not None:
            update_data["allowedLocationIds"] = request.allowedLocationIds
        if request.allowedCameraIds is not None:
            update_data["allowedCameraIds"] = request.allowedCameraIds
        
        await mongo_db.db.user_permissions.update_one(
            {"userId": subuser_id},
            {"$set": update_data}
        )
        
        # Log activity
        await log_activity(
            user_id=user_id,
            parent_user_id=user_id,
            organization_id=current_user.get("organizationId"),
            action_type=ActionType.PERMISSIONS_CHANGED,
            details=ActivityDetails(
                entityType="user",
                entityId=subuser_id,
                entityName=subuser["username"],
                changes=update_data
            ),
            db=mongo_db.db
        )
        
        return {"status": "success", "message": "Permissions updated successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/management/subusers/{subuser_id}")
async def delete_subuser(
    subuser_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Delete a subuser"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        
        # Verify subuser belongs to current parent
        subuser = await mongo_db.db.users.find_one({
            "_id": ObjectId(subuser_id),
            "parentUserId": user_id
        })
        
        if not subuser:
            raise HTTPException(status_code=404, detail="Subuser not found")
        
        # Delete user and permissions
        await mongo_db.db.users.delete_one({"_id": ObjectId(subuser_id)})
        await mongo_db.db.user_permissions.delete_one({"userId": subuser_id})
        
        # Log activity
        await log_activity(
            user_id=user_id,
            parent_user_id=user_id,
            organization_id=current_user.get("organizationId"),
            action_type=ActionType.SUBUSER_MODIFIED,
            details=ActivityDetails(
                entityType="user",
                entityId=subuser_id,
                entityName=subuser["username"],
                changes={"action": "deleted"}
            ),
            db=mongo_db.db
        )
        
        return {"status": "success", "message": "Subuser deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Location Management Endpoints

@app.get("/api/management/locations", response_model=List[LocationResponse])
async def get_locations(current_user: dict = Depends(get_current_active_user)):
    """Get all locations for current user"""
    try:
        user_id = str(current_user["_id"])
        
        # Get locations
        locations_cursor = mongo_db.db.locations.find({"parentUserId": user_id})
        
        locations = []
        async for location in locations_cursor:
            # Count cameras in this location
            camera_count = await mongo_db.db.cameras.count_documents({
                "locationId": str(location["_id"])
            })
            
            location_response = LocationResponse(
                id=str(location["_id"]),
                name=location["name"],
                description=location.get("description", ""),
                address=location.get("address", ""),
                coordinates=location.get("coordinates", {"lat": 0, "lng": 0}),
                cameraCount=camera_count,
                createdAt=location.get("createdAt")
            )
            locations.append(location_response)
        
        return locations
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/management/locations")
async def create_location(
    request: CreateLocationRequest,
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new location"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        organization_id = current_user.get("organizationId")
        
        location_id = ObjectId()
        location = {
            "_id": location_id,
            "name": request.name,
            "description": request.description,
            "organizationId": organization_id,
            "parentUserId": user_id,
            "address": request.address,
            "coordinates": request.coordinates.dict() if request.coordinates else {"lat": 0, "lng": 0},
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }
        
        await mongo_db.db.locations.insert_one(location)
        
        # Log activity
        await log_activity(
            user_id=user_id,
            parent_user_id=user_id,
            organization_id=organization_id,
            action_type=ActionType.LOCATION_ADDED,
            details=ActivityDetails(
                entityType="location",
                entityId=str(location_id),
                entityName=request.name,
                changes={"name": request.name, "address": request.address}
            ),
            db=mongo_db.db
        )
        
        return {
            "status": "success",
            "message": "Location created successfully",
            "location": {
                "id": str(location_id),
                "name": request.name
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/management/locations/{location_id}")
async def delete_location(
    location_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Delete a location"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        
        # Check if location has cameras
        camera_count = await mongo_db.db.cameras.count_documents({
            "locationId": location_id
        })
        
        if camera_count > 0:
            raise HTTPException(
                status_code=400, 
                detail=f"Cannot delete location. {camera_count} cameras are assigned to this location."
            )
        
        # Verify location belongs to current user
        location = await mongo_db.db.locations.find_one({
            "_id": ObjectId(location_id),
            "parentUserId": user_id
        })
        
        if not location:
            raise HTTPException(status_code=404, detail="Location not found")
        
        # Delete location
        await mongo_db.db.locations.delete_one({"_id": ObjectId(location_id)})
        
        # Log activity
        await log_activity(
            user_id=user_id,
            parent_user_id=user_id,
            organization_id=current_user.get("organizationId"),
            action_type=ActionType.LOCATION_DELETED,
            details=ActivityDetails(
                entityType="location",
                entityId=location_id,
                entityName=location["name"],
                changes={"action": "deleted"}
            ),
            db=mongo_db.db
        )
        
        return {"status": "success", "message": "Location deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Access Request Endpoints

@app.get("/api/management/access-requests", response_model=List[AccessRequestResponse])
async def get_access_requests(current_user: dict = Depends(get_current_active_user)):
    """Get pending access requests for parent user"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        
        # Get access requests
        requests_cursor = mongo_db.db.access_requests.find({
            "parentUserId": user_id,
            "status": "pending"
        }).sort("createdAt", -1)
        
        requests = []
        async for request in requests_cursor:
            # Get requester info
            requester = await mongo_db.db.users.find_one({
                "_id": ObjectId(request["requesterId"])
            })
            
            if requester:
                request_response = AccessRequestResponse(
                    id=str(request["_id"]),
                    requesterName=requester.get("profile", {}).get("name", "Unknown"),
                    requesterUsername=requester["username"],
                    requestType=request["requestType"],
                    requestedPermissions=request["requestedPermissions"],
                    message=request.get("message", ""),
                    status=request["status"],
                    createdAt=request["createdAt"]
                )
                requests.append(request_response)
        
        return requests
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/management/access-requests")
async def create_access_request(
    request_type: str,
    requested_permissions: RequestedPermissions,
    message: Optional[str] = "",
    current_user: dict = Depends(get_current_active_user)
):
    """Create an access request (for subusers)"""
    try:
        if current_user.get("accountType") != "child":
            raise HTTPException(status_code=403, detail="Only subusers can create access requests")
        
        user_id = str(current_user["_id"])
        parent_user_id = current_user.get("parentUserId")
        organization_id = current_user.get("organizationId")
        
        if not parent_user_id:
            raise HTTPException(status_code=400, detail="No parent user found")
        
        # Check for existing pending request
        existing_request = await mongo_db.db.access_requests.find_one({
            "requesterId": user_id,
            "status": "pending"
        })
        
        if existing_request:
            raise HTTPException(status_code=400, detail="You already have a pending access request")
        
        # Create access request
        request_id = ObjectId()
        access_request = {
            "_id": request_id,
            "requesterId": user_id,
            "parentUserId": parent_user_id,
            "organizationId": organization_id,
            "requestType": request_type,
            "requestedPermissions": requested_permissions.dict(),
            "message": message,
            "status": "pending",
            "createdAt": datetime.utcnow(),
            "respondedAt": None
        }
        
        await mongo_db.db.access_requests.insert_one(access_request)
        
        # Create notification for parent
        notification = {
            "_id": ObjectId(),
            "recipientId": parent_user_id,
            "type": NotificationType.ACCESS_REQUEST.value,
            "title": "New Access Request",
            "message": f"User {current_user['username']} has requested {request_type} access",
            "data": {"requestId": str(request_id)},
            "isRead": False,
            "createdAt": datetime.utcnow()
        }
        
        await mongo_db.db.notifications.insert_one(notification)
        
        return {
            "status": "success",
            "message": "Access request submitted successfully",
            "requestId": str(request_id)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/management/access-requests/{request_id}/approve")
async def approve_access_request(
    request_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Approve an access request"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        
        # Get access request
        access_request = await mongo_db.db.access_requests.find_one({
            "_id": ObjectId(request_id),
            "parentUserId": user_id,
            "status": "pending"
        })
        
        if not access_request:
            raise HTTPException(status_code=404, detail="Access request not found")
        
        # Update user permissions
        current_permissions = await mongo_db.db.user_permissions.find_one({
            "userId": access_request["requesterId"]
        })
        
        if current_permissions:
            # Merge requested permissions with current permissions
            updated_permissions = current_permissions["permissions"].copy()
            requested = access_request["requestedPermissions"]
            
            # Update camera permissions
            if "cameras" in requested:
                updated_permissions["cameras"].update(requested["cameras"])
            
            # Update alert permissions
            if "alerts" in requested:
                updated_permissions["alerts"].update(requested["alerts"])
            
            await mongo_db.db.user_permissions.update_one(
                {"userId": access_request["requesterId"]},
                {
                    "$set": {
                        "permissions": updated_permissions,
                        "updatedAt": datetime.utcnow()
                    }
                }
            )
        
        # Update request status
        await mongo_db.db.access_requests.update_one(
            {"_id": ObjectId(request_id)},
            {
                "$set": {
                    "status": "approved",
                    "respondedAt": datetime.utcnow()
                }
            }
        )
        
        return {"status": "success", "message": "Access request approved"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/management/access-requests/{request_id}/reject")
async def reject_access_request(
    request_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Reject an access request"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        
        # Update request status
        result = await mongo_db.db.access_requests.update_one(
            {
                "_id": ObjectId(request_id),
                "parentUserId": user_id,
                "status": "pending"
            },
            {
                "$set": {
                    "status": "rejected",
                    "respondedAt": datetime.utcnow()
                }
            }
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Access request not found")
        
        return {"status": "success", "message": "Access request rejected"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Username Validation Endpoint

@app.post("/api/management/check-username", response_model=UsernameCheckResponse)
async def check_username_availability_endpoint(
    request: UsernameCheckRequest,
    current_user: dict = Depends(get_current_active_user)
):
    """Check if username is available and return formatted version"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        organization_id = current_user.get("organizationId")
        organization = await mongo_db.db.organizations.find_one({"_id": ObjectId(organization_id)})
        
        if not organization:
            raise HTTPException(status_code=400, detail="Organization not found")
        
        # Generate formatted username
        formatted_username = generate_username(request.username, organization["domain"])
        
        # Check availability
        is_available = check_username_availability(formatted_username, mongo_db.db)
        
        suggested_username = None
        if not is_available:
            # Generate suggestions
            for i in range(1, 10):
                suggestion = f"{formatted_username.split('@')[0]}{i}@{organization['domain']}.svs.in"
                if check_username_availability(suggestion, mongo_db.db):
                    suggested_username = suggestion
                    break
        
        return UsernameCheckResponse(
            available=is_available,
            suggestedUsername=suggested_username,
            formattedUsername=formatted_username
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Activity Logs Endpoint

@app.get("/api/management/activity-logs", response_model=List[ActivityLogResponse])
async def get_activity_logs(
    limit: int = 50,
    current_user: dict = Depends(get_current_active_user)
):
    """Get activity logs for parent user"""
    try:
        if not await check_parent_permissions(current_user):
            raise HTTPException(status_code=403, detail="Access denied. Parent account required.")
        
        user_id = str(current_user["_id"])
        
        # Get activity logs
        logs_cursor = mongo_db.db.activity_logs.find({
            "parentUserId": user_id
        }).sort("timestamp", -1).limit(limit)
        
        logs = []
        async for log in logs_cursor:
            # Get user info
            user = await mongo_db.db.users.find_one({
                "_id": ObjectId(log["userId"])
            })
            
            log_response = ActivityLogResponse(
                id=str(log["_id"]),
                userName=user.get("profile", {}).get("name", "Unknown") if user else "Unknown",
                actionType=log["actionType"],
                details=log["details"],
                timestamp=log["timestamp"],
                isRead=log.get("isRead", False)
            )
            logs.append(log_response)
        
        return logs
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))