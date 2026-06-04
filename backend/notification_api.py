"""
API endpoints for unified notification system
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Depends
from pydantic import BaseModel

from unified_notification_manager import notification_manager
from web_push_notification_service import web_push_service

# Import auth dependency
try:
    from main import get_current_active_user
except ImportError:
    # Fallback for circular import
    def get_current_active_user():
        pass

logger = logging.getLogger(__name__)

# Create router
notification_router = APIRouter(prefix="/api/notifications", tags=["notifications"])

# Pydantic models
class FCMTokenRequest(BaseModel):
    fcm_token: str
    platform: str = "android"  # or "ios"

class WebSubscriptionRequest(BaseModel):
    subscription: Dict

class TestNotificationRequest(BaseModel):
    title: str
    body: str
    user_ids: List[int] = []

class SecurityAlertRequest(BaseModel):
    camera_id: str
    detection_type: str
    confidence: float
    camera_name: Optional[str] = None
    user_ids: List[int] = []

# WebSocket endpoint
@notification_router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: int):
    """WebSocket endpoint for real-time notifications"""
    await notification_manager.connect_websocket(websocket, user_id)
    
    try:
        while True:
            # Keep connection alive and listen for any messages
            data = await websocket.receive_text()
            logger.info(f"Received WebSocket message from user {user_id}: {data}")
            
            # Echo back for testing
            await websocket.send_text(json.dumps({
                "type": "echo",
                "message": f"Server received: {data}",
                "timestamp": datetime.now().isoformat()
            }))
            
    except WebSocketDisconnect:
        await notification_manager.disconnect_websocket(websocket, user_id)
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
        await notification_manager.disconnect_websocket(websocket, user_id)

# FCM Token Registration
@notification_router.post("/fcm/register")
async def register_fcm_token(request: FCMTokenRequest, current_user: dict = Depends(get_current_active_user)):
    """Register FCM token for push notifications"""
    try:
        from mongodb_connection import get_async_collections
        from datetime import datetime
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            raise HTTPException(status_code=500, detail="Database not initialized")
        
        user_id = str(current_user["_id"])
        now = datetime.now()
        expires_at = now + timedelta(days=60)  # 60-day expiration
        
        await async_db.fcm_tokens.update_one(
            {"user_id": user_id, "fcm_token": request.fcm_token},
            {
                "$set": {
                    "user_id": user_id,
                    "fcm_token": request.fcm_token,
                    "platform": request.platform,
                    "expires_at": expires_at,  # TTL field for MongoDB automatic cleanup
                    "last_used": now,
                    "last_activity": now,  # Required by get_active_tokens function
                    "registered_at": now,
                    "is_active": True,
                    "browser": "Unknown",
                    "device_name": "Unknown Device",
                    "os": "Unknown"
                }
            },
            upsert=True
        )
        
        return {"message": "FCM token registered successfully", "success": True}
            
    except Exception as e:
        logger.error(f"Error registering FCM token: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Web Push Subscription Registration
@notification_router.post("/webpush/register")
async def register_web_subscription(request: WebSubscriptionRequest, user_id: int):
    """Register web push subscription for browser notifications"""
    try:
        success = await notification_manager.register_web_subscription(
            user_id, 
            request.subscription
        )
        
        if success:
            return {"message": "Web push subscription registered successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to register web push subscription")
            
    except Exception as e:
        logger.error(f"Error registering web push subscription: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Get VAPID Public Key
@notification_router.get("/webpush/vapid-public-key")
async def get_vapid_public_key():
    """Get VAPID public key for web push subscription"""
    if not web_push_service.enabled:
        raise HTTPException(status_code=503, detail="Web Push not configured")
    
    return {"vapid_public_key": web_push_service.vapid_public_key}

# Store FCM tokens in memory for testing
test_fcm_tokens = {}

# Simple FCM Test - Send to main user and all subusers
@notification_router.post("/fcm/test")
async def send_fcm_test(current_user: dict = Depends(get_current_active_user)):
    """Send test notification to main user and all their subusers"""
    try:
        from fcm_notification_service import fcm_service
        from mongodb_connection import get_async_collections
        from bson import ObjectId
        
        user_id = str(current_user["_id"])
        total_sent = 0
        
        # Test alert data
        test_alert = {
            "alert_id": f"test_{int(datetime.now().timestamp())}",
            "type": "test_alert",
            "message": "This is a test alert from C.SENSE system",
            "camera_name": "Test Camera",
            "location": "Test Location",
            "confidence": 95.0,
            "priority": "medium",
            "timestamp": datetime.now().isoformat() + 'Z'
        }
        
        # 1. Send to main user
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            raise HTTPException(status_code=500, detail="Database not initialized")
        main_tokens_cursor = async_db.fcm_tokens.find({"user_id": user_id, "is_active": True})
        main_tokens = []
        async for token_doc in main_tokens_cursor:
            main_tokens.append(token_doc["fcm_token"])
        
        if main_tokens:
            result = await fcm_service.send_alert_notification(main_tokens, test_alert, user_id)
            total_sent += result.get("success_count", 0)
            print(f"✅ Test alert sent to main user: {current_user['email']}")
        
        # 2. Send to all subusers - check both parentUserId and organizationId
        subusers_cursor = async_db.users.find({
            "$or": [
                {"parentUserId": user_id},
                {"organizationId": user_id}
            ],
            "accountType": "child",
            "isActive": True
        })
        
        subuser_count = 0
        async for subuser in subusers_cursor:
            subuser_id = str(subuser["_id"])
            
            # Get subuser's FCM tokens
            subuser_tokens_cursor = async_db.fcm_tokens.find({"user_id": subuser_id, "is_active": True})
            subuser_tokens = []
            async for token_doc in subuser_tokens_cursor:
                subuser_tokens.append(token_doc["fcm_token"])
            
            if subuser_tokens:
                result = await fcm_service.send_alert_notification(subuser_tokens, test_alert, subuser_id)
                total_sent += result.get("success_count", 0)
                subuser_count += 1
                print(f"✅ Test alert sent to subuser: {subuser['email']}")
            else:
                print(f"⚠️ No FCM tokens for subuser: {subuser['email']}")
        
        # 3. Also check user_permissions collection for additional subusers
        permissions_cursor = async_db.user_permissions.find({"organizationId": user_id})
        async for perm_doc in permissions_cursor:
            subuser_id = perm_doc["userId"]
            subuser = await async_db.users.find_one({"_id": ObjectId(subuser_id), "isActive": True})
            
            if subuser:
                # Get subuser's FCM tokens
                subuser_tokens_cursor = async_db.fcm_tokens.find({"user_id": subuser_id, "is_active": True})
                subuser_tokens = []
                async for token_doc in subuser_tokens_cursor:
                    subuser_tokens.append(token_doc["fcm_token"])
                
                if subuser_tokens:
                    result = await fcm_service.send_alert_notification(subuser_tokens, test_alert, subuser_id)
                    total_sent += result.get("success_count", 0)
                    subuser_count += 1
                    print(f"✅ Test alert sent to permission-based subuser: {subuser['email']}")
                else:
                    print(f"⚠️ No FCM tokens for permission-based subuser: {subuser['email']}")
        
        return {
            "message": "Test alert sent to all users",
            "success": True,
            "main_user_tokens": len(main_tokens),
            "subusers_notified": subuser_count,
            "total_notifications_sent": total_sent,
            "debug_info": {
                "main_user_id": user_id,
                "main_user_email": current_user["email"]
            }
        }
        
    except Exception as e:
        logger.error(f"FCM test error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Test Notification - Send to main user and all subusers
@notification_router.post("/test")
async def send_test_notification(request: TestNotificationRequest, current_user: dict = Depends(get_current_active_user)):
    """Send test notification to main user and all their subusers"""
    try:
        from mongodb_connection import get_async_collections
        from bson import ObjectId
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            raise HTTPException(status_code=500, detail="Database not initialized")
        
        user_id = str(current_user["_id"])
        
        # Import the alert distribution function from main
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from main import send_real_time_alert
        
        notification_data = {
            "alert_id": f"test_{int(datetime.now().timestamp())}",
            "type": "test_notification",
            "message": request.body,
            "camera_name": "Test System",
            "location": "System Test",
            "confidence": 100.0,
            "priority": "medium",
            "timestamp": datetime.now().isoformat() + 'Z'
        }
        
        notifications_sent = 0
        
        # 1. Send to main user
        await send_real_time_alert(current_user["email"], notification_data)
        notifications_sent += 1
        print(f"✅ Test notification sent to main user: {current_user['email']}")
        
        # 2. Send to all subusers - check both parentUserId and organizationId
        subusers_cursor = async_db.users.find({
            "$or": [
                {"parentUserId": user_id},
                {"organizationId": user_id}
            ],
            "accountType": "child",
            "isActive": True
        })
        
        subuser_count = 0
        async for subuser in subusers_cursor:
            await send_real_time_alert(subuser["email"], notification_data)
            subuser_count += 1
            notifications_sent += 1
            print(f"✅ Test notification sent to subuser: {subuser['email']}")
        
        # 3. Also check user_permissions collection for additional subusers
        permissions_cursor = async_db.user_permissions.find({"organizationId": user_id})
        async for perm_doc in permissions_cursor:
            subuser_id = perm_doc["userId"]
            subuser = await async_db.users.find_one({"_id": ObjectId(subuser_id), "isActive": True})
            
            if subuser:
                await send_real_time_alert(subuser["email"], notification_data)
                subuser_count += 1
                notifications_sent += 1
                print(f"✅ Test notification sent to permission-based subuser: {subuser['email']}")
        
        return {
            "message": "Test notification sent to all users",
            "main_user": current_user["email"],
            "subusers_count": subuser_count,
            "total_notifications": notifications_sent,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Error sending test notification: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Security Alert
@notification_router.post("/alert/security")
async def send_security_alert(request: SecurityAlertRequest):
    """Send security alert notification"""
    try:
        result = await notification_manager.send_security_alert(
            user_ids=request.user_ids,
            camera_id=request.camera_id,
            detection_type=request.detection_type,
            confidence=request.confidence,
            camera_name=request.camera_name
        )
        
        return {
            "message": "Security alert sent",
            "results": result
        }
        
    except Exception as e:
        logger.error(f"Error sending security alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Get notification history
@notification_router.get("/history")
async def get_notification_history(user_id: int, limit: int = 50):
    """Get notification history for a user"""
    try:
        import sqlite3
        from notification_config import DATABASE_PATH
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT alert_data, sent_websocket, sent_fcm, sent_web_push, created_at
            FROM alert_history 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT ?
        """, (user_id, limit))
        
        history = []
        for row in cursor.fetchall():
            alert_data = json.loads(row[0])
            history.append({
                "alert_data": alert_data,
                "delivery_status": {
                    "websocket": bool(row[1]),
                    "fcm": bool(row[2]),
                    "web_push": bool(row[3])
                },
                "created_at": row[4]
            })
        
        conn.close()
        
        return {
            "history": history,
            "count": len(history)
        }
        
    except Exception as e:
        logger.error(f"Error getting notification history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# FCM Token Deregistration (Logout)
@notification_router.delete("/fcm/deregister")
async def deregister_fcm_token(fcm_token: str, current_user: dict = Depends(get_current_active_user)):
    """Deregister FCM token on logout"""
    try:
        from mongodb_connection import get_async_collections
        
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            raise HTTPException(status_code=500, detail="Database not initialized")
        
        user_id = str(current_user["_id"])
        
        # Delete the specific token
        result = await async_db.fcm_tokens.delete_one({
            "user_id": user_id,
            "fcm_token": fcm_token
        })
        
        return {
            "message": "FCM token deregistered successfully",
            "success": True,
            "deleted_count": result.deleted_count
        }
        
    except Exception as e:
        logger.error(f"Error deregistering FCM token: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Get active WebSocket connections (admin endpoint)
@notification_router.get("/admin/websockets")
async def get_active_websockets():
    """Get active WebSocket connections (admin only)"""
    connections = {}
    for user_id, websockets in notification_manager.active_websockets.items():
        connections[user_id] = len(websockets)
    
    return {
        "active_connections": connections,
        "total_users": len(connections),
        "total_connections": sum(connections.values())
    }