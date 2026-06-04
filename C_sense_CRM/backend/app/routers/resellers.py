from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime

from app.database import get_database
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/resellers", tags=["Resellers"])

@router.post("")
async def create_reseller(request_data: dict, current_user = Depends(get_current_user)):
    """Create new reseller - Admin only"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        # Check if email already exists
        existing = await db.resellers.find_one({"email": request_data.get("email")})
        if existing:
            raise HTTPException(status_code=400, detail="Email already exists")
        
        reseller_doc = {
            "name": request_data.get("name"),
            "email": request_data.get("email"),
            "password": request_data.get("password", "reseller123"),
            "assigned_customers": [],
            "created_at": datetime.now(),
            "is_active": True
        }
        
        result = await db.resellers.insert_one(reseller_doc)
        
        return {
            "success": True,
            "message": "Reseller created successfully",
            "reseller_id": str(result.inserted_id)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("")
async def get_resellers(current_user = Depends(get_current_user)):
    """Get all resellers - Admin only"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        cursor = db.resellers.find({})
        resellers = []
        
        async for reseller in cursor:
            resellers.append({
                "id": str(reseller["_id"]),
                "name": reseller.get("name"),
                "email": reseller.get("email"),
                "assigned_customers": reseller.get("assigned_customers", []),
                "customer_count": len(reseller.get("assigned_customers", [])),
                "created_at": reseller.get("created_at").isoformat() if reseller.get("created_at") else None,
                "is_active": reseller.get("is_active", True)
            })
        
        return {"resellers": resellers}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{reseller_id}/customers")
async def get_reseller_customers(reseller_id: str, current_user = Depends(get_current_user)):
    """Get customers assigned to reseller"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        # Get reseller
        reseller = await db.resellers.find_one({"_id": ObjectId(reseller_id)})
        if not reseller:
            raise HTTPException(status_code=404, detail="Reseller not found")
        
        # Get assigned customers
        assigned_customer_ids = reseller.get("assigned_customers", [])
        customers = []
        
        if assigned_customer_ids:
            customer_obj_ids = [ObjectId(cid) for cid in assigned_customer_ids if ObjectId.is_valid(cid)]
            cursor = db.users.find({"_id": {"$in": customer_obj_ids}})
            
            async for user in cursor:
                # Get device count
                device_count = await db.cameras.count_documents({"user_id": user["_id"]})
                
                customers.append({
                    "id": str(user["_id"]),
                    "name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
                    "email": user.get("email", ""),
                    "organization": user.get("organization_name", ""),
                    "subscription_status": user.get("subscription_status", "trial"),
                    "device_count": device_count,
                    "created_at": user.get("created_at").isoformat() if user.get("created_at") else None
                })
        
        return {
            "reseller": {
                "id": str(reseller["_id"]),
                "name": reseller.get("name"),
                "email": reseller.get("email")
            },
            "customers": customers
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/customers/{customer_id}/assign")
async def assign_customer_to_reseller(customer_id: str, request_data: dict, current_user = Depends(get_current_user)):
    """Assign customer to reseller"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        reseller_id = request_data.get("reseller_id")
        
        if not reseller_id:
            raise HTTPException(status_code=400, detail="reseller_id required")
        
        # Verify customer exists
        customer = await db.users.find_one({"_id": ObjectId(customer_id)})
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Verify reseller exists
        reseller = await db.resellers.find_one({"_id": ObjectId(reseller_id)})
        if not reseller:
            raise HTTPException(status_code=404, detail="Reseller not found")
        
        # Update customer with reseller_id
        await db.users.update_one(
            {"_id": ObjectId(customer_id)},
            {"$set": {"reseller_id": reseller_id}}
        )
        
        # Add customer to reseller's assigned list
        await db.resellers.update_one(
            {"_id": ObjectId(reseller_id)},
            {"$addToSet": {"assigned_customers": customer_id}}
        )
        
        return {
            "success": True,
            "message": "Customer assigned to reseller successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))