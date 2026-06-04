"""
Use Case Registry System
Manages default and user-specific use cases dynamically
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import List, Dict, Any, Optional
from bson import ObjectId
from datetime import datetime
from mongodb_database import mongo_db
from mongodb_auth import get_current_user

router = APIRouter(prefix="/api/usecases", tags=["Use Case Management"])

# Default use cases available to all users
DEFAULT_USECASES = [
    {
        "usecase_id": "fire_smoke_detection",
        "name": "Fire & Smoke Detection",
        "description": "Detects fire and smoke in real-time",
        "category": "ALERTING",
        "model_class": "FireSmokeDetectionModel",
        "is_default": True
    },
    {
        "usecase_id": "intrusion_after_hours",
        "name": "Intrusion After Hours",
        "description": "Detects unauthorized access after business hours",
        "category": "ALERTING", 
        "model_class": "IntrusionDetectionModel",
        "is_default": True
    },
    {
        "usecase_id": "loitering_detection",
        "name": "Loitering Detection",
        "description": "Detects people loitering in restricted areas",
        "category": "ALERTING",
        "model_class": "LoiteringDetectionModel", 
        "is_default": True
    },
    {
        "usecase_id": "anpr",
        "name": "ANPR (License Plate Recognition)",
        "description": "Automatic Number Plate Recognition",
        "category": "ANALYTICS",
        "model_class": "ANPRModel",
        "is_default": True
    },
    {
        "usecase_id": "fall_detection",
        "name": "Fall Detection",
        "description": "Detects when a person falls",
        "category": "ALERTING",
        "model_class": "FallDetectionModel",
        "is_default": True
    }
]

class UseCaseRegistry:
    """Manages use case registration and assignment"""
    
    @staticmethod
    async def initialize_default_usecases():
        """Initialize default use cases in database"""
        from mongodb_connection import async_db
        
        for usecase in DEFAULT_USECASES:
            existing = await async_db.usecase_registry.find_one({"usecase_id": usecase["usecase_id"]})
            if not existing:
                usecase_doc = {
                    **usecase,
                    "created_at": datetime.now(),
                    "updated_at": datetime.now()
                }
                await async_db.usecase_registry.insert_one(usecase_doc)
    
    @staticmethod
    async def get_user_usecases(user_id: str) -> List[Dict]:
        """Get all use cases available to user (default + assigned)"""
        from mongodb_connection import async_db
        
        # Get default use cases
        default_cursor = async_db.usecase_registry.find({"is_default": True})
        default_usecases = await default_cursor.to_list(length=None)
        
        # Get user-specific assigned use cases
        assigned_cursor = async_db.customer_usecase_assignments.find({
            "customer_id": user_id,
            "is_active": True
        })
        
        assigned_usecase_ids = []
        async for assignment in assigned_cursor:
            assigned_usecase_ids.append(assignment["usecase_id"])
        
        # Get assigned use case details
        assigned_usecases = []
        if assigned_usecase_ids:
            assigned_cursor = async_db.usecase_registry.find({
                "usecase_id": {"$in": assigned_usecase_ids},
                "is_default": False
            })
            assigned_usecases = await assigned_cursor.to_list(length=None)
        
        # Combine and format
        all_usecases = default_usecases + assigned_usecases
        
        formatted_usecases = []
        for uc in all_usecases:
            formatted_usecases.append({
                "usecase_id": uc["usecase_id"],
                "name": uc["name"],
                "description": uc["description"],
                "category": uc["category"],
                "is_default": uc.get("is_default", False),
                "model_class": uc["model_class"]
            })
        
        return formatted_usecases
    
    @staticmethod
    async def register_custom_usecase(
        usecase_id: str,
        name: str,
        description: str,
        category: str,
        model_class: str
    ) -> str:
        """Register new custom use case"""
        from mongodb_connection import async_db
        
        # Check if usecase_id already exists
        existing = await async_db.usecase_registry.find_one({"usecase_id": usecase_id})
        if existing:
            raise HTTPException(status_code=400, detail="Use case ID already exists")
        
        usecase_doc = {
            "usecase_id": usecase_id,
            "name": name,
            "description": description,
            "category": category,
            "model_class": model_class,
            "is_default": False,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        
        result = await async_db.usecase_registry.insert_one(usecase_doc)
        return str(result.inserted_id)
    
    @staticmethod
    async def assign_usecase_to_customer(customer_id: str, usecase_id: str, assigned_by: str) -> bool:
        """Assign custom use case to customer"""
        from mongodb_connection import async_db
        
        # Check if use case exists and is not default
        usecase = await async_db.usecase_registry.find_one({
            "usecase_id": usecase_id,
            "is_default": False
        })
        if not usecase:
            raise HTTPException(status_code=404, detail="Custom use case not found")
        
        # Check if already assigned
        existing = await async_db.customer_usecase_assignments.find_one({
            "customer_id": customer_id,
            "usecase_id": usecase_id
        })
        
        if existing:
            # Update to active if inactive
            if not existing.get("is_active", False):
                await async_db.customer_usecase_assignments.update_one(
                    {"_id": existing["_id"]},
                    {"$set": {"is_active": True, "updated_at": datetime.now()}}
                )
            return True
        
        # Create new assignment
        assignment_doc = {
            "customer_id": customer_id,
            "usecase_id": usecase_id,
            "assigned_by": assigned_by,
            "assigned_at": datetime.now(),
            "is_active": True
        }
        
        await async_db.customer_usecase_assignments.insert_one(assignment_doc)
        return True
    
    @staticmethod
    async def remove_usecase_from_customer(customer_id: str, usecase_id: str) -> bool:
        """Remove use case assignment from customer"""
        from mongodb_connection import async_db
        
        result = await async_db.customer_usecase_assignments.update_one(
            {"customer_id": customer_id, "usecase_id": usecase_id},
            {"$set": {"is_active": False, "updated_at": datetime.now()}}
        )
        
        return result.modified_count > 0

# API Endpoints
@router.get("")
async def get_user_usecases_endpoint(current_user: dict = Depends(get_current_user)):
    """Get all use cases available to current user"""
    try:
        usecases = await UseCaseRegistry.get_user_usecases(str(current_user["_id"]))
        return {"success": True, "usecases": usecases}
        
    except Exception as e:
        print(f"❌ Get user use cases error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/default")
async def get_default_usecases_endpoint():
    """Get default use cases - no auth required for frontend compatibility"""
    try:
        from mongodb_connection import async_db
        
        # Try to get from database first
        cursor = async_db.usecase_registry.find({"is_default": True})
        usecases = await cursor.to_list(length=None)
        
        # If no usecases in database, return hardcoded defaults
        if not usecases:
            usecases = DEFAULT_USECASES
        
        formatted_usecases = []
        for uc in usecases:
            formatted_usecases.append({
                "usecase_id": uc["usecase_id"],
                "name": uc["name"],
                "description": uc["description"],
                "category": uc.get("category", "ALERTING"),
                "is_default": uc.get("is_default", True),
                "model_class": uc["model_class"]
            })
        
        return {"success": True, "usecases": formatted_usecases}
        
    except Exception as e:
        print(f"❌ Get default use cases error: {e}")
        # Fallback to hardcoded defaults
        return {"success": True, "usecases": DEFAULT_USECASES}

@router.post("/register")
async def register_custom_usecase_endpoint(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Register new custom use case (CRM only)"""
    try:
        data = await request.json()
        
        required_fields = ["usecase_id", "name", "description", "category", "model_class"]
        for field in required_fields:
            if not data.get(field):
                raise HTTPException(status_code=400, detail=f"{field} is required")
        
        if data["category"] not in ["ALERTING", "ANALYTICS"]:
            raise HTTPException(status_code=400, detail="Category must be ALERTING or ANALYTICS")
        
        usecase_doc_id = await UseCaseRegistry.register_custom_usecase(
            usecase_id=data["usecase_id"],
            name=data["name"],
            description=data["description"],
            category=data["category"],
            model_class=data["model_class"]
        )
        
        return {
            "success": True,
            "message": "Custom use case registered successfully",
            "usecase_doc_id": usecase_doc_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Register custom use case error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/assign")
async def assign_usecase_endpoint(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Assign custom use case to customer (CRM only)"""
    try:
        data = await request.json()
        
        if not data.get("customer_id") or not data.get("usecase_id"):
            raise HTTPException(status_code=400, detail="customer_id and usecase_id are required")
        
        success = await UseCaseRegistry.assign_usecase_to_customer(
            customer_id=data["customer_id"],
            usecase_id=data["usecase_id"],
            assigned_by=str(current_user["_id"])
        )
        
        return {
            "success": success,
            "message": "Use case assigned successfully" if success else "Assignment failed"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Assign use case error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/assign")
async def remove_usecase_endpoint(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Remove use case assignment from customer (CRM only)"""
    try:
        data = await request.json()
        
        if not data.get("customer_id") or not data.get("usecase_id"):
            raise HTTPException(status_code=400, detail="customer_id and usecase_id are required")
        
        success = await UseCaseRegistry.remove_usecase_from_customer(
            customer_id=data["customer_id"],
            usecase_id=data["usecase_id"]
        )
        
        return {
            "success": success,
            "message": "Use case removed successfully" if success else "Removal failed"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Remove use case error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/all")
async def get_all_usecases_endpoint(current_user: dict = Depends(get_current_user)):
    """Get all registered use cases (CRM only)"""
    try:
        from mongodb_connection import async_db
        
        cursor = async_db.usecase_registry.find({})
        usecases = await cursor.to_list(length=None)
        
        formatted_usecases = []
        for uc in usecases:
            formatted_usecases.append({
                "usecase_id": uc["usecase_id"],
                "name": uc["name"],
                "description": uc["description"],
                "category": uc["category"],
                "is_default": uc.get("is_default", False),
                "model_class": uc["model_class"],
                "created_at": uc.get("created_at").isoformat() if uc.get("created_at") else None
            })
        
        return {"success": True, "usecases": formatted_usecases}
        
    except Exception as e:
        print(f"❌ Get all use cases error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# CRM Router with customer management endpoints
crm_router = APIRouter(prefix="/api/crm", tags=["CRM"])

@crm_router.get("/customers")
async def get_customers(current_user: dict = Depends(get_current_user)):
    """Get all customers for CRM"""
    try:
        from mongodb_connection import async_db
        
        # Get all users (customers)
        cursor = async_db.users.find({"accountType": {"$ne": "child"}})
        customers = []
        
        async for user in cursor:
            # Get camera count for each customer
            camera_count = await async_db.cameras.count_documents({"user_id": str(user["_id"])})
            
            # Safe datetime handling
            created_at = user.get("created_at")
            if created_at and hasattr(created_at, 'isoformat'):
                created_at_str = created_at.isoformat()
            else:
                created_at_str = datetime.now().isoformat()
            
            customers.append({
                "id": str(user["_id"]),
                "email": user["email"],
                "first_name": user.get("first_name", ""),
                "last_name": user.get("last_name", ""),
                "phone": user.get("phone", ""),
                "is_active": user.get("is_active", True),
                "created_at": created_at_str,
                "camera_count": camera_count,
                "subscription_status": user.get("subscription_status", "trial")
            })
        
        return {"success": True, "customers": customers}
        
    except Exception as e:
        print(f"❌ Get customers error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@crm_router.get("/customers/{customer_id}")
async def get_customer_details(customer_id: str, current_user: dict = Depends(get_current_user)):
    """Get detailed customer information"""
    try:
        from mongodb_connection import async_db
        
        user = await async_db.users.find_one({"_id": ObjectId(customer_id)})
        if not user:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Get cameras
        cameras_cursor = async_db.cameras.find({"user_id": customer_id})
        cameras = await cameras_cursor.to_list(length=None)
        
        # Get use case assignments
        assignments_cursor = async_db.customer_usecase_assignments.find({
            "customer_id": customer_id,
            "is_active": True
        })
        assignments = await assignments_cursor.to_list(length=None)
        
        customer_details = {
            "id": str(user["_id"]),
            "email": user["email"],
            "first_name": user.get("first_name", ""),
            "last_name": user.get("last_name", ""),
            "phone": user.get("phone", ""),
            "is_active": user.get("is_active", True),
            "created_at": user.get("created_at").isoformat() if user.get("created_at") else datetime.now().isoformat(),
            "cameras": [{
                "id": str(cam["_id"]),
                "name": cam.get("name", ""),
                "location": cam.get("location", ""),
                "is_active": cam.get("is_active", True)
            } for cam in cameras],
            "usecase_assignments": [{
                "usecase_id": assignment["usecase_id"],
                "assigned_at": assignment.get("assigned_at").isoformat() if assignment.get("assigned_at") else None
            } for assignment in assignments]
        }
        
        return {"success": True, "customer": customer_details}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Get customer details error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Export aliases for main.py compatibility
usecase_router = router
usecase_service = UseCaseRegistry()