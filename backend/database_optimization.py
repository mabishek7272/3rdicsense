# Database Optimization for Alert System
from mongodb_connection import get_async_collections
from datetime import datetime, timedelta

async def optimize_alert_database():
    """Optimize database for alert queries"""
    try:
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if not async_db:
            print("❌ Database not available for optimization")
            return
        
        print("🔧 Starting database optimization...")
        
        # Create indexes for efficient alert queries
        indexes_created = 0
        
        # Index for user alerts by user_id and timestamp
        try:
            await async_db.user_alerts.create_index([
                ("user_id", 1),
                ("last_updated", -1)
            ])
            indexes_created += 1
            print("✅ Created user_alerts compound index")
        except Exception as e:
            print(f"⚠️ User alerts index: {e}")
        
        # Index for alerts within user_alerts by timestamp
        try:
            await async_db.user_alerts.create_index([
                ("user_id", 1),
                ("alerts.timestamp", -1)
            ])
            indexes_created += 1
            print("✅ Created alerts timestamp index")
        except Exception as e:
            print(f"⚠️ Alerts timestamp index: {e}")
        
        # Index for alerts by read status
        try:
            await async_db.user_alerts.create_index([
                ("user_id", 1),
                ("alerts.read", 1),
                ("alerts.timestamp", -1)
            ])
            indexes_created += 1
            print("✅ Created alerts read status index")
        except Exception as e:
            print(f"⚠️ Alerts read status index: {e}")
        
        # Index for FCM tokens cleanup
        try:
            await async_db.fcm_tokens.create_index([
                ("user_id", 1),
                ("is_active", 1),
                ("expires_at", 1)
            ])
            indexes_created += 1
            print("✅ Created FCM tokens index")
        except Exception as e:
            print(f"⚠️ FCM tokens index: {e}")
        
        # Index for camera permissions
        try:
            await async_db.user_permissions.create_index([
                ("userId", 1),
                ("organizationId", 1)
            ])
            indexes_created += 1
            print("✅ Created user permissions index")
        except Exception as e:
            print(f"⚠️ User permissions index: {e}")
        
        print(f"✅ Database optimization complete: {indexes_created} indexes created/verified")
        
        # Clean up old alerts (optional)
        await cleanup_old_alerts()
        
    except Exception as e:
        print(f"❌ Database optimization error: {e}")

async def cleanup_old_alerts(days_to_keep: int = 30):
    """Clean up alerts older than specified days"""
    try:
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if not async_db:
            return
        
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        # Remove old alerts from user_alerts documents
        result = await async_db.user_alerts.update_many(
            {},
            {
                "$pull": {
                    "alerts": {
                        "timestamp": {"$lt": cutoff_date.isoformat()}
                    }
                }
            }
        )
        
        print(f"🧹 Cleaned up old alerts from {result.modified_count} user documents")
        
        # Update alert counts
        await async_db.user_alerts.update_many(
            {},
            [
                {
                    "$set": {
                        "alert_count": {"$size": "$alerts"}
                    }
                }
            ]
        )
        
        print("✅ Updated alert counts after cleanup")
        
    except Exception as e:
        print(f"❌ Alert cleanup error: {e}")

async def get_database_stats():
    """Get database statistics for monitoring"""
    try:
        collections = get_async_collections()
        async_db = collections.get('async_db')
        
        if not async_db:
            return {}
        
        stats = {}
        
        # User alerts stats
        user_alerts_count = await async_db.user_alerts.count_documents({})
        stats["user_alerts_documents"] = user_alerts_count
        
        # Total alerts across all users
        pipeline = [
            {"$group": {"_id": None, "total_alerts": {"$sum": "$alert_count"}}}
        ]
        result = await async_db.user_alerts.aggregate(pipeline).to_list(1)
        stats["total_alerts"] = result[0]["total_alerts"] if result else 0
        
        # FCM tokens stats
        active_tokens = await async_db.fcm_tokens.count_documents({"is_active": True})
        stats["active_fcm_tokens"] = active_tokens
        
        # Users stats
        total_users = await async_db.users.count_documents({})
        active_users = await async_db.users.count_documents({"is_active": True})
        stats["total_users"] = total_users
        stats["active_users"] = active_users
        
        return stats
        
    except Exception as e:
        print(f"❌ Database stats error: {e}")
        return {}

# Initialize optimization on startup
async def init_database_optimization():
    """Initialize database optimization"""
    await optimize_alert_database()
    stats = await get_database_stats()
    print(f"📊 Database stats: {stats}")