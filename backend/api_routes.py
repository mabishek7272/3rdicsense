"""
API Routes for Subuser Management and Use Case Registry
All API endpoints for frontend integration
Frontend: All API calls reference endpoints in this file
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Optional
from subuser_service import subuser_service
from usecase_service import usecase_service

# Create routers
subuser_router = APIRouter(prefix="/api/subusers", tags=["subusers"])
usecase_router = APIRouter(prefix="/api/usecases", tags=["usecases"])
crm_router = APIRouter(prefix="/api/crm", tags=["crm"])

# Pydantic models for request/response
class SubuserCreate(BaseModel):
    email: str
    name: str
    access_type: str  # camera_based, location_based, usecase_based
    camera_ids: Optional[List[str]] = []
    locations: Optional[List[str]] = []
    usecase_ids: Optional[List[str]] = []

class SubuserPermissionUpdate(BaseModel):
    camera_ids: Optional[List[str]] = []
    locations: Optional[List[str]] = []
    usecase_ids: Optional[List[str]] = []

class UseCaseCreate(BaseModel):
    usecase_id: str
    name: str
    description: str
    model_class: Optional[str] = "CustomModel"

class UseCaseAssignment(BaseModel):
    user_id: str
    usecase_id: str
    assigned_by_crm: Optional[bool] = False

# Subuser Management Routes
@subuser_router.post("/create/{parent_user_id}")
async def create_subuser(parent_user_id: str, subuser_data: SubuserCreate):
    """Create a new subuser with specified access permissions"""
    try:
        result = subuser_service.create_subuser(parent_user_id, subuser_data.dict())
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@subuser_router.get("/{parent_user_id}")
async def get_parent_subusers(parent_user_id: str):
    """Get all subusers for a parent user"""
    try:
        subusers = subuser_service.get_parent_subusers(parent_user_id)
        return {"success": True, "data": subusers}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@subuser_router.put("/{subuser_id}/permissions")
async def update_subuser_permissions(subuser_id: str, permissions: SubuserPermissionUpdate):
    """Update subuser permissions"""
    try:
        success = subuser_service.update_subuser_permissions(subuser_id, permissions.dict())
        return {"success": success}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@subuser_router.get("/cameras/accessible/{subuser_email}")
async def get_accessible_cameras(subuser_email: str):
    """Get all cameras accessible to a subuser"""
    try:
        cameras = subuser_service.get_accessible_cameras(subuser_email)
        return {"success": True, "data": cameras}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@subuser_router.get("/permissions/{subuser_email}")
async def get_subuser_permissions(subuser_email: str):
    """Get permissions for a specific subuser"""
    try:
        permissions = subuser_service.get_subuser_permissions(subuser_email)
        if not permissions:
            raise HTTPException(status_code=404, detail="Subuser not found")
        return {"success": True, "data": permissions}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@subuser_router.delete("/{subuser_id}")
async def deactivate_subuser(subuser_id: str):
    """Deactivate a subuser"""
    try:
        success = subuser_service.deactivate_subuser(subuser_id)
        return {"success": success}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Use Case Management Routes
@usecase_router.get("/default")
async def get_default_usecases():
    """Get all default use cases available to everyone"""
    try:
        usecases = usecase_service.get_default_usecases()
        return {"success": True, "data": usecases}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@usecase_router.get("/available/{user_id}")
async def get_user_available_usecases(user_id: str):
    """Get all use cases available to a specific user"""
    try:
        usecases = usecase_service.get_user_available_usecases(user_id)
        return {"success": True, "data": usecases}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@usecase_router.post("/create")
async def create_custom_usecase(usecase_data: UseCaseCreate):
    """Create a new custom use case"""
    try:
        usecase_id = usecase_service.create_custom_usecase(usecase_data.dict())
        return {"success": True, "usecase_id": usecase_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@usecase_router.post("/assign")
async def assign_usecase_to_user(assignment: UseCaseAssignment):
    """Assign a use case to a user"""
    try:
        success = usecase_service.assign_usecase_to_user(
            assignment.user_id, 
            assignment.usecase_id, 
            assignment.assigned_by_crm
        )
        return {"success": success}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@usecase_router.get("/assignments/{user_id}")
async def get_user_usecase_assignments(user_id: str):
    """Get all use case assignments for a user"""
    try:
        assignments = usecase_service.get_user_usecase_assignments(user_id)
        return {"success": True, "data": assignments}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@usecase_router.delete("/revoke/{user_id}/{usecase_id}")
async def revoke_usecase_assignment(user_id: str, usecase_id: str):
    """Revoke a use case assignment from a user"""
    try:
        success = usecase_service.revoke_usecase_assignment(user_id, usecase_id)
        return {"success": success}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@usecase_router.get("/validate/{user_id}/{usecase_id}")
async def validate_user_usecase_access(user_id: str, usecase_id: str):
    """Check if user has access to a specific use case"""
    try:
        has_access = usecase_service.validate_user_usecase_access(user_id, usecase_id)
        return {"success": True, "has_access": has_access}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# CRM Integration Routes
@crm_router.post("/assign-usecase")
async def crm_assign_usecase(assignment: UseCaseAssignment):
    """CRM endpoint to assign use case to customer"""
    try:
        assignment.assigned_by_crm = True
        success = usecase_service.assign_usecase_to_user(
            assignment.user_id, 
            assignment.usecase_id, 
            True
        )
        return {"success": success, "message": "Use case assigned via CRM"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@crm_router.get("/customers/{customer_id}/usecases")
async def get_customer_usecases(customer_id: str):
    """Get all use cases for a customer (for CRM)"""
    try:
        usecases = usecase_service.get_user_available_usecases(customer_id)
        assignments = usecase_service.get_user_usecase_assignments(customer_id)
        return {
            "success": True, 
            "available_usecases": usecases,
            "assignments": assignments
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@crm_router.get("/customers/{customer_id}/subusers")
async def get_customer_subusers(customer_id: str):
    """Get all subusers for a customer (for CRM)"""
    try:
        subusers = subuser_service.get_parent_subusers(customer_id)
        return {"success": True, "data": subusers}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Camera validation endpoint
@subuser_router.get("/validate-camera-access/{subuser_email}/{camera_id}")
async def validate_camera_access(subuser_email: str, camera_id: str):
    """Validate if subuser has access to specific camera"""
    try:
        has_access = subuser_service.validate_camera_access(subuser_email, camera_id)
        return {"success": True, "has_access": has_access}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))