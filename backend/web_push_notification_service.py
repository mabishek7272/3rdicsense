"""
Web Push notification service for browsers
"""

import json
import logging
from typing import List, Dict, Optional
from pywebpush import webpush, WebPushException
from notification_config import VAPID_PRIVATE_KEY, VAPID_PUBLIC_KEY, VAPID_CLAIMS, WEB_PUSH_CONFIG

logger = logging.getLogger(__name__)

class WebPushNotificationService:
    """Service for sending Web Push notifications to browsers"""
    
    def __init__(self):
        self.vapid_private_key = VAPID_PRIVATE_KEY
        self.vapid_public_key = VAPID_PUBLIC_KEY
        self.vapid_claims = VAPID_CLAIMS
        self.enabled = bool(VAPID_PRIVATE_KEY and VAPID_PUBLIC_KEY)
        
        if not self.enabled:
            logger.warning("⚠️ Web Push not configured. Set VAPID keys in environment variables or config.")
            logger.info("Generate VAPID keys with: python -c \"from pywebpush import webpush; print(webpush.generate_vapid_keys())\"")
    
    async def send_to_subscription(self, subscription: Dict, title: str, body: str, data: Dict = None) -> bool:
        """Send notification to a single web push subscription"""
        if not self.enabled:
            logger.warning("Web Push not enabled, skipping notification")
            return False
        
        try:
            # Create notification payload
            payload = {
                "title": title,
                "body": body,
                "icon": "/favicon.ico",
                "badge": "/favicon.ico",
                "data": data or {},
                "actions": [
                    {
                        "action": "view",
                        "title": "View Alert"
                    },
                    {
                        "action": "dismiss",
                        "title": "Dismiss"
                    }
                ]
            }
            
            # Send web push notification
            response = webpush(
                subscription_info=subscription,
                data=json.dumps(payload),
                vapid_private_key=self.vapid_private_key,
                vapid_claims=self.vapid_claims,
                ttl=WEB_PUSH_CONFIG["ttl"],
                timeout=WEB_PUSH_CONFIG["timeout"]
            )
            
            logger.info(f"✅ Web Push notification sent successfully: {response.status_code}")
            return True
            
        except WebPushException as e:
            if e.response and e.response.status_code == 410:
                logger.warning("⚠️ Web Push subscription expired/invalid")
            else:
                logger.error(f"❌ Web Push error: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Failed to send Web Push notification: {e}")
            return False
    
    async def send_to_multiple_subscriptions(self, subscriptions: List[Dict], title: str, body: str, data: Dict = None) -> Dict:
        """Send notification to multiple web push subscriptions"""
        if not self.enabled or not subscriptions:
            return {"success_count": 0, "failure_count": len(subscriptions) if subscriptions else 0}
        
        success_count = 0
        failure_count = 0
        
        for subscription in subscriptions:
            try:
                success = await self.send_to_subscription(subscription, title, body, data)
                if success:
                    success_count += 1
                else:
                    failure_count += 1
            except Exception as e:
                logger.error(f"❌ Error sending to subscription: {e}")
                failure_count += 1
        
        logger.info(f"✅ Web Push batch sent - Success: {success_count}, Failed: {failure_count}")
        
        return {
            "success_count": success_count,
            "failure_count": failure_count
        }
    
    async def send_alert_notification(self, subscriptions: List[Dict], alert_data: Dict) -> Dict:
        """Send alert notification with formatted message"""
        title = f"🚨 Security Alert - {alert_data.get('camera_name', 'Unknown Camera')}"
        body = f"Detection: {alert_data.get('detection_type', 'Unknown')} at {alert_data.get('timestamp', 'Unknown time')}"
        
        data = {
            "type": "security_alert",
            "camera_id": str(alert_data.get("camera_id", "")),
            "detection_type": alert_data.get("detection_type", ""),
            "timestamp": alert_data.get("timestamp", ""),
            "confidence": str(alert_data.get("confidence", 0)),
            "url": f"/alerts/{alert_data.get('camera_id', '')}"
        }
        
        return await self.send_to_multiple_subscriptions(subscriptions, title, body, data)
    
    def generate_vapid_keys(self) -> Dict:
        """Generate new VAPID keys (for setup)"""
        try:
            from pywebpush import webpush
            keys = webpush.generate_vapid_keys()
            return {
                "private_key": keys["private_key"],
                "public_key": keys["public_key"]
            }
        except Exception as e:
            logger.error(f"❌ Failed to generate VAPID keys: {e}")
            return {}

# Global Web Push service instance
web_push_service = WebPushNotificationService()