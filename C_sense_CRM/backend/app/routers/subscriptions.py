from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime, timedelta

from app.database import get_database
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/subscriptions", tags=["Subscriptions"])

@router.get("")
async def get_subscriptions(current_user = Depends(get_current_user)):
    """Get all subscriptions - Admin only"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        users = await db.users.find({}).to_list(None)
        
        subscriptions = []
        for user in users:
            subscriptions.append({
                "id": str(user["_id"]),
                "customer_name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
                "email": user.get("email", ""),
                "plan": user.get("subscription_plan", "small"),
                "status": user.get("subscription_status", "trial"),
                "trial_end": user.get("trial_end_date", ""),
                "limits": user.get("plan_limits", {})
            })
        
        return {"items": subscriptions, "total": len(subscriptions)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get subscriptions: {str(e)}")

@router.put("/{customer_id}/plan")
async def update_customer_plan(
    customer_id: str,
    plan_data: dict,
    current_user = Depends(get_current_user)
):
    """Update customer subscription plan - Admin only"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        plan_limits = {
            "small": {"cameras": 10, "usecases": 5, "subusers": 5},
            "medium": {"cameras": 20, "usecases": 10, "subusers": 10},
            "enterprise": {"cameras": -1, "usecases": -1, "subusers": -1}
        }
        
        plan = plan_data.get("plan", "small")
        status = plan_data.get("status", "active")
        
        update_doc = {
            "subscription_plan": plan,
            "subscription_status": status,
            "plan_limits": plan_limits.get(plan, plan_limits["small"]),
            "updated_at": datetime.now()
        }
        
        result = await db.users.update_one(
            {"_id": ObjectId(customer_id)},
            {"$set": update_doc}
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        return {"message": "Subscription updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update subscription: {str(e)}")

@router.post("/{customer_id}/suspend")
async def suspend_subscription(
    customer_id: str,
    current_user = Depends(get_current_user)
):
    """Suspend customer subscription - Admin only"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        # Update in both CRM and main database
        result = await db.users.update_one(
            {"_id": ObjectId(customer_id)},
            {"$set": {"subscription_status": "suspended", "updated_at": datetime.now()}}
        )
        
        # Also update main database if different
        try:
            import os
            import pymongo
            main_db_url = os.getenv('MAIN_MONGO_URL', 'mongodb://localhost:27017/csense_production_db')
            main_db_name = os.getenv('MAIN_DATABASE_NAME', 'csense_production_db')
            
            main_client = pymongo.MongoClient(main_db_url)
            main_db = main_client[main_db_name]
            
            # Find user by email in main database
            user = await db.users.find_one({"_id": ObjectId(customer_id)})
            if user and user.get("email"):
                main_db.users.update_one(
                    {"email": user["email"]},
                    {"$set": {"subscription_status": "suspended", "updated_at": datetime.now()}}
                )
            
            main_client.close()
        except Exception as main_db_error:
            print(f"⚠️ Main database update failed: {main_db_error}")
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        return {"message": "Subscription suspended successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to suspend subscription: {str(e)}")

@router.post("/{customer_id}/resume")
async def resume_subscription(
    customer_id: str,
    current_user = Depends(get_current_user)
):
    """Resume customer subscription - Admin only"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        # Update in both CRM and main database
        result = await db.users.update_one(
            {"_id": ObjectId(customer_id)},
            {"$set": {"subscription_status": "active", "updated_at": datetime.now()}}
        )
        
        # Also update main database if different
        try:
            import os
            import pymongo
            main_db_url = os.getenv('MAIN_MONGO_URL', 'mongodb://localhost:27017/csense_production_db')
            main_db_name = os.getenv('MAIN_DATABASE_NAME', 'csense_production_db')
            
            main_client = pymongo.MongoClient(main_db_url)
            main_db = main_client[main_db_name]
            
            # Find user by email in main database
            user = await db.users.find_one({"_id": ObjectId(customer_id)})
            if user and user.get("email"):
                main_db.users.update_one(
                    {"email": user["email"]},
                    {"$set": {"subscription_status": "active", "updated_at": datetime.now()}}
                )
            
            main_client.close()
        except Exception as main_db_error:
            print(f"⚠️ Main database update failed: {main_db_error}")
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        return {"message": "Subscription resumed successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resume subscription: {str(e)}")

@router.get("/usage/{customer_id}")
async def get_customer_usage(
    customer_id: str,
    current_user = Depends(get_current_user)
):
    """Get customer resource usage - Admin only"""
    if current_user.email != "admin@csense.ai":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        # Get customer
        customer = await db.users.find_one({"_id": ObjectId(customer_id)})
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Get usage stats
        camera_count = await db.cameras.count_documents({"user_id": ObjectId(customer_id)})
        
        # Get plan limits
        plan_limits = customer.get("plan_limits", {"cameras": 10, "usecases": 5, "subusers": 5})
        
        return {
            "customer_id": customer_id,
            "usage": {
                "cameras": camera_count,
                "active_detections": 0,
                "subusers": 0
            },
            "limits": plan_limits,
            "plan": customer.get("subscription_plan", "small"),
            "status": customer.get("subscription_status", "trial")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get usage: {str(e)}")
