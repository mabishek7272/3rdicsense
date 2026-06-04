#!/usr/bin/env python3
"""
C.SENSE CRM Integration Setup Script
This script sets up the CRM system to work with the existing C.SENSE platform
"""

import asyncio
import sys
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
from bson import ObjectId

# Production MongoDB connection
MONGODB_URL = "mongodb://csense_admin:CsenseSecure2024!@103.118.158.92:27017/csense_production_db?authSource=csense_production_db"
DATABASE_NAME = "csense_production_db"

async def setup_crm_collections():
    """Create necessary collections for CRM"""
    
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    
    try:
        print("🔧 Setting up CRM collections...")
        
        # Create collections if they don't exist
        collections_to_create = [
            "crm_customers",
            "crm_devices", 
            "crm_subscriptions",
            "crm_alerts",
            "crm_users"
        ]
        
        existing_collections = await db.list_collection_names()
        
        for collection_name in collections_to_create:
            if collection_name not in existing_collections:
                await db.create_collection(collection_name)
                print(f"✅ Created collection: {collection_name}")
            else:
                print(f"ℹ️  Collection already exists: {collection_name}")
        
        # Create indexes for better performance
        print("📊 Creating indexes...")
        
        # Users indexes
        await db.crm_users.create_index("email", unique=True)
        await db.crm_users.create_index("role")
        
        # Customers indexes
        await db.crm_customers.create_index("email", unique=True)
        await db.crm_customers.create_index("company_name")
        await db.crm_customers.create_index("status")
        
        # Devices indexes
        await db.crm_devices.create_index("device_id", unique=True)
        await db.crm_devices.create_index("customer_id")
        await db.crm_devices.create_index("status")
        
        # Alerts indexes
        await db.crm_alerts.create_index("customer_id")
        await db.crm_alerts.create_index("device_id")
        await db.crm_alerts.create_index("created_at")
        await db.crm_alerts.create_index("status")
        
        # Subscriptions indexes
        await db.crm_subscriptions.create_index("customer_id", unique=True)
        await db.crm_subscriptions.create_index("status")
        
        print("✅ Indexes created successfully!")
        
    except Exception as e:
        print(f"❌ Error setting up collections: {e}")
        sys.exit(1)
    finally:
        client.close()

async def create_sample_data():
    """Create sample data for testing"""
    
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    
    try:
        print("📝 Creating sample data...")
        
        # Sample customer
        sample_customer = {
            "_id": str(ObjectId()),
            "company_name": "Airivu Technologies",
            "contact_person": "John Doe",
            "email": "john@airivu.com",
            "phone": "+1234567890",
            "address": "123 Tech Street, Silicon Valley",
            "status": "active",
            "subscription_type": "premium",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        # Check if customer already exists
        existing_customer = await db.crm_customers.find_one({"email": sample_customer["email"]})
        if not existing_customer:
            await db.crm_customers.insert_one(sample_customer)
            print("✅ Sample customer created")
        else:
            print("ℹ️  Sample customer already exists")
            sample_customer = existing_customer
        
        # Sample device
        sample_device = {
            "_id": str(ObjectId()),
            "device_id": "CSENSE-DEMO-001",
            "customer_id": sample_customer["_id"],
            "device_name": "Demo Camera 1",
            "device_type": "IP Camera",
            "location": "Main Entrance",
            "ip_address": "192.168.1.100",
            "status": "online",
            "last_heartbeat": datetime.utcnow(),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        existing_device = await db.crm_devices.find_one({"device_id": sample_device["device_id"]})
        if not existing_device:
            await db.crm_devices.insert_one(sample_device)
            print("✅ Sample device created")
        else:
            print("ℹ️  Sample device already exists")
        
        # Sample subscription
        sample_subscription = {
            "_id": str(ObjectId()),
            "customer_id": sample_customer["_id"],
            "plan_name": "Premium Plan",
            "max_devices": 10,
            "max_storage_gb": 100,
            "features": ["AI Detection", "Cloud Storage", "Mobile App", "24/7 Support"],
            "monthly_price": 99.99,
            "status": "active",
            "start_date": datetime.utcnow(),
            "next_billing_date": datetime.utcnow(),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        existing_subscription = await db.crm_subscriptions.find_one({"customer_id": sample_customer["_id"]})
        if not existing_subscription:
            await db.crm_subscriptions.insert_one(sample_subscription)
            print("✅ Sample subscription created")
        else:
            print("ℹ️  Sample subscription already exists")
        
        print("✅ Sample data setup completed!")
        
    except Exception as e:
        print(f"❌ Error creating sample data: {e}")
    finally:
        client.close()

async def main():
    print("🚀 C.SENSE CRM Integration Setup")
    print("=" * 50)
    
    await setup_crm_collections()
    print()
    await create_sample_data()
    
    print()
    print("=" * 50)
    print("✅ CRM Integration setup completed!")
    print()
    print("🔗 Integration Points:")
    print("   • CRM uses the same MongoDB database as main C.SENSE system")
    print("   • Customer alerts will be synced from main alerts collection")
    print("   • Device data will be integrated with existing cameras")
    print("   • User authentication is separate for CRM admin access")
    print()
    print("🌐 Next Steps:")
    print("   1. Deploy CRM using: ./deploy-production.sh")
    print("   2. Configure Nginx with the provided config")
    print("   3. Set up SSL certificates for crm.csense.airivu.in")
    print("   4. Access CRM at: https://crm.csense.airivu.in")

if __name__ == "__main__":
    asyncio.run(main())