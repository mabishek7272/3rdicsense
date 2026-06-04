"""
FCM Token Cleanup Scheduler - Automated maintenance for expired tokens
"""

import asyncio
import logging
from datetime import datetime, timedelta
from mongodb_connection import get_async_collections

logger = logging.getLogger(__name__)

class FCMTokenCleanup:
    def __init__(self):
        self.running = False
        self.cleanup_interval = 3600  # 1 hour
    
    async def cleanup_expired_tokens(self):
        """Remove expired FCM tokens from database"""
        try:
            collections = get_async_collections()
            async_db = collections.get('async_db')
            
            if async_db is None:
                logger.error("Database not initialized for token cleanup")
                return
            
            now = datetime.now()
            
            # Delete expired tokens
            result = await async_db.fcm_tokens.delete_many({
                "expires_at": {"$lt": now}
            })
            
            if result.deleted_count > 0:
                logger.info(f"🧹 Cleaned up {result.deleted_count} expired FCM tokens")
            
            # Also cleanup inactive tokens (no activity for 30 days)
            inactive_cutoff = now - timedelta(days=30)
            inactive_result = await async_db.fcm_tokens.delete_many({
                "last_activity": {"$lt": inactive_cutoff},
                "is_active": True
            })
            
            if inactive_result.deleted_count > 0:
                logger.info(f"🧹 Cleaned up {inactive_result.deleted_count} inactive FCM tokens")
            
            total_cleaned = result.deleted_count + inactive_result.deleted_count
            return total_cleaned
            
        except Exception as e:
            logger.error(f"❌ FCM token cleanup error: {e}")
            return 0
    
    async def start_scheduler(self):
        """Start the cleanup scheduler"""
        if self.running:
            return
        
        self.running = True
        logger.info("🚀 FCM token cleanup scheduler started")
        
        while self.running:
            try:
                cleaned_count = await self.cleanup_expired_tokens()
                logger.info(f"✅ FCM cleanup cycle complete - removed {cleaned_count} tokens")
                
                # Wait for next cleanup cycle
                await asyncio.sleep(self.cleanup_interval)
                
            except Exception as e:
                logger.error(f"❌ FCM cleanup scheduler error: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retry
    
    def stop_scheduler(self):
        """Stop the cleanup scheduler"""
        self.running = False
        logger.info("🛑 FCM token cleanup scheduler stopped")

# Global cleanup instance
fcm_cleanup = FCMTokenCleanup()

async def get_active_tokens(user_id: str):
    """Get active, non-expired FCM tokens for user"""
    try:
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if async_db is None:
            return []
        
        now = datetime.now()
        
        # Update last_activity for active tokens
        await async_db.fcm_tokens.update_many(
            {
                "user_id": user_id,
                "is_active": True,
                "expires_at": {"$gt": now}
            },
            {
                "$set": {"last_activity": now}
            }
        )
        
        # Get active, non-expired tokens
        active_tokens_cursor = async_db.fcm_tokens.find({
            "user_id": user_id,
            "is_active": True,
            "expires_at": {"$gt": now}
        })
        
        tokens = []
        async for token_doc in active_tokens_cursor:
            tokens.append(token_doc["fcm_token"])
        
        return tokens
        
    except Exception as e:
        logger.error(f"❌ Error getting active tokens for user {user_id}: {e}")
        return []