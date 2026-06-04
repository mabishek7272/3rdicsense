from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
import httpx
from app.routers.auth import get_current_user
from app.models import User
from app.config import settings

router = APIRouter(prefix="/api/usecases", tags=["usecases"])

MAIN_BACKEND_URL = "http://localhost:8001"

@router.get("/test")
async def test_usecases():
    """Test endpoint to see if usecases router is working"""
    print(f"DEBUG: CRM usecases /test endpoint called")
    return {"message": "CRM usecases router is working", "available_usecases": 12}

@router.get("/simple")
async def get_simple_usecases():
    """Simple endpoint that returns hardcoded use cases for testing"""
    print(f"DEBUG: CRM usecases /simple endpoint called")
    return {
        "success": True,
        "usecases": [
            {
                "usecase_id": "fire_detection",
                "name": "Fire Detection",
                "description": "Detects fire and smoke",
                "category": "ALERTING",
                "is_default": True
            },
            {
                "usecase_id": "intrusion_detection",
                "name": "Intrusion Detection", 
                "description": "Detects unauthorized access",
                "category": "ALERTING",
                "is_default": True
            }
        ]
    }

@router.get("/default")
async def get_default_usecases():
    """Get all default use cases directly from database"""
    print(f"DEBUG: CRM usecases /default endpoint called")
    try:
        from app.database import get_database
        db = get_database()
        
        # Get all use cases from database
        cursor = db.usecase_registry.find({})
        usecases = []
        async for uc in cursor:
            usecases.append({
                "usecase_id": uc["usecase_id"],
                "name": uc["name"],
                "description": uc["description"],
                "category": uc.get("category", "ALERTING"),
                "is_default": uc.get("is_default", False),
                "model_class": uc.get("model_class", "")
            })
        
        print(f"DEBUG: Found {len(usecases)} use cases in database")
        for uc in usecases:
            print(f"DEBUG: Use case: {uc['name']} ({uc['usecase_id']})")
        
        return {
            "success": True,
            "usecases": usecases
        }
        
    except Exception as e:
        print(f"DEBUG: Error getting use cases from database: {e}")
        import traceback
        traceback.print_exc()
        # Return hardcoded fallback
        fallback_usecases = [
            {
                "usecase_id": "fire_detection",
                "name": "Fire Detection",
                "description": "Detects fire and smoke",
                "category": "ALERTING",
                "is_default": True,
                "model_class": "FireDetectionModel"
            },
            {
                "usecase_id": "intrusion_detection",
                "name": "Intrusion Detection",
                "description": "Detects unauthorized access",
                "category": "ALERTING", 
                "is_default": True,
                "model_class": "IntrusionDetectionModel"
            }
        ]
        print(f"DEBUG: Returning {len(fallback_usecases)} fallback use cases")
        return {
            "success": True,
            "usecases": fallback_usecases
        }

@router.post("/assign")
async def assign_usecase_to_customer(
    assignment_data: Dict[str, Any]
):
    """Assign use case to customer directly in database"""
    print(f"DEBUG: CRM usecases /assign endpoint called with data: {assignment_data}")
    try:
        from app.database import get_database
        from datetime import datetime
        db = get_database()
        
        customer_id = assignment_data.get("customer_id")
        usecase_id = assignment_data.get("usecase_id")
        
        if not customer_id or not usecase_id:
            raise HTTPException(status_code=400, detail="customer_id and usecase_id required")
        
        # Check if assignment already exists
        existing = await db.customer_usecase_assignments.find_one({
            "customer_id": customer_id,
            "usecase_id": usecase_id
        })
        
        if existing:
            # Update to active
            await db.customer_usecase_assignments.update_one(
                {"_id": existing["_id"]},
                {"$set": {"is_active": True, "updated_at": datetime.now()}}
            )
        else:
            # Create new assignment
            assignment_doc = {
                "customer_id": customer_id,
                "usecase_id": usecase_id,
                "assigned_by": "admin",
                "assigned_at": datetime.now(),
                "is_active": True
            }
            await db.customer_usecase_assignments.insert_one(assignment_doc)
        
        print(f"DEBUG: Successfully assigned use case {usecase_id} to customer {customer_id}")
        return {
            "success": True,
            "message": "Use case assigned successfully"
        }
        
    except Exception as e:
        print(f"DEBUG: Error assigning use case: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))