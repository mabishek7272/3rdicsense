"""
Firebase Cloud Messaging (FCM) notification service
"""

import json
import logging
import time
from typing import List, Dict, Optional
import firebase_admin
from firebase_admin import credentials, messaging
from notification_config import FIREBASE_SERVICE_ACCOUNT_KEY, FCM_CONFIG

logger = logging.getLogger(__name__)

class FCMNotificationService:
    """Service for sending Firebase Cloud Messaging notifications"""
    
    def __init__(self):
        self.app = None
        self.initialize_firebase()
    
    def initialize_firebase(self):
        """Initialize Firebase Admin SDK"""
        try:
            if not firebase_admin._apps:
                import os
                if os.path.exists(FIREBASE_SERVICE_ACCOUNT_KEY):
                    cred = credentials.Certificate(FIREBASE_SERVICE_ACCOUNT_KEY)
                    self.app = firebase_admin.initialize_app(cred)
                    logger.info("✅ Firebase Admin SDK initialized successfully")
                else:
                    logger.warning("⚠️ Firebase service account key not found. FCM disabled.")
                    self.app = None
            else:
                self.app = firebase_admin.get_app()
                logger.info("✅ Firebase Admin SDK already initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Firebase: {e}")
            self.app = None
    
    async def send_to_token(self, token: str, title: str, body: str, data: Dict = None) -> bool:
        """Send notification to a single FCM token"""
        if not self.app:
            logger.error("FCM not initialized, skipping notification")
            return False
        
        try:
            import time
            unique_id = str(int(time.time() * 1000))
            
            # Detect if mobile or web token
            is_mobile_token = len(token) > 100 and not token.startswith('BM')
            
            if is_mobile_token:
                # Mobile message format
                message = messaging.Message(
                    notification=messaging.Notification(
                        title=title,
                        body=body
                    ),
                    data={
                        "title": title,
                        "body": body,
                        "type": "notification",
                        "notification_id": unique_id,
                        "timestamp": str(int(time.time())),
                        "click_action": "FLUTTER_NOTIFICATION_CLICK",
                        "alert_id": str(data.get("alert_id", unique_id)) if data else str(unique_id),
                        **(data or {})
                    },
                    token=token,
                    android=messaging.AndroidConfig(
                        priority="high",
                        notification=messaging.AndroidNotification(
                            title=title,
                            body=body,
                            channel_id="csense_alerts",
                            sound="default"
                        )
                    ),
                    apns=messaging.APNSConfig(
                        payload=messaging.APNSPayload(
                            aps=messaging.Aps(
                                alert=messaging.ApsAlert(title=title, body=body),
                                badge=1,
                                sound="default"
                            )
                        ),
                        headers={"apns-priority": "10"}
                    )
                )
            else:
                # Web message format
                message = messaging.Message(
                    notification=messaging.Notification(
                        title=f"{title} [{unique_id[-4:]}]",
                        body=body
                    ),
                    data={
                        "title": title,
                        "body": body,
                        "type": "notification",
                        "notification_id": unique_id,
                        "timestamp": str(int(time.time())),
                        **(data or {})
                    },
                    token=token,
                    webpush=messaging.WebpushConfig(
                        notification=messaging.WebpushNotification(
                            title=f"{title} [{unique_id[-4:]}]",
                            body=body,
                            tag=f"csense_alert_{unique_id}_{int(time.time())}",
                            requireInteraction=False,
                            renotify=True,
                            silent=False
                        )
                    )
                )
            
            response = messaging.send(message)
            logger.info(f"FCM notification sent successfully: {response}")
            return True
            
        except messaging.UnregisteredError:
            logger.warning(f"FCM token is invalid/unregistered: {token[:20]}...")
            return False
        except Exception as e:
            if "invalid" in str(e).lower() or "argument" in str(e).lower():
                logger.error(f"Invalid FCM message format: {e}")
            else:
                logger.error(f"Failed to send FCM notification: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to send FCM notification: {e}")
            return False
    
    async def cleanup_invalid_tokens(self, invalid_tokens: List[str], user_id: str):
        """Remove invalid FCM tokens from database"""
        try:
            from mongodb_connection import async_db
            from datetime import datetime
            
            if invalid_tokens:
                result = await async_db.fcm_tokens.update_many(
                    {
                        "user_id": user_id,
                        "fcm_token": {"$in": invalid_tokens}
                    },
                    {
                        "$set": {
                            "is_active": False,
                            "deactivated_at": datetime.now(),
                            "deactivation_reason": "invalid_token"
                        }
                    }
                )
                logger.info(f"🧹 Deactivated {result.modified_count} invalid FCM tokens for user {user_id}")
                
                # Also delete completely invalid tokens
                delete_result = await async_db.fcm_tokens.delete_many({
                    "user_id": user_id,
                    "fcm_token": {"$in": [t for t in invalid_tokens if len(t) < 50]}
                })
                if delete_result.deleted_count > 0:
                    logger.info(f"🗑️ Deleted {delete_result.deleted_count} completely invalid tokens")
                    
        except Exception as e:
            logger.error(f"❌ Failed to cleanup invalid tokens: {e}")
    
    async def send_to_multiple_tokens(self, tokens: List[str], title: str, body: str, data: Dict = None, user_id: str = None) -> Dict:
        """Send notification to multiple FCM tokens with automatic cleanup"""
        if not self.app or not tokens:
            return {"success_count": 0, "failure_count": len(tokens) if tokens else 0}
        
        success_count = 0
        failure_count = 0
        invalid_tokens = []  # Track invalid tokens for cleanup
        
        # Make notification unique with timestamp
        import time
        unique_id = str(int(time.time() * 1000))
        unique_title = f"{title} [{unique_id[-4:]}]"
        
        try:
            # Send to each token individually (compatible with older Firebase SDK)
            for token in tokens:
                try:
                    # Skip obviously invalid tokens
                    if not token or len(token) < 50 or not token.startswith(('c', 'd', 'e', 'f')):
                        logger.warning(f"Skipping invalid token format: {token[:20]}...")
                        invalid_tokens.append(token)
                        failure_count += 1
                        continue
                    
                    # Create message based on token type (mobile vs web)
                    is_mobile_token = len(token) > 100 and not token.startswith('BM')
                    
                    if is_mobile_token:
                        # Mobile-optimized message
                        message = messaging.Message(
                            notification=messaging.Notification(
                                title=title,  # Use original title for mobile
                                body=body
                            ),
                            data={
                                "title": title,
                                "body": body,
                                "notification_id": unique_id,
                                "timestamp": str(int(time.time())),
                                "click_action": "FLUTTER_NOTIFICATION_CLICK",
                                "alert_id": str(data.get("alert_id", unique_id)) if data else str(unique_id),
                                **(data or {})
                            },
                            token=token,
                            android=messaging.AndroidConfig(
                                priority="high",
                                notification=messaging.AndroidNotification(
                                    title=title,
                                    body=body,
                                    channel_id="csense_alerts",
                                    sound="default",
                                    tag=f"csense_{unique_id}"
                                )
                            ),
                            apns=messaging.APNSConfig(
                                payload=messaging.APNSPayload(
                                    aps=messaging.Aps(
                                        alert=messaging.ApsAlert(title=title, body=body),
                                        badge=1,
                                        sound="default"
                                    )
                                ),
                                headers={"apns-priority": "10"}
                            )
                        )
                    else:
                        # Web-optimized message
                        message = messaging.Message(
                            notification=messaging.Notification(
                                title=unique_title,
                                body=body
                            ),
                            data={
                                "notification_id": unique_id,
                                "timestamp": str(int(time.time())),
                                "alert_id": str(data.get("alert_id", unique_id)) if data else str(unique_id),
                                **(data or {})
                            },
                            token=token,
                            webpush=messaging.WebpushConfig(
                                notification=messaging.WebpushNotification(
                                    title=unique_title,
                                    body=body,
                                    icon='/favicon.ico',
                                    badge='/favicon.ico',
                                    tag=f"csense_alert_{unique_id}_{int(time.time())}",
                                    requireInteraction=False,
                                    renotify=True,
                                    silent=False
                                ),
                                fcm_options=messaging.WebpushFCMOptions(
                                    link='https://csense.airivu.in'
                                )
                            )
                        )
                    
                    response = messaging.send(message)
                    success_count += 1
                    logger.info(f"FCM sent successfully to {token[:20]}... ({'mobile' if is_mobile_token else 'web'})")
                    
                except messaging.UnregisteredError:
                    logger.warning(f"FCM token unregistered: {token[:20]}...")
                    invalid_tokens.append(token)
                    failure_count += 1
                except Exception as e:
                    error_msg = str(e).lower()
                    if "unregistered" in error_msg or "not a valid fcm" in error_msg or "invalid" in error_msg:
                        logger.warning(f"FCM token invalid: {token[:20]}... - {e}")
                        invalid_tokens.append(token)
                    else:
                        logger.error(f"FCM send failed: {e}")
                    failure_count += 1
                except Exception as e:
                    if "invalid" in str(e).lower() or "argument" in str(e).lower():
                        logger.warning(f"FCM token invalid format: {token[:20]}... - {e}")
                        invalid_tokens.append(token)
                        failure_count += 1
                    else:
                        logger.error(f"FCM send failed: {e}")
                        failure_count += 1

            
            # Clean up invalid tokens automatically
            if invalid_tokens and user_id:
                await self.cleanup_invalid_tokens(invalid_tokens, user_id)
            
            logger.info(f"FCM batch complete - Success: {success_count}, Failed: {failure_count}")
            
            return {
                "success_count": success_count,
                "failure_count": failure_count,
                "invalid_tokens_cleaned": len(invalid_tokens)
            }
            
        except Exception as e:
            logger.error(f"Failed to send FCM batch: {e}")
            return {"success_count": 0, "failure_count": len(tokens)}
    
    async def send_alert_notification(self, tokens: List[str], alert_data: Dict, user_id: str = None) -> Dict:
        """Send alert notification with formatted message"""
        title = f"🚨 Security Alert - {alert_data.get('camera_name', 'Unknown Camera')}"
        body = f"Detection: {alert_data.get('detection_type', 'Unknown')} at {alert_data.get('timestamp', 'Unknown time')}"
        
        # Ensure alert_id is always present and is a string
        alert_id = str(alert_data.get("alert_id", f"alert_{int(time.time() * 1000)}"))
        
        data = {
            "type": "security_alert",
            "alert_id": alert_id,
            "camera_id": str(alert_data.get("camera_id", "")),
            "detection_type": alert_data.get("detection_type", ""),
            "timestamp": alert_data.get("timestamp", ""),
            "confidence": str(alert_data.get("confidence", 0))
        }
        
        return await self.send_to_multiple_tokens(tokens, title, body, data, user_id)

# Global FCM service instance
fcm_service = FCMNotificationService()