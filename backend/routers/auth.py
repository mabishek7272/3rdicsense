import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Depends, status, Request
from datetime import timedelta, datetime
import bcrypt
import traceback

from schemas import UserCreate, UserLogin, Token, UserResponse
from mongodb_database import MongoDatabase
from mongodb_auth import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES, get_current_active_user
from notification_system import notification_system

router = APIRouter(prefix="/api/auth", tags=["auth"])
mongo_db = MongoDatabase()

@router.post("/signup", response_model=Token)
async def signup(user_data: UserCreate):
    print(f"🔥 SIGNUP REQUEST: {user_data.email}")
    existing_user = await mongo_db.get_user_by_email(user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    db_user = await mongo_db.create_user(
        email=user_data.email,
        password=user_data.password,
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        phone=user_data.phone
    )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": db_user["email"]}, expires_delta=access_token_expires
    )
    
    # Safe fallback for created_at
    created_at_val = db_user.get("created_at", datetime.now())
    created_at_str = created_at_val.isoformat() if hasattr(created_at_val, "isoformat") else str(created_at_val)

    user_response = {
        "id": str(db_user["_id"]),
        "email": db_user["email"],
        "first_name": db_user.get("first_name", ""),
        "last_name": db_user.get("last_name", ""),
        "phone": db_user.get("phone", ""),
        "is_active": db_user.get("is_active", True),
        "created_at": created_at_str,
        "provider": db_user.get("provider", "email"),
        "camera_count": 0,
        "onboarding_completed": bool(db_user.get("onboarding_completed", False))
    }
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_response
    }


@router.post("/login", response_model=Token)
async def login(user_credentials: UserLogin, request: Request):
    try:
        from mongodb_connection import async_db
        
        # 1. Check for subuser
        subuser = await async_db.users.find_one({"email": user_credentials.email})
        
        if subuser and subuser.get("accountType") == "child":
            if not subuser.get("hashed_password") or not bcrypt.checkpw(user_credentials.password.encode('utf-8'), subuser["hashed_password"].encode('utf-8')):
                raise HTTPException(status_code=401, detail="Incorrect password.")
            
            if not subuser.get("isActive", True):
                raise HTTPException(status_code=400, detail="Account deactivated.")
            
            access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
            access_token = create_access_token(
                data={
                    "sub": subuser["email"],
                    "user_id": str(subuser["_id"]),
                    "org_id": str(subuser.get("organizationId", "")),
                    "role": subuser.get("role", "subuser")
                }, 
                expires_delta=access_token_expires
            )
            
            profile = subuser.get("profile", {})
            camera_count = await mongo_db.get_camera_count(str(subuser["_id"]))
            
            profile_name = profile.get("name", "")
            first_name = subuser.get("first_name") or (profile_name.split(" ")[0] if profile_name else "")
            last_name = subuser.get("last_name") or (" ".join(profile_name.split(" ")[1:]) if profile_name and len(profile_name.split(" ")) > 1 else "")
            
            created_at_value = subuser.get("createdAt", datetime.now())
            created_at_str = created_at_value.isoformat() if hasattr(created_at_value, 'isoformat') else str(created_at_value)
            
            user_response = {
                "id": str(subuser["_id"]),
                "email": subuser["email"],
                "first_name": first_name,
                "last_name": last_name,
                "phone": subuser.get("phone") or profile.get("phone"),
                "is_active": subuser.get("isActive", True),
                "created_at": created_at_str,
                "provider": "email",
                "camera_count": camera_count,
                "onboarding_completed": True,
                "role": subuser.get("role", "subuser"),
                "organization_id": str(subuser.get("organizationId", ""))
            }
            
            return {
                "access_token": access_token,
                "token_type": "bearer",
                "user": user_response
            }
        
        # 2. Get main user
        user = await mongo_db.get_user_by_email(user_credentials.email)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No account found with this email address."
            )
        
        # We updated verify_password in mongodb_database.py to natively handle both bcrypt and plain text
        stored_pw = user.get("hashed_password") or user.get("password")
        if not mongo_db.verify_password(user_credentials.password, stored_pw):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect password."
            )
        
        if not user.get("is_active", user.get("isActive", True)):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Account deactivated."
            )
        
        camera_count = await mongo_db.get_camera_count(str(user["_id"]))
        
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={
                "sub": user["email"],
                "user_id": str(user["_id"]),
                "org_id": str(user.get("organization_id", "")),
                "role": user.get("role", "owner")
            }, 
            expires_delta=access_token_expires
        )
        
        # Log login
        try:
            client_ip = request.client.host if request.client else "unknown"
            user_agent = request.headers.get("user-agent", "unknown")
            await notification_system.log_user_login(
                user_id=str(user["_id"]),
                user_email=user["email"],
                ip_address=client_ip,
                user_agent=user_agent
            )
        except Exception as log_error:
            print(f"⚠️ Failed to log user login: {log_error}")
        
        # Handle demo user
        if user["email"] == "demo-gorgegroups@csense.com":
            try:
                from demo_alert_generator import start_demo_session
                import asyncio
                asyncio.create_task(start_demo_session(user["email"]))
                print(f"🚀 Demo alert session started for {user['email']}")
            except ImportError:
                print("⚠️ Demo module not found, skipping demo session start")
            except Exception as demo_error:
                print(f"⚠️ Failed to start demo session: {demo_error}")
        
        created_at_value = user.get("created_at", datetime.now())
        created_at_str = created_at_value.isoformat() if hasattr(created_at_value, 'isoformat') else str(created_at_value)
        
        user_response = {
            "id": str(user["_id"]),
            "email": user["email"],
            "first_name": user.get("first_name", ""),
            "last_name": user.get("last_name", ""),
            "phone": user.get("phone"),
            "is_active": user.get("is_active", True),
            "created_at": created_at_str,
            "provider": user.get("provider", "email"),
            "camera_count": camera_count,
            "onboarding_completed": user.get("onboarding_completed", False),
            "subscription_status": user.get("subscription_status", "trial")
        }
        
        print(f"✅ Login successful for {user['email']}")
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user_response
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Login error: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Login failed")


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(current_user: dict = Depends(get_current_active_user)):
    camera_count = await mongo_db.get_camera_count(str(current_user["_id"]))
    
    # Handle subuser profile data safely
    profile = current_user.get("profile", {})
    
    # Safe field extraction with fallbacks
    def safe_get_name_part(profile_name, part_index=0, default=""):
        if not profile_name:
            return default
        name_parts = profile_name.split(" ")
        if part_index < len(name_parts):
            return name_parts[part_index] if part_index == 0 else " ".join(name_parts[part_index:])
        return default
    
    # Extract first and last names safely
    profile_name = profile.get("name", "")
    first_name = current_user.get("first_name") or safe_get_name_part(profile_name, 0)
    last_name = current_user.get("last_name") or safe_get_name_part(profile_name, 1)
    
    # Handle created_at safely
    created_at_value = current_user.get("created_at") or current_user.get("createdAt")
    if created_at_value and hasattr(created_at_value, 'isoformat'):
        created_at_str = created_at_value.isoformat()
    elif created_at_value:
        created_at_str = str(created_at_value)
    else:
        created_at_str = datetime.now().isoformat()
    
    user_response = {
        "id": str(current_user["_id"]),
        "email": current_user["email"],
        "first_name": first_name,
        "last_name": last_name,
        "phone": current_user.get("phone") or profile.get("phone"),
        "is_active": current_user.get("is_active", current_user.get("isActive", True)),
        "created_at": created_at_str,
        "provider": current_user.get("provider", "email"),
        "onboarding_completed": current_user.get("onboarding_completed", True),
        "camera_count": camera_count,
        "organization_name": current_user.get("organization_name"),
        "organization_type": current_user.get("organization_type"),
        "address": current_user.get("address")
    }
    
    return UserResponse.model_validate(user_response)

@router.put("/me")
async def update_user_profile(request: Request, current_user: dict = Depends(get_current_active_user)):
    try:
        profile_data = await request.json()
        # Update user profile in database
        update_data = {}
        if profile_data.get("firstName") is not None:
            update_data["first_name"] = profile_data.get("firstName")
        if profile_data.get("lastName") is not None:
            update_data["last_name"] = profile_data.get("lastName")
        if profile_data.get("phone") is not None:
            update_data["phone"] = profile_data.get("phone")
        if profile_data.get("organization") is not None:
            update_data["organization_name"] = profile_data.get("organization")
        if profile_data.get("address") is not None:
            update_data["address"] = profile_data.get("address")
        
        await mongo_db.update_user_profile(str(current_user["_id"]), update_data)
        return {"message": "Profile updated successfully"}
    except Exception as e:
        print(f"Profile update error: {e}")
        raise HTTPException(status_code=500, detail="Failed to update profile")

@router.post("/logout")
async def logout(request: Request, current_user: dict = Depends(get_current_active_user)):
    """Logout endpoint that deregisters FCM token"""
    try:
        data = await request.json()
        fcm_token = data.get("fcm_token")
        
        from mongodb_connection import get_async_collections
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            return {"success": True, "message": "Logged out"}
        
        # If FCM token provided, deregister it
        if fcm_token:
            user_id = str(current_user["_id"])
            
            result = await async_db.fcm_tokens.delete_one({
                "user_id": user_id,
                "fcm_token": fcm_token
            })
            
            return {
                "success": True,
                "message": "Logged out and FCM token deregistered",
                "tokens_removed": result.deleted_count
            }
        
        return {"success": True, "message": "Logged out successfully"}
        
    except Exception as e:
        print(f"❌ Logout error: {e}")
        return {"success": True, "message": "Logged out"}

@router.post("/refresh", response_model=Token)
async def refresh_token(current_user: dict = Depends(get_current_active_user)):
    """Refresh access token for authenticated user"""
    camera_count = await mongo_db.get_camera_count(str(current_user["_id"]))
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": current_user["email"]}, expires_delta=access_token_expires
    )
    
    # Safe field access for refresh token
    created_at_value = current_user.get("created_at")
    created_at_str = created_at_value.isoformat() if created_at_value and hasattr(created_at_value, 'isoformat') else datetime.now().isoformat()
    
    user_response = {
        "id": str(current_user["_id"]),
        "email": current_user["email"],
        "first_name": current_user.get("first_name", ""),
        "last_name": current_user.get("last_name", ""),
        "phone": current_user.get("phone"),
        "is_active": current_user.get("is_active", True),
        "created_at": created_at_str,
        "provider": current_user.get("provider", "email"),
        "camera_count": camera_count,
        "onboarding_completed": current_user.get("onboarding_completed", False)
    }
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_response
    }

# Missing endpoints that frontend is calling