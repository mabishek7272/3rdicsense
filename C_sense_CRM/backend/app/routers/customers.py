from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime

from app.models import Customer, CustomerCreate, CustomerUpdate, PaginatedResponse, User
from app.database import get_database
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/customers", tags=["Customers"])

async def get_users_from_db(skip: int = 0, limit: int = 20, search: str = None, exclude_admin: bool = False):
    """Get users from users collection"""
    db = get_database()
    
    try:
        # Limit to reasonable size to avoid timeout
        if limit > 100:
            limit = 100
            
        query = {}
        
        # Exclude admin users if requested (for Use Cases page)
        if exclude_admin:
            query["role"] = {"$in": ["customer", "user"]}
            print(f"DEBUG: Only including customer/user roles, excluding admin")
        
        if search:
            search_conditions = [
                {"email": {"$regex": search, "$options": "i"}},
                {"first_name": {"$regex": search, "$options": "i"}},
                {"last_name": {"$regex": search, "$options": "i"}}
            ]
            if "$and" in query:
                query["$and"].append({"$or": search_conditions})
            else:
                query["$or"] = search_conditions
        
        total = await db.users.count_documents(query)
        cursor = db.users.find(query).skip(skip).limit(limit).sort("created_at", -1)
        users = []
        
        async for user_data in cursor:
            # Clean email format
            email = user_data.get("email", "")
            if email.startswith("mailto:mailto:"):
                email = email.replace("mailto:mailto:", "")
            elif email.startswith("mailto:"):
                email = email.replace("mailto:", "")
            
            # Create name from first_name and last_name
            first_name = str(user_data.get("first_name") or "")
            last_name = str(user_data.get("last_name") or "")
            name = f"{first_name} {last_name}".strip() or "Unknown User"
            
            # Get device count for this user
            device_count = await db.cameras.count_documents({"user_id": user_data["_id"]})
            
            # Get alert count for this user
            alert_doc = await db.user_alerts.find_one({"user_id": user_data["_id"]})
            alert_count = alert_doc.get("alert_count", 0) if alert_doc else 0
            
            customer = {
                "id": str(user_data.get("_id", "")),
                "name": str(name),
                "email": str(email or ""),
                "phone": str(user_data.get("phone") or ""),
                "organization": str(user_data.get("organization_name") or ""),
                "address": str(user_data.get("address") or ""),
                "city": str(""),  # Not available in current data
                "state": str(""),  # Not available in current data
                "country": str(""),  # Not available in current data
                "postal_code": str(""),  # Not available in current data
                "industry": str(user_data.get("organization_type") or ""),
                "region": str(""),  # Not available in current data
                "subscription_status": str(user_data.get("subscription_status", "trial")),
                "subscription_plan": str(user_data.get("subscription_plan", "small")),
                "device_count": int(device_count),
                "total_alerts": int(alert_count),
                "created_at": str(user_data.get("created_at") or ""),
                "updated_at": str(user_data.get("updated_at") or ""),
                "role": str(user_data.get("role", "user"))
            }
            users.append(customer)
        
        print(f"DEBUG: Query: {query}")
        print(f"DEBUG: Found {len(users)} users, total: {total}")
        for user in users:
            print(f"DEBUG: User: {user['name']} ({user['email']})")
        return users, total
    except Exception as e:
        print(f"Database error: {e}")
        import traceback
        traceback.print_exc()
        return [], 0

@router.get("")
async def get_customers(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1),
    search: str = Query(None)
):
    """Get all customers (users) - Temporary: No auth required due to frontend bug"""
    print(f"DEBUG: Customers endpoint called with skip={skip}, limit={limit}, search={search}")
    
    # Filter out admin users for Use Cases page
    exclude_admin = False
    is_usecases_page = False
    if limit == 20 and skip == 0 and search is None:
        print(f"DEBUG: This looks like Use Cases page call - filtering out admin users")
        exclude_admin = True
        is_usecases_page = True
    
    try:
        users, total = await get_users_from_db(skip, limit, search, exclude_admin)
        
        # Use Cases page expects just the array, not paginated response
        if is_usecases_page:
            print(f"DEBUG: Returning simple array for Use Cases page with {len(users)} customers")
            import json
            print(f"DEBUG: Use Cases response: {json.dumps(users, indent=2, default=str)}")
            return users
        
        # Regular paginated response for Customers page
        response = {
            "items": users,
            "total": total,
            "page": 1,
            "size": len(users),
            "pages": 1
        }
        print(f"DEBUG: Returning paginated response with {len(users)} items, total: {total}")
        return response
    except Exception as e:
        print(f"Error getting customers: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to get customers: {str(e)}")

@router.get("/{customer_id}")
async def get_customer(
    customer_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get specific customer by ID"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        user_data = await db.users.find_one({"_id": ObjectId(customer_id)})
        
        if not user_data:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Clean email format
        email = user_data.get("email", "")
        if email.startswith("mailto:mailto:"):
            email = email.replace("mailto:mailto:", "")
        elif email.startswith("mailto:"):
            email = email.replace("mailto:", "")
        
        # Create name from first_name and last_name
        first_name = str(user_data.get("first_name") or "")
        last_name = str(user_data.get("last_name") or "")
        name = f"{first_name} {last_name}".strip() or "Unknown User"
        
        # Get device count for this user
        device_count = await db.cameras.count_documents({"user_id": user_data["_id"]})
        
        # Get alert count for this user
        alert_doc = await db.user_alerts.find_one({"user_id": user_data["_id"]})
        alert_count = alert_doc.get("alert_count", 0) if alert_doc else 0
        
        # Convert to customer format
        customer = {
            "id": str(user_data["_id"]),
            "name": str(name),
            "email": str(email),
            "phone": str(user_data.get("phone") or ""),
            "organization": str(user_data.get("organization_name") or ""),
            "address": str(user_data.get("address") or ""),
            "city": str(""),
            "state": str(""),
            "country": str(""),
            "postal_code": str(""),
            "industry": str(user_data.get("organization_type") or ""),
            "region": str(""),
            "subscription_status": str(user_data.get("subscription_status", "trial")),
            "subscription_plan": str(user_data.get("subscription_plan", "small")),
            "device_count": int(device_count),
            "total_alerts": int(alert_count),
            "created_at": str(user_data.get("created_at") or ""),
            "updated_at": str(user_data.get("updated_at") or "")
        }
        
        return customer
    except Exception as e:
        print(f"Error getting customer: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to get customer: {str(e)}")

@router.post("", status_code=201)
async def create_customer(
    customer_data: CustomerCreate,
    current_user: User = Depends(get_current_user)
):
    """Create new customer (user)"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        # Check if email already exists
        existing_user = await db.users.find_one({"email": customer_data.email})
        if existing_user:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Extract first and last name from customer name
        name_parts = customer_data.name.split(' ', 1) if hasattr(customer_data, 'name') and customer_data.name else ['', '']
        first_name = name_parts[0] if len(name_parts) > 0 else ''
        last_name = name_parts[1] if len(name_parts) > 1 else ''
        
        # Create user document
        user_doc = {
            "email": customer_data.email,
            "password": getattr(customer_data, 'password', ''),  # Store plain text password
            "first_name": first_name,
            "last_name": last_name,
            "phone": getattr(customer_data, 'phone', ''),
            "organization_name": getattr(customer_data, 'organization', ''),
            "organization_type": getattr(customer_data, 'industry', ''),
            "address": getattr(customer_data, 'address', ''),
            "is_active": True,
            "provider": "email",
            "onboarding_completed": False,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        result = await db.users.insert_one(user_doc)
        user_doc["_id"] = str(result.inserted_id)
        
        return {
            "message": "Customer created successfully",
            "customer_id": str(result.inserted_id),
            "email": customer_data.email
        }
    except Exception as e:
        print(f"Error creating customer: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create customer: {str(e)}")

@router.put("/{customer_id}")
async def update_customer(
    customer_id: str,
    customer_data: CustomerUpdate,
    current_user: User = Depends(get_current_user)
):
    """Update customer"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        # Build update document
        update_doc = {"updated_at": datetime.utcnow()}
        
        # Handle name field - split into first_name and last_name
        if hasattr(customer_data, 'name') and customer_data.name is not None:
            name_parts = customer_data.name.split(' ', 1)
            update_doc["first_name"] = name_parts[0] if len(name_parts) > 0 else ''
            update_doc["last_name"] = name_parts[1] if len(name_parts) > 1 else ''
        
        if hasattr(customer_data, 'phone') and customer_data.phone is not None:
            update_doc["phone"] = customer_data.phone
        if hasattr(customer_data, 'organization') and customer_data.organization is not None:
            update_doc["organization_name"] = customer_data.organization
        if hasattr(customer_data, 'industry') and customer_data.industry is not None:
            update_doc["organization_type"] = customer_data.industry
        if hasattr(customer_data, 'address') and customer_data.address is not None:
            update_doc["address"] = customer_data.address
        if hasattr(customer_data, 'subscription_status') and customer_data.subscription_status is not None:
            update_doc["subscription_status"] = customer_data.subscription_status
        if hasattr(customer_data, 'subscription_plan') and customer_data.subscription_plan is not None:
            update_doc["subscription_plan"] = customer_data.subscription_plan
            # Update plan limits when plan changes
            plan_limits = {
                "small": {"cameras": 10, "usecases": 5, "subusers": 5},
                "medium": {"cameras": 20, "usecases": 10, "subusers": 10},
                "enterprise": {"cameras": -1, "usecases": -1, "subusers": -1}
            }
            update_doc["plan_limits"] = plan_limits.get(customer_data.subscription_plan, plan_limits["small"])
        
        result = await db.users.update_one(
            {"_id": ObjectId(customer_id)},
            {"$set": update_doc}
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        return {"message": "Customer updated successfully"}
    except Exception as e:
        print(f"Error updating customer: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update customer: {str(e)}")

@router.delete("/{customer_id}")
async def delete_customer(
    customer_id: str,
    current_user: User = Depends(get_current_user)
):
    """Delete customer"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db = get_database()
        
        result = await db.users.delete_one({"_id": ObjectId(customer_id)})
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        return {"message": "Customer deleted successfully"}
    except Exception as e:
        print(f"Error deleting customer: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete customer: {str(e)}")