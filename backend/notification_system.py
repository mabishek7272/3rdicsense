from datetime import datetime
from typing import Dict, Any, Optional
# Import will be done dynamically
from bson import ObjectId
import asyncio

class NotificationSystem:
    """Centralized notification system for camera health and user activities"""
    
    def __init__(self):
        self.notification_types = {
            "camera_offline": {"priority": "high", "category": "camera_health"},
            "camera_online": {"priority": "info", "category": "camera_health"},
            "camera_error": {"priority": "critical", "category": "camera_health"},
            "user_login": {"priority": "info", "category": "user_activity"},
            "user_logout": {"priority": "info", "category": "user_activity"},
            "detection_started": {"priority": "info", "category": "detection"},
            "detection_stopped": {"priority": "info", "category": "detection"},
            "detection_error": {"priority": "high", "category": "detection"}
        }
    
    async def create_notification(self, user_id: str, notification_type: str, 
                                title: str, message: str, metadata: Dict = None):
        """Create a new notification"""
        try:
            notification_config = self.notification_types.get(notification_type, {
                "priority": "info", 
                "category": "general"
            })
            
            notification_doc = {
                "user_id": user_id,
                "type": notification_type,
                "title": title,
                "message": message,
                "priority": notification_config["priority"],
                "category": notification_config["category"],
                "read": False,
                "timestamp": datetime.utcnow(),
                "metadata": metadata or {}
            }
            
            from mongodb_connection import get_async_collections
            collections = get_async_collections()
            async_notifications = collections.get('async_notifications')
            
            if async_notifications is None:
                print("⚠️ Notifications collection not initialized")
                return None
            result = await async_notifications.insert_one(notification_doc)
            print(f"✅ Notification created: {notification_type} for user {user_id}")
            return str(result.inserted_id)
            
        except Exception as e:
            print(f"❌ Failed to create notification: {e}")
            return None
    
    async def log_camera_status(self, camera_id: str, camera_name: str, 
                              status: str, message: str, user_id: str):
        """Log camera status changes"""
        try:
            if status == "offline":
                await self.create_notification(
                    user_id=user_id,
                    notification_type="camera_offline",
                    title="Camera Offline",
                    message=f"Camera '{camera_name}' is offline: {message}",
                    metadata={
                        "camera_id": camera_id,
                        "camera_name": camera_name,
                        "status": status
                    }
                )
            elif status == "online":
                await self.create_notification(
                    user_id=user_id,
                    notification_type="camera_online",
                    title="Camera Online",
                    message=f"Camera '{camera_name}' is back online: {message}",
                    metadata={
                        "camera_id": camera_id,
                        "camera_name": camera_name,
                        "status": status
                    }
                )
            elif status == "error":
                await self.create_notification(
                    user_id=user_id,
                    notification_type="camera_error",
                    title="Camera Error",
                    message=f"Camera '{camera_name}' error: {message}",
                    metadata={
                        "camera_id": camera_id,
                        "camera_name": camera_name,
                        "status": status,
                        "error_message": message
                    }
                )
                
        except Exception as e:
            print(f"❌ Failed to log camera status: {e}")
    
    async def log_user_login(self, user_id: str, user_email: str, 
                           ip_address: str = None, user_agent: str = None):
        """Log user login activity"""
        try:
            # Create login log entry
            login_log = {
                "user_id": user_id,
                "user_email": user_email,
                "action": "login",
                "timestamp": datetime.utcnow(),
                "ip_address": ip_address,
                "user_agent": user_agent,
                "success": True
            }
            
            from mongodb_connection import get_async_collections
            collections = get_async_collections()
            async_user_login_logs = collections.get('async_user_login_logs')
            
            if async_user_login_logs is None:
                print("⚠️ User login logs collection not initialized")
                return
            await async_user_login_logs.insert_one(login_log)
            
            # Create notification
            await self.create_notification(
                user_id=user_id,
                notification_type="user_login",
                title="User Login",
                message=f"User {user_email} logged in successfully",
                metadata={
                    "user_email": user_email,
                    "ip_address": ip_address,
                    "login_time": datetime.utcnow().isoformat()
                }
            )
            
            print(f"✅ User login logged: {user_email}")
            
        except Exception as e:
            print(f"❌ Failed to log user login: {e}")
    
    async def log_user_logout(self, user_id: str, user_email: str):
        """Log user logout activity"""
        try:
            # Create logout log entry
            logout_log = {
                "user_id": user_id,
                "user_email": user_email,
                "action": "logout",
                "timestamp": datetime.utcnow(),
                "success": True
            }
            
            from mongodb_connection import get_async_collections
            collections = get_async_collections()
            async_user_login_logs = collections.get('async_user_login_logs')
            
            if async_user_login_logs is None:
                print("⚠️ User login logs collection not initialized")
                return
            await async_user_login_logs.insert_one(logout_log)
            
            # Create notification
            await self.create_notification(
                user_id=user_id,
                notification_type="user_logout",
                title="User Logout",
                message=f"User {user_email} logged out",
                metadata={
                    "user_email": user_email,
                    "logout_time": datetime.utcnow().isoformat()
                }
            )
            
            print(f"✅ User logout logged: {user_email}")
            
        except Exception as e:
            print(f"❌ Failed to log user logout: {e}")
    
    async def get_user_notifications(self, user_id: str, limit: int = 50, 
                                   category: str = None, unread_only: bool = False):
        """Get notifications for a user"""
        try:
            query = {"user_id": user_id}
            
            if category:
                query["category"] = category
            
            if unread_only:
                query["read"] = False
            
            from mongodb_connection import get_async_collections
            collections = get_async_collections()
            async_notifications = collections.get('async_notifications')
            
            if async_notifications is None:
                print("⚠️ Notifications collection not initialized")
                return []
            cursor = async_notifications.find(query).sort("timestamp", -1).limit(limit)
            notifications = await cursor.to_list(length=limit)
            
            # Convert ObjectId to string for JSON serialization
            for notification in notifications:
                notification["_id"] = str(notification["_id"])
                if isinstance(notification.get("timestamp"), datetime):
                    notification["timestamp"] = notification["timestamp"].isoformat()
            
            return notifications
            
        except Exception as e:
            print(f"❌ Failed to get notifications: {e}")
            return []
    
    async def get_user_login_logs(self, user_id: str = None, limit: int = 100):
        """Get user login logs (for admin view)"""
        try:
            query = {}
            if user_id:
                query["user_id"] = user_id
            
            from mongodb_connection import get_async_collections
            collections = get_async_collections()
            async_user_login_logs = collections.get('async_user_login_logs')
            
            if async_user_login_logs is None:
                print("⚠️ User login logs collection not initialized")
                return []
            cursor = async_user_login_logs.find(query).sort("timestamp", -1).limit(limit)
            logs = await cursor.to_list(length=limit)
            
            # Convert ObjectId to string for JSON serialization
            for log in logs:
                log["_id"] = str(log["_id"])
                if isinstance(log.get("timestamp"), datetime):
                    log["timestamp"] = log["timestamp"].isoformat()
            
            return logs
            
        except Exception as e:
            print(f"❌ Failed to get login logs: {e}")
            return []
    
    async def mark_notification_read(self, notification_id: str, user_id: str):
        """Mark a notification as read"""
        try:
            from mongodb_connection import get_async_collections
            collections = get_async_collections()
            async_notifications = collections.get('async_notifications')
            
            if async_notifications is None:
                print("⚠️ Notifications collection not initialized")
                return False
            result = await async_notifications.update_one(
                {"_id": ObjectId(notification_id), "user_id": user_id},
                {"$set": {"read": True, "read_at": datetime.utcnow()}}
            )
            
            if result.modified_count > 0:
                print(f"✅ Notification marked as read: {notification_id}")
                return True
            else:
                print(f"⚠️ Notification not found or already read: {notification_id}")
                return False
                
        except Exception as e:
            print(f"❌ Failed to mark notification as read: {e}")
            return False
    
    async def get_notification_stats(self, user_id: str):
        """Get notification statistics for a user"""
        try:
            from mongodb_connection import get_async_collections
            collections = get_async_collections()
            async_notifications = collections.get('async_notifications')
            
            if async_notifications is None:
                print("⚠️ Notifications collection not initialized")
                return {"total": 0, "unread": 0, "by_category": {}}
            total_count = await async_notifications.count_documents({"user_id": user_id})
            unread_count = await async_notifications.count_documents({"user_id": user_id, "read": False})
            
            # Count by category
            pipeline = [
                {"$match": {"user_id": user_id}},
                {"$group": {"_id": "$category", "count": {"$sum": 1}}}
            ]
            
            category_counts = {}
            async for result in async_notifications.aggregate(pipeline):
                category_counts[result["_id"]] = result["count"]
            
            return {
                "total": total_count,
                "unread": unread_count,
                "by_category": category_counts
            }
            
        except Exception as e:
            print(f"❌ Failed to get notification stats: {e}")
            return {"total": 0, "unread": 0, "by_category": {}}

    async def send_alert_notification(self, user_email: str, alert_data: dict):
        """Send real-time alert notification via WebSocket"""
        try:
            # Import here to avoid circular imports
            from main import send_real_time_alert
            
            # Send WebSocket notification
            await send_real_time_alert(user_email, alert_data)
            print(f"✅ Alert notification sent to {user_email}")
            
        except Exception as e:
            print(f"❌ Failed to send alert notification: {e}")

# Global notification system instance
notification_system = NotificationSystem()