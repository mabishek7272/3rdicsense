#!/usr/bin/env python3
"""
Data sync script to ensure CRM works with existing C.SENSE data
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime

MONGODB_URL = "mongodb://csense_admin:CsenseSecure2024!@103.118.158.92:27017/csense_production_db?authSource=csense_production_db"
DATABASE_NAME = "csense_production_db"

async def sync_crm_data():
    """Sync CRM with existing C.SENSE data"""
    
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    
    try:
        print("🔄 Syncing CRM data with existing C.SENSE system...")
        
        # Add CRM role to existing admin users
        admin_users = await db.users.find({"email": {"$regex": "admin"}}).to_list(None)
        for user in admin_users:
            await db.users.update_one(
                {"_id": user["_id"]},
                {"$set": {"crm_role": "admin"}}
            )
        
        # Add organization field to users who don't have it
        await db.users.update_many(
            {"organization_name": {"$exists": False}},
            {"$set": {"organization_name": "Default Organization"}}
        )
        
        print("✅ Data sync completed!")
        
    except Exception as e:
        print(f"❌ Error syncing data: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    asyncio.run(sync_crm_data())