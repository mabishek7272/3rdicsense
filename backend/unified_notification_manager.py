"""
Unified Notification Manager
Orchestrates WebSocket, FCM, and Web Push notifications
"""

import json
import asyncio
import logging
import sqlite3
from datetime import datetime
from typing import List, Dict, Optional, Set
from fastapi import WebSocket

from fcm_notification_service import fcm_service
from web_push_notification_service import web_push_service
from notification_config import DATABASE_PATH, NOTIFICATION_SETTINGS

logger = logging.getLogger(__name__)

class UnifiedNotificationManager:
    """Manages all notification channels: WebSocket, FCM, and Web Push"""
    
    def __init__(self):
        self.active_websockets: Dict[int, Set[WebSocket]] = {}  # user_id -> set of websockets
        self.notification_settings = NOTIFICATION_SETTINGS
        
    # WebSocket Management
    async def connect_websocket(self, websocket: WebSocket, user_id: int):
        """Register a WebSocket connection for a user"""
        await websocket.accept()
        
        if user_id not in self.active_websockets:
            self.active_websockets[user_id] = set()
        
        self.active_websockets[user_id].add(websocket)
        logger.info(f"✅ WebSocket connected for user {user_id}")
    
    async def disconnect_websocket(self, websocket: WebSocket, user_id: int):
        """Unregister a WebSocket connection"""
        if user_id in self.active_websockets:
            self.active_websockets[user_id].discard(websocket)
            if not self.active_websockets[user_id]:
                del self.active_websockets[user_id]
        
        logger.info(f"✅ WebSocket disconnected for user {user_id}")
    
    async def send_websocket_notification(self, user_id: int, notification_data: Dict) -> bool:
        """Send notification via WebSocket to a specific user"""
        if not self.notification_settings["enable_websocket"]:
            return False
        
        if user_id not in self.active_websockets:
            logger.info(f"No active WebSocket connections for user {user_id}")
            return False
        
        message = json.dumps(notification_data)
        disconnected_sockets = set()
        success = False
        
        for websocket in self.active_websockets[user_id]:
            try:
                await websocket.send_text(message)
                success = True
            except Exception as e:
                logger.warning(f"Failed to send WebSocket message: {e}")
                disconnected_sockets.add(websocket)
        
        # Clean up disconnected sockets
        for websocket in disconnected_sockets:
            self.active_websockets[user_id].discard(websocket)
        
        if success:
            logger.info(f"✅ WebSocket notification sent to user {user_id}")
        
        return success
    
    # Database Operations
    async def get_user_fcm_tokens(self, user_id: str) -> List[str]:
        """Get all FCM tokens for a user from MongoDB"""
        try:
            from mongodb_connection import async_db
            
            tokens_cursor = async_db.fcm_tokens.find({"user_id": user_id, "is_active": True})
            tokens = []
            async for token_doc in tokens_cursor:
                tokens.append(token_doc["fcm_token"])
            
            return tokens
        except Exception as e:
            logger.error(f"❌ Failed to get FCM tokens for user {user_id}: {e}")
            return []
    
    def get_user_web_subscriptions(self, user_id: int) -> List[Dict]:
        """Get all web push subscriptions for a user"""
        try:
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT subscription_data FROM user_web_subscriptions 
                WHERE user_id = ?
                ORDER BY updated_at DESC
            """, (user_id,))
            
            subscriptions = []
            for row in cursor.fetchall():
                try:
                    subscription = json.loads(row[0])
                    subscriptions.append(subscription)
                except json.JSONDecodeError:
                    logger.warning(f"Invalid subscription data for user {user_id}")
            
            conn.close()
            return subscriptions
        except Exception as e:
            logger.error(f"❌ Failed to get web subscriptions for user {user_id}: {e}")
            return []
    
    async def save_alert_history(self, user_id: int, alert_data: Dict, sent_websocket: bool, sent_fcm: bool, sent_web_push: bool):
        """Save alert delivery history"""
        try:
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO alert_history (user_id, alert_data, sent_websocket, sent_fcm, sent_web_push)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, json.dumps(alert_data), sent_websocket, sent_fcm, sent_web_push))
            
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"❌ Failed to save alert history: {e}")
    
    # Unified Notification Methods
    async def send_notification_to_user(self, user_id: int, notification_data: Dict) -> Dict:
        """Send notification to a user via all available channels"""
        results = {
            "websocket": False,
            "fcm": {"success_count": 0, "failure_count": 0},
            "web_push": {"success_count": 0, "failure_count": 0}
        }
        
        # Send via WebSocket
        if self.notification_settings["enable_websocket"]:
            results["websocket"] = await self.send_websocket_notification(user_id, notification_data)
        
        # Send via FCM
        if self.notification_settings["enable_fcm"]:
            fcm_tokens = await self.get_user_fcm_tokens(str(user_id))
            if fcm_tokens:
                fcm_result = await fcm_service.send_alert_notification(fcm_tokens, notification_data, str(user_id))
                results["fcm"] = fcm_result
        
        # Send via Web Push
        if self.notification_settings["enable_web_push"]:
            web_subscriptions = self.get_user_web_subscriptions(user_id)
            if web_subscriptions:
                web_push_result = await web_push_service.send_alert_notification(web_subscriptions, notification_data)
                results["web_push"] = web_push_result
        
        # Save delivery history
        await self.save_alert_history(
            user_id, 
            notification_data,
            results["websocket"],
            results["fcm"]["success_count"] > 0,
            results["web_push"]["success_count"] > 0
        )
        
        logger.info(f"✅ Unified notification sent to user {user_id}: {results}")
        return results
    
    async def send_notification_to_multiple_users(self, user_ids: List[int], notification_data: Dict) -> Dict:
        """Send notification to multiple users"""
        tasks = []
        for user_id in user_ids:
            task = self.send_notification_to_user(user_id, notification_data)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        success_count = 0
        error_count = 0
        
        for result in results:
            if isinstance(result, Exception):
                error_count += 1
                logger.error(f"❌ Notification error: {result}")
            else:
                success_count += 1
        
        logger.info(f"✅ Batch notification sent - Success: {success_count}, Errors: {error_count}")
        
        return {
            "success_count": success_count,
            "error_count": error_count,
            "results": results
        }
    
    async def send_security_alert(self, user_ids: List[int], camera_id: str, detection_type: str, confidence: float, camera_name: str = None) -> Dict:
        """Send security alert to multiple users"""
        alert_data = {
            "type": "security_alert",
            "camera_id": camera_id,
            "camera_name": camera_name or f"Camera {camera_id}",
            "detection_type": detection_type,
            "confidence": confidence,
            "timestamp": datetime.now().isoformat(),
            "priority": "high"
        }
        
        return await self.send_notification_to_multiple_users(user_ids, alert_data)
    
    # Token Management
    async def register_fcm_token(self, user_id: str, fcm_token: str, platform: str = "android") -> bool:
        """Register or update FCM token for a user in MongoDB"""
        try:
            from mongodb_connection import async_db
            from datetime import datetime
            
            # Insert or replace FCM token
            await async_db.fcm_tokens.update_one(
                {"user_id": user_id, "fcm_token": fcm_token},
                {
                    "$set": {
                        "user_id": user_id,
                        "fcm_token": fcm_token,
                        "platform": platform,
                        "registered_at": datetime.now(),
                        "last_used": datetime.now(),
                        "is_active": True
                    }
                },
                upsert=True
            )
            
            logger.info(f"✅ FCM token registered for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to register FCM token: {e}")
            return False
    
    async def register_web_subscription(self, user_id: int, subscription_data: Dict) -> bool:
        """Register or update web push subscription for a user"""
        try:
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            # Insert or replace web subscription
            cursor.execute("""
                INSERT OR REPLACE INTO user_web_subscriptions (user_id, subscription_data, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            """, (user_id, json.dumps(subscription_data)))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Web subscription registered for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to register web subscription: {e}")
            return False

# Global notification manager instance
notification_manager = UnifiedNotificationManager()